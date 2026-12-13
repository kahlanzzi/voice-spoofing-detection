"""The part 1 measurements on the client machine: preflight, U1, U2, U3, U7 (client side) and the summary (U4).

U5 and U7's memory readings run on the host (host.py): they restart the api container and read worker memory,
which only the host can do. U6 is the host sampler's tmpfs loop during U2 at K and K + 1.
Brief order: U5 and U1 first on a quiet host, then the load runs. K stays 2 in part 1 (brief, D71 (9)).
"""
from __future__ import annotations

import contextlib
import json
import platform
import sys
import threading
import time
from pathlib import Path

import httpx

from tools.loadtest import audio
from tools.loadtest.client import Session
from tools.loadtest.results import (REPO_ROOT, SCHEMA_VERSION, ResultFile, latency_summary, new_run_id,
                                    sha256_file, tool_commit, utc_now)

# The verified bundles' manifest hashes, read from the committed records (never typed in): F4 (D60) and F5 (D66).
BUNDLE_RECORDS = {
    "F4": REPO_ROOT / "docs/audit_evidence/stage12_bundle/f4_record.json",
    "F5": REPO_ROOT / "docs/audit_evidence/v2_bundle/f5_record.json",
}
HOST_CONFIG_KEYS = ("analysis_workers", "analysis_timeout_s", "analysis_retry_after_s",
                    "analysis_worker_start_timeout_s", "max_size_bytes", "max_duration_s", "formats")
STOP_AFTER_5XX = 20  # consecutive 5xx (or network failures) end a run (brief "Safety rules")


def known_bundles() -> dict[str, str]:
    """manifest SHA-256 -> 'F4' / 'F5'."""
    return {json.loads(path.read_text(encoding="utf-8"))["manifest_sha256"]: name
            for name, path in BUNDLE_RECORDS.items()}


def load_host_config(path: Path) -> dict:
    """The JSON written on the host by `host.py config` (K and the other values come from the deployed config)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("type") != "host_config":
        raise SystemExit(f"{path} is not a host config written by `host.py config`")
    missing = [k for k in HOST_CONFIG_KEYS if k not in data.get("config", {})]
    if missing:
        raise SystemExit(f"{path}: missing config values {missing}")
    return data


USES = {"preflight": ("short_wav", "max_wav"), "U1": ("short_wav", "max_wav", "max_flac"), "U2": ("max_wav",),
        "U3": ("max_wav",),
        # Part 2 (live.py): only V2's mixed phase uploads files.
        "V1": (), "V2": ("max_wav",), "V3": (), "V4": (), "V5": (), "V6": ()}


class Run:
    """One measurement run: checks, header, records, a shared stop flag, and the closing summary."""

    def __init__(self, args, measurement: str):
        self.args = args
        # U7: the files chosen on the command line; a measurement with no upload (V1, V3-V6) uses none.
        self.uses = USES[measurement] if measurement in USES else tuple(args.files)
        self.measurement = measurement
        commit = tool_commit()
        if commit["tools_loadtest_dirty"] and not args.allow_dirty:
            raise SystemExit("tools/loadtest has local changes; an official run uses a committed tool "
                             "(--allow-dirty is for development against a local stack only)")
        self.host = load_host_config(args.host_config)
        self.k = int(self.host["config"]["analysis_workers"])
        self.session = Session.sign_in(args.base_url, args.username, args.password,
                                       transport=getattr(args, "transport", None))  # tests: a fake server
        with self.session.client() as http:
            status = self.session.get_json(http, "/api/status")
            limits = self.session.get_json(http, "/api/limits")
        bundles = known_bundles()
        problems = []
        if status.get("state") != "ready":
            problems.append(f"state is {status.get('state')!r}, not 'ready'")
        if status.get("mock") is not False:
            problems.append("the API runs the mock analyzer (mock is not false)")
        if status.get("bundle_manifest_sha256") not in bundles:
            problems.append(f"unknown bundle hash {status.get('bundle_manifest_sha256')!r} (neither F4 nor F5)")
        if self.host["config"].get("analyzer") == "bundle":
            if self.host["config"].get("bundle_manifest_sha256") != status.get("bundle_manifest_sha256"):
                problems.append("the host config's bundle hash differs from /api/status")
        if problems and not args.allow_mock:
            self.session.sign_out()
            raise SystemExit("preflight stops the run: " + "; ".join(problems))
        self.files = {name: audio.make(spec, args.seed) for name, spec in audio.SPECS.items()
                      if name in self.uses}
        self._check_limits(limits)
        self.run_id = new_run_id()
        self.out = ResultFile(args.out, self.run_id, measurement)
        self.stop = threading.Event()
        self.stop_reason: str | None = None
        self._lock = threading.Lock()
        self._consecutive_5xx = 0
        self.records: list[dict] = []
        self.out.write({
            "type": "header", "schema_version": SCHEMA_VERSION, "run_id": self.run_id, "measurement": measurement,
            "started_utc": utc_now(), "operator": args.operator, "host_label": self.host.get("host_label"),
            "client": {"label": args.client_label, "network": args.network, "os": platform.platform(),
                       "python": sys.version.split()[0]},
            "base_url": self.session.base_url, "tool_commit": commit,
            "host_config": {"sha256": sha256_file(args.host_config), **self.host},
            "status": {k: status.get(k) for k in ("state", "versions", "bundle_manifest_sha256", "mock",
                                                  "deferral_on_fit", "checked_at")},
            "bundle": bundles.get(status.get("bundle_manifest_sha256")), "limits": limits,
            "files": {name: f.record() for name, f in self.files.items()},
            "development_overrides": {"allow_mock": bool(args.allow_mock), "allow_dirty": bool(args.allow_dirty)},
        })

    def _check_limits(self, limits: dict) -> None:
        for f in self.files.values():
            s = f.spec
            if len(f.data) > limits["max_size_bytes"] or s.duration_s > limits["max_duration_s"] \
                    or s.extension not in limits["formats"]:
                raise SystemExit(f"{s.name} ({len(f.data)} B, {s.duration_s:.2f} s, {s.extension}) does not fit "
                                 f"GET /api/limits {limits}; the brief's files assume the current limits")

    def note(self, record: dict) -> None:
        """Write one request record and apply the safety rules."""
        record["run_id"] = self.run_id
        self.out.write(record)
        with self._lock:
            self.records.append(record)
            failed = record["status"] is None or record["status"] >= 500
            self._consecutive_5xx = self._consecutive_5xx + 1 if failed else 0
            if self._consecutive_5xx >= STOP_AFTER_5XX:
                self._halt(f"{STOP_AFTER_5XX} consecutive 5xx or network failures")
            if record.get("no_speech_windows"):
                self._halt(f"a 201 had {record['no_speech_windows']} no_speech windows (the audio must keep "
                           "every window)")

    def _halt(self, reason: str) -> None:
        if not self.stop.is_set():
            self.stop_reason = reason
            self.stop.set()
            print(f"STOPPING: {reason}", file=sys.stderr)

    def finish(self, extra: dict | None = None) -> int:
        """Summary first, then a best-effort sign-out (the API may be restarting after a safety stop)."""
        summary = {"type": "summary", "run_id": self.run_id, "ended_utc": utc_now(),
                   "stopped": self.stop_reason, **summarize(self.records, self.k), **(extra or {})}
        self.out.write(summary)
        self.out.close()
        try:
            self.session.sign_out()
        except httpx.HTTPError as exc:
            print(f"sign-out failed ({type(exc).__name__}); the session ends at its idle limit", file=sys.stderr)
        print(json.dumps(summary, indent=2, sort_keys=True))
        print(f"result file: {self.out.path}")
        return 1 if self.stop_reason else 0


@contextlib.contextmanager
def interruptible(run: Run):
    """Ctrl+C ends the run cleanly: the upload threads stop at their next check and the summary is still written."""
    try:
        yield
    except KeyboardInterrupt:
        run._halt("stopped by the operator (Ctrl+C)")


def _start_and_join(run: Run, threads: list[threading.Thread]) -> None:
    for t in threads:
        t.start()
    for t in threads:
        while t.is_alive():
            try:
                t.join(0.5)
            except KeyboardInterrupt:
                run._halt("stopped by the operator (Ctrl+C)")


def summarize(records: list[dict], k: int | None = None) -> dict:
    """Per file and level: counts by status, source and code; latency of 201s; refusals (U3); U4's inputs."""
    groups: dict[str, list[dict]] = {}
    for r in records:
        if r.get("type") != "request":
            continue
        key = r["file"] if r.get("level") is None else f"{r['file']}@{r['level']}"
        groups.setdefault(key, []).append(r)
    out = {}
    for key, rs in sorted(groups.items()):
        by_status: dict[str, int] = {}
        for r in rs:
            label = f"{r['status']}/{r['source']}" + (f"/{r['error_code']}" if r.get("error_code") else "")
            by_status[label] = by_status.get(label, 0) + 1
        ok = [r["latency_s"] for r in rs if r["status"] == 201]
        sends = [r["send_s"] for r in rs if r["status"] == 201 and r.get("send_s") is not None]
        entry = {"requests": len(rs), "by_status": by_status, "latency_201_s": latency_summary(ok),
                 "send_201_s": latency_summary(sends)}
        if rs[0].get("level_seconds"):
            entry["completed_per_minute"] = len(ok) / (rs[0]["level_seconds"] / 60)
        out[key] = entry
    timeouts = [{"file": r["file"], "level": r.get("level"), "status": r["status"], "source": r["source"],
                 "request_id": r.get("request_id")} for r in records if r.get("type") == "request"
                and (r["status"] == 504 or (r["status"] == 503 and r["source"] == "nginx"))]
    at_k = [r["latency_s"] for r in records if r.get("type") == "request" and r["status"] == 201
            and k is not None and r.get("level") == k]
    return {"groups": out,
            "u4": {"k": k, "largest_201_latency_at_k_s": max(at_k) if at_k else None,
                   "timeouts_504_or_nginx_503": timeouts}}


def _upload_loop(run: Run, name: str, deadline: float | None, repeats: int | None, level: int | None,
                 level_seconds: float | None, honor_retry_after: bool) -> None:
    done = 0
    with run.session.client() as http:
        while not run.stop.is_set():
            if repeats is not None and done >= repeats:
                return
            if deadline is not None and time.monotonic() >= deadline:
                return
            record = run.session.upload(http, run.files[name])
            record |= {"level": level, "level_seconds": level_seconds}
            run.note(record)
            done += 1
            if honor_retry_after and record["status"] == 503 and record.get("retry_after"):
                wait = min(float(record["retry_after"]), max(0.0, (deadline or 0) - time.monotonic()))
                run.stop.wait(wait)


def preflight(args) -> int:
    """The checks every run does, plus one short upload (must be 201 with every window kept) and one maximum WAV,
    whose send time gives the client's upload speed (bandwidth risk, brief "Where the load comes from")."""
    run = Run(args, "preflight")
    with interruptible(run), run.session.client() as http:
        short = run.session.upload(http, run.files["short_wav"])
        run.note(short)
        big = run.session.upload(http, run.files["max_wav"])
        run.note(big)
    if run.stop.is_set():
        return run.finish()
    problems = [f"{r['file']} answered {r['status']} {r['error_code']} ({r['source']})"
                for r in (short, big) if r["status"] != 201]
    uplink = (len(run.files["max_wav"].data) * 8 / big["send_s"] / 1e6) if big.get("send_s") else None
    if problems:
        run._halt("; ".join(problems))
    return run.finish({"uplink_mbit_s": uplink})


def u1(args) -> int:
    """U1: one request at a time, `--repeats` each of the 3 s WAV, the maximum WAV and the maximum FLAC."""
    run = Run(args, "U1")
    with interruptible(run):
        for name in ("short_wav", "max_wav", "max_flac"):
            _upload_loop(run, name, None, args.repeats, None, None, honor_retry_after=False)
    return run.finish()


def u2(args) -> int:
    """U2 (and U6 on the host): maximum WAVs at each concurrency level for `--level-seconds`, then a pause."""
    run = Run(args, "U2")
    levels = []
    for level in args.levels:
        if run.stop.is_set():
            break
        start = utc_now()
        deadline = time.monotonic() + args.level_seconds
        threads = [threading.Thread(target=_upload_loop, args=(run, "max_wav", deadline, None, level,
                                                               args.level_seconds, args.honor_retry_after))
                   for _ in range(level)]
        _start_and_join(run, threads)
        levels.append({"level": level, "started_utc": start, "ended_utc": utc_now()})
        print(f"level {level} done", file=sys.stderr)
        if level != args.levels[-1]:
            with interruptible(run):
                run.stop.wait(args.pause_seconds)
    return run.finish({"levels": levels})


def u3(args) -> int:
    """U3: K + 1 concurrent maximum uploads started together, `--rounds` times; every refusal is recorded."""
    run = Run(args, "U3")
    n = run.k + 1
    for i in range(args.rounds):
        if run.stop.is_set():
            break
        barrier = threading.Barrier(n)

        def one():
            with run.session.client() as http:
                barrier.wait()
                record = run.session.upload(http, run.files["max_wav"])
                record |= {"level": n, "level_seconds": None, "round": i}
                run.note(record)

        threads = [threading.Thread(target=one) for _ in range(n)]
        _start_and_join(run, threads)
        if i != args.rounds - 1:
            with interruptible(run):
                run.stop.wait(args.pause_seconds)
    return run.finish({"concurrent": n})


def u7(args) -> int:
    """U7, client side: one upload at a time; before each, the host operator restarts the api container
    (`host.py u7`) and says READY. The worker's VmHWM is read on the host after each upload."""
    run = Run(args, "U7")
    with interruptible(run), run.session.client() as http:
        for name in args.files:
            input(f"[{name}] wait for the host to say READY, then press Enter to upload... ")
            run.note(run.session.upload(http, run.files[name]))
            print(f"[{name}] done: tell the host operator to press Enter", file=sys.stderr)
    return run.finish()
