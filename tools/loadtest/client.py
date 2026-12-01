"""HTTP side of the load client: one sign-in, reused session, uploads, and who answered each response.

Contract: docs/api_design.md §4.1-4.3, §4.8, §6. Every request that changes data carries the Origin of the base
URL (§4.8 CSRF). The session cookie is kept in memory and sent by hand: the cookie is Secure and Path=/api
(§4.8 "Cookie"), and Python's cookie jar would not send a Secure cookie to an http://localhost stack used for
development. It is never printed or written to a file.

Who answered (brief U3, and every run): nginx answers some errors itself in the §6 shape with request_id null
and no X-Request-ID header, among them 503 analysis_unavailable when the API is down or silent past nginx's 60 s
read timeout (deploy/nginx.conf: error_page 502 504 =503), with the same code and Retry-After as the API's
full-pool 503. The API puts X-Request-ID on every answer (api/middleware.py). So: X-Request-ID present -> "api";
otherwise a §6-shaped JSON error -> "nginx"; anything else (Funnel, the sidecar, the network) -> "edge".
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from http.cookies import SimpleCookie
from urllib.parse import urlsplit

import httpx

from tools.loadtest.audio import AudioFile
from tools.loadtest.results import utc_now

COOKIE_NAME = "vsd_session"
CHUNK = 64 * 1024
UPLOAD_TIMEOUT_S = 120.0  # above nginx's 60 s proxy_read_timeout, so nginx's own answer is seen, not ours
CONNECT_TIMEOUT_S = 10.0


def origin_of(base_url: str) -> str:
    parts = urlsplit(base_url)
    if parts.scheme not in ("https", "http") or not parts.netloc or parts.path not in ("", "/"):
        raise SystemExit(f"--base-url must be scheme://host[:port] with no path, got {base_url!r}")
    if parts.scheme == "http" and parts.hostname not in ("localhost", "127.0.0.1"):
        raise SystemExit("plain http is only for a local stack; the production host is https (D71 (3))")
    return f"{parts.scheme}://{parts.netloc}"


def classify(response: httpx.Response) -> str:
    """'api', 'nginx' or 'edge' (module docstring)."""
    if response.headers.get("x-request-id"):
        return "api"
    try:
        body = response.json()
    except ValueError:
        return "edge"
    if isinstance(body, dict) and isinstance(body.get("error"), dict) and body["error"].get("request_id") is None:
        return "nginx"
    return "edge"


def error_fields(response: httpx.Response) -> tuple[str | None, str | None]:
    """(error.code, error.request_id) of a §6 error body, else (None, None)."""
    try:
        body = response.json()
    except ValueError:
        return None, None
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        return body["error"].get("code"), body["error"].get("request_id")
    return None, None


def window_counts(body: object) -> tuple[int | None, int | None]:
    """(windows, no_speech windows) of a D63 AnalysisDetail; (None, None) before D63 (no `windows`)."""
    if not isinstance(body, dict) or not isinstance(body.get("windows"), list):
        return None, None
    windows = body["windows"]
    return len(windows), sum(1 for w in windows if isinstance(w, dict) and w.get("label") == "no_speech")


@dataclass
class Session:
    """A signed-in session against one base URL. One sign-in per run (brief "Accounts and the database")."""

    base_url: str
    origin: str
    cookie: str
    transport: httpx.BaseTransport | None = None  # tests only (httpx.MockTransport); None = the network

    @classmethod
    def sign_in(cls, base_url: str, username: str, password: str,
                transport: httpx.BaseTransport | None = None) -> Session:
        origin = origin_of(base_url)
        with httpx.Client(base_url=origin, timeout=httpx.Timeout(30.0, connect=CONNECT_TIMEOUT_S),
                          transport=transport) as http:
            response = http.post("/api/session", json={"username": username, "password": password},
                                 headers={"Origin": origin})
        if response.status_code != 200:
            code, _ = error_fields(response)
            raise SystemExit(f"sign-in refused: HTTP {response.status_code} {code} (answered by {classify(response)})")
        cookie = None
        for header in response.headers.get_list("set-cookie"):
            jar = SimpleCookie()
            jar.load(header)
            if COOKIE_NAME in jar:
                cookie = jar[COOKIE_NAME].value
        if not cookie:
            raise SystemExit("sign-in answered 200 without a session cookie")
        return cls(origin, origin, cookie, transport)

    def headers(self, changes_data: bool = False) -> dict:
        h = {"Cookie": f"{COOKIE_NAME}={self.cookie}"}
        if changes_data:
            h["Origin"] = self.origin
        return h

    def client(self) -> httpx.Client:
        """One client per thread (connections are not shared across threads)."""
        return httpx.Client(base_url=self.base_url, transport=self.transport,
                            timeout=httpx.Timeout(UPLOAD_TIMEOUT_S, connect=CONNECT_TIMEOUT_S))

    def get_json(self, http: httpx.Client, path: str) -> dict:
        response = http.get(path, headers=self.headers())
        if response.status_code != 200:
            code, _ = error_fields(response)
            raise SystemExit(f"GET {path}: HTTP {response.status_code} {code} (answered by {classify(response)})")
        return response.json()

    def sign_out(self) -> None:
        with self.client() as http:
            http.delete("/api/session", headers=self.headers(changes_data=True))

    def upload(self, http: httpx.Client, audio: AudioFile) -> dict:
        """POST /api/analyses with one file; returns the request record (no body, no headers kept as a whole)."""
        boundary = uuid.uuid4().hex
        head = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
                f"filename=\"upload.{audio.spec.extension}\"\r\nContent-Type: application/octet-stream\r\n\r\n"
                ).encode()
        tail = f"\r\n--{boundary}--\r\n".encode()
        sent: dict = {}

        def body():
            yield head
            for i in range(0, len(audio.data), CHUNK):
                yield audio.data[i:i + CHUNK]
            yield tail
            sent["at"] = time.perf_counter()  # the last chunk was handed to the socket

        headers = self.headers(changes_data=True)
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        headers["Content-Length"] = str(len(head) + len(audio.data) + len(tail))
        record = {"type": "request", "file": audio.spec.name, "started_utc": utc_now()}
        start = time.perf_counter()
        try:
            response = http.post("/api/analyses", content=body(), headers=headers)
        except httpx.HTTPError as exc:
            end = time.perf_counter()
            record |= {"status": None, "source": "network", "error_code": type(exc).__name__,
                       "latency_s": end - start, "send_s": (sent["at"] - start) if "at" in sent else None,
                       "request_id": None, "x_request_id": None, "retry_after": None,
                       "windows": None, "no_speech_windows": None}
            return record
        end = time.perf_counter()
        code, error_request_id = error_fields(response)
        windows = no_speech = None
        request_id = error_request_id
        if response.status_code == 201:
            body_json = response.json()
            request_id = body_json.get("request_id")
            windows, no_speech = window_counts(body_json)
        record |= {"status": response.status_code, "source": classify(response), "error_code": code,
                   "latency_s": end - start, "send_s": (sent["at"] - start) if "at" in sent else None,
                   "request_id": request_id, "x_request_id": response.headers.get("x-request-id"),
                   "retry_after": response.headers.get("retry-after"),
                   "windows": windows, "no_speech_windows": no_speech}
        return record
