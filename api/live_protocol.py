"""The live protocol core of WebSocket /api/live (docs/api_design.md §4.9, §5; D52, D53 (6), D63).

Pure: no I/O, no asyncio, no database, no pool, and no torch, librosa, soundfile or soxr. The router
(api/routers/live.py) owns the socket, the timers, the pool and the session re-check; it feeds every
client message to a LiveSession and every window result to a LiveAggregator, and sends what they return.

- Client messages: parse_text(), parse_start() and check_audio() map each fault to its §4.9 code and close
  code (LIVE_ERRORS), raised as LiveError. LiveSession holds the phase machine (L1-R3, approved):
  AWAIT_START -> STREAMING (valid start) -> DRAINING (stop) -> DONE; any error -> DONE.
- Windows: WindowAssembler cuts the received pcm_s16le stream into complete 2 s windows of stream time
  (window i = samples [2·i·rate, 2·(i+1)·rate), start_s = i * 2.0, end_s = (i + 1) * 2.0, the arithmetic of
  src/preprocessing/windows.py complete_windows); the remainder is dropped at stop. The window size is
  computed here, as window_samples() computes it, because that module imports librosa.
- Values: LiveAggregator labels each window with label_windows() and computes the running result and the
  trend with file_decision() (src/risk/aggregate.py), the functions the upload path uses, so a live session
  and an upload of the same samples give the same labels, mean and decision (D52 (5)). running_result is
  null until WARMUP_KEPT kept windows, the trend until TREND_KEPT (D52 (6), (7)); final.running_result is
  null below WARMUP_KEPT kept windows (§4.9 as written, L1-R1).
- Mock: the core never builds a window_update from mock values (L1-R2); ready_message() carries is_mock.

The worker (not this module) decodes a window with pcm_s16le_to_float32(), runs the frozen profile, the D17
speech filter, the model and the calibration on that window, and returns its calibrated p or None.
"""
from __future__ import annotations

import enum
import json
import math
import secrets
from dataclasses import dataclass
from numbers import Real

import numpy as np

from api.config import D5_WINDOW_SECONDS
from api.errors import HTTP_ERRORS, INTERNAL
from api.windows_schema import validate_window_entry
from src.risk.aggregate import file_decision, label_windows, uncertain_band

WINDOW_S = D5_WINDOW_SECONDS
WARMUP_KEPT = 3  # D52 (6)
TREND_KEPT = 5  # D52 (7)
FORMAT = "pcm_s16le"
BYTES_PER_SAMPLE = 2
SESSION_ID_PREFIX = "live_"
START_KEYS = frozenset({"type", "sample_rate", "format"})
STOP_KEYS = frozenset({"type"})

# §4.9 code -> (WebSocket close code, fixed message). No message carries a value, verdict or window (FR-23).
LIVE_ERRORS = {
    "invalid_request": (4400, "The message is not valid."),
    "unsupported_audio": (4400, "The audio format is not supported."),
    "message_too_large": (1009, "The audio message is larger than the size limit."),
    "analysis_unavailable": (1013, "The analysis service is not available."),
    "live_overloaded": (1013, "Too many windows are waiting for analysis."),
    "analysis_timeout": (1013, "The analysis did not finish in time."),
    "session_expired": (4401, HTTP_ERRORS[401][1]),
    "live_idle_timeout": (4408, "No audio was received in time."),
    "live_too_long": (4408, "The live session is longer than the time limit."),
    INTERNAL[0]: (1011, INTERNAL[1]),
}
CLOSE_NORMAL = 1000  # after final


class LiveError(Exception):
    """A §4.9 error: send error_message(code) once, then close with close_code."""

    def __init__(self, code: str):
        if code not in LIVE_ERRORS:
            raise ValueError(f"unknown live error code {code!r}")
        super().__init__(code)
        self.code = code
        self.close_code, self.message = LIVE_ERRORS[code]


class Phase(enum.Enum):
    AWAIT_START = "await_start"
    STREAMING = "streaming"
    DRAINING = "draining"
    DONE = "done"


@dataclass(frozen=True)
class LiveLimits:
    rate_min: int
    rate_max: int
    max_message_bytes: int
    backlog: int
    max_session_s: int
    idle_timeout_s: int

    @classmethod
    def from_config(cls, config) -> LiveLimits:
        return cls(rate_min=config.live_sample_rate_min, rate_max=config.live_sample_rate_max,
                   max_message_bytes=config.live_max_message_bytes, backlog=config.live_window_backlog,
                   max_session_s=config.live_max_session_s, idle_timeout_s=config.live_idle_timeout_s)


@dataclass(frozen=True)
class LivePolicy:
    """The deployed bundle's policy and identity, copied from it once per session (never typed by hand)."""

    threshold: float
    half_width: float
    target_deferral: float
    deferral_on_fit: float
    n_spoof_fit: int
    n_bonafide_fit: int
    model_version: str
    profile_version: str
    policy_version: str
    bundle_manifest_sha256: str

    def identity(self) -> dict:
        """The D63 fields every window_update carries, in the §5 LiveWindowUpdate order."""
        return {"model_version": self.model_version, "profile_version": self.profile_version,
                "policy_version": self.policy_version, "bundle_manifest_sha256": self.bundle_manifest_sha256,
                "threshold": self.threshold, "uncertain_band": list(uncertain_band(self.threshold, self.half_width)),
                "policy_provenance": {
                    "threshold": self.threshold, "half_width": self.half_width,
                    "target_deferral": self.target_deferral, "deferral_on_fit": self.deferral_on_fit,
                    "n_spoof_fit": self.n_spoof_fit, "n_bonafide_fit": self.n_bonafide_fit,
                    "model_version": self.model_version, "bundle_manifest_sha256": self.bundle_manifest_sha256}}


@dataclass(frozen=True)
class LiveWindow:
    """One complete window: index, stream-time start (inclusive) and end (exclusive), its pcm_s16le bytes."""

    index: int
    start_s: float
    end_s: float
    pcm: bytes


def new_live_session_id() -> str:
    """live_ plus 32 lowercase hex characters (§4.9)."""
    return SESSION_ID_PREFIX + secrets.token_hex(16)


def parse_text(text: str) -> dict:
    """A start or stop message with exactly its keys (§5: no unknown fields); else invalid_request."""
    try:
        message = json.loads(text)
    except ValueError:
        raise LiveError("invalid_request") from None
    if not isinstance(message, dict):
        raise LiveError("invalid_request")
    kind = message.get("type")
    expected = START_KEYS if kind == "start" else STOP_KEYS if kind == "stop" else None
    if expected is None or set(message) != expected:
        raise LiveError("invalid_request")
    return message


def parse_start(message: dict, limits: LiveLimits) -> int:
    """The sample rate of a parsed start; unsupported_audio unless it is an int in range and format is pcm_s16le."""
    rate = message["sample_rate"]
    if isinstance(rate, bool) or not isinstance(rate, int) or not limits.rate_min <= rate <= limits.rate_max:
        raise LiveError("unsupported_audio")
    if message["format"] != FORMAT:
        raise LiveError("unsupported_audio")
    return rate


def check_audio(data: bytes, limits: LiveLimits) -> None:
    """message_too_large above the cap (checked first), invalid_request for an odd byte count."""
    if len(data) > limits.max_message_bytes:
        raise LiveError("message_too_large")
    if len(data) % BYTES_PER_SAMPLE:
        raise LiveError("invalid_request")


def pcm_s16le_to_float32(data: bytes) -> np.ndarray:
    """Mono s16le bytes to float32 in [-1, 1), as soundfile reads a PCM_16 file with dtype="float32" (uploads)."""
    return np.frombuffer(data, dtype="<i2").astype(np.float32) * np.float32(1.0 / 32768.0)


def window_size(sample_rate: int, window_s: float = WINDOW_S) -> int:
    """Samples per window, as src.preprocessing.windows.window_samples: ValueError unless a whole number."""
    if isinstance(sample_rate, bool) or not isinstance(sample_rate, int) or sample_rate <= 0:
        raise ValueError(f"sample_rate must be a positive integer, got {sample_rate!r}")
    exact = float(window_s) * sample_rate
    samples = round(exact)
    if samples <= 0 or samples != exact:
        raise ValueError(f"window duration does not map to a whole number of samples at {sample_rate} Hz")
    return samples


class WindowAssembler:
    """Received pcm_s16le bytes into complete windows of stream time; live_too_long past max_session_s."""

    def __init__(self, sample_rate: int, max_session_s: int, window_s: float = WINDOW_S):
        self.sample_rate = sample_rate
        self.window_s = float(window_s)
        self.size = window_size(sample_rate, window_s)
        self.max_samples = max_session_s * sample_rate
        self.total_samples = 0
        self._buffer = bytearray()
        self._next_index = 0

    @property
    def stream_s(self) -> float:
        return self.total_samples / self.sample_rate

    def push(self, data: bytes) -> list[LiveWindow]:
        """Add whole samples (check_audio first); return the windows they complete, in order."""
        samples = len(data) // BYTES_PER_SAMPLE
        if self.total_samples + samples > self.max_samples:
            raise LiveError("live_too_long")
        self.total_samples += samples
        self._buffer += data
        size_bytes = self.size * BYTES_PER_SAMPLE
        windows = []
        while len(self._buffer) >= size_bytes:
            index = self._next_index
            windows.append(LiveWindow(index=index, start_s=index * self.window_s, end_s=(index + 1) * self.window_s,
                                      pcm=bytes(self._buffer[:size_bytes])))
            del self._buffer[:size_bytes]
            self._next_index += 1
        return windows

    def finish(self) -> int:
        """At stop: drop the remainder shorter than one window (D52 (2)); return how many samples were dropped."""
        dropped = len(self._buffer) // BYTES_PER_SAMPLE
        self._buffer.clear()
        return dropped


class LiveSession:
    """The client side of one session: phases (L1-R3), message checks, windows and the backlog of complete
    windows waiting for a worker (the window in flight is not counted, D53)."""

    def __init__(self, limits: LiveLimits):
        self.limits = limits
        self.phase = Phase.AWAIT_START
        self.sample_rate: int | None = None
        self.assembler: WindowAssembler | None = None
        self.waiting = 0
        self.dropped_samples = 0

    def _fail(self, code: str) -> LiveError:
        self.phase = Phase.DONE
        return LiveError(code)

    def on_text(self, text: str) -> str:
        """Handle a text message; return its type ("start" or "stop") or raise LiveError."""
        if self.phase is Phase.DONE:
            raise LiveError("invalid_request")
        try:
            message = parse_text(text)
        except LiveError as exc:
            raise self._fail(exc.code) from None
        if message["type"] == "start":
            if self.phase is not Phase.AWAIT_START:
                raise self._fail("invalid_request")  # repeated start
            try:
                self.sample_rate = parse_start(message, self.limits)
            except LiveError as exc:
                raise self._fail(exc.code) from None
            self.assembler = WindowAssembler(self.sample_rate, self.limits.max_session_s)
            self.phase = Phase.STREAMING
            return "start"
        if self.phase is not Phase.STREAMING:
            raise self._fail("invalid_request")  # stop before start, or a second stop
        self.dropped_samples = self.assembler.finish()
        self.phase = Phase.DRAINING
        return "stop"

    def on_binary(self, data: bytes) -> list[LiveWindow]:
        """Handle an audio message; return the windows it completes, now waiting, or raise LiveError.
        A 0-byte message is accepted and adds nothing; the router does not count it as audio for the idle timer."""
        if self.phase is not Phase.STREAMING:
            raise self._fail("invalid_request")  # audio before ready or after stop
        try:
            check_audio(data, self.limits)
            windows = self.assembler.push(data)
        except LiveError as exc:
            raise self._fail(exc.code) from None
        if self.waiting + len(windows) > self.limits.backlog:
            raise self._fail("live_overloaded")
        self.waiting += len(windows)
        return windows

    def window_started(self) -> None:
        """A waiting window was handed to a worker: it no longer counts against the backlog."""
        if self.waiting <= 0:
            raise ValueError("no window is waiting")
        self.waiting -= 1

    def fail(self, code: str) -> LiveError:
        """End the session for a router-side reason (timeouts, pool, session); return the error to send."""
        return self._fail(code)


def _probability_or_none(p) -> float | None:
    if p is None:
        return None
    if isinstance(p, bool) or not isinstance(p, Real) or not math.isfinite(p) or not 0 <= p <= 1:
        raise ValueError(f"a window's p must be None or a number in [0, 1], got {p!r}")
    return float(p)


def _running_result(kept_p: list[float], policy: LivePolicy) -> dict:
    decision = file_decision(kept_p, policy)
    return {"spoof_probability": decision.spoof_probability, "prediction": decision.prediction,
            "confidence": decision.confidence, "risk_level": decision.risk_level}


class LiveAggregator:
    """Window results, in index order, into window_update and trend messages, and the final message."""

    def __init__(self, policy: LivePolicy):
        self.policy = policy
        self._identity = policy.identity()
        self._kept: list[float] = []
        self._running: dict | None = None
        self._trend: float | None = None
        self._previous_end: float | None = None
        self.windows_total = 0

    @property
    def windows_kept(self) -> int:
        return len(self._kept)

    def add(self, window: LiveWindow, p: float | None) -> tuple[dict, dict]:
        """The window's calibrated p (None if D17 dropped it) into (window_update, trend)."""
        if window.index != self.windows_total:
            raise ValueError(f"window {window.index} arrived, expected {self.windows_total}")
        value = _probability_or_none(p)
        (label,) = label_windows([value], self.policy)
        entry = {"index": window.index, "start_s": float(window.start_s), "end_s": float(window.end_s),
                 "p": value, "label": label}
        self._previous_end = validate_window_entry(entry, window.index, self._previous_end)
        self.windows_total += 1
        if value is not None:
            self._kept.append(value)
            if len(self._kept) >= WARMUP_KEPT:
                self._running = _running_result(self._kept, self.policy)
            if len(self._kept) >= TREND_KEPT:
                self._trend = file_decision(self._kept[-TREND_KEPT:], self.policy).spoof_probability
        update = {"type": "window_update", **self._identity, "window": entry, "running_result": self._running}
        trend = {"type": "trend", "window_index": window.index, "last5_mean_p": self._trend}
        return update, trend

    def final(self, session_id: str) -> dict:
        """After stop, once every complete window has its window_update; then close 1000."""
        running = self._running if len(self._kept) >= WARMUP_KEPT else None
        return {"type": "final", "session_id": session_id, "windows_total": self.windows_total,
                "windows_kept": len(self._kept), "running_result": running}


def ready_message(session_id: str, limits: LiveLimits, is_mock: bool) -> dict:
    return {"type": "ready", "session_id": session_id, "window_s": WINDOW_S, "warmup_kept_windows": WARMUP_KEPT,
            "max_message_bytes": limits.max_message_bytes, "idle_timeout_s": limits.idle_timeout_s,
            "max_session_s": limits.max_session_s, "is_mock": bool(is_mock)}


def error_message(code: str, session_id: str | None = None, retry_after_s: int | None = None) -> dict:
    """The §4.9 error event: no probability, verdict or window. retry_after_s only, and always, with
    analysis_unavailable."""
    if code not in LIVE_ERRORS:
        raise ValueError(f"unknown live error code {code!r}")
    if (code == "analysis_unavailable") != (retry_after_s is not None):
        raise ValueError("retry_after_s goes with analysis_unavailable and only with it")
    message = {"type": "error", "error": {"code": code, "message": LIVE_ERRORS[code][1], "request_id": None},
               "session_id": session_id}
    if retry_after_s is not None:
        message["retry_after_s"] = retry_after_s
    return message
