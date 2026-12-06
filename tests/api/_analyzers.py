"""Test analyzers that run inside spawned pool workers (api/pool.py).

A spawned worker unpickles its factory by reference, so these live in an importable module, not in a test
file. They talk to the test only through files in a control folder:
- build_<n>: one file per analyzer build (n is the build's ordinal, taken with an exclusive create);
- mode: when present, its text sets what analyze() does for every worker (app-level tests);
- a job file whose bytes start with "cmd:" sets what analyze() does for that job (pool-level tests);
- started_<pid>: written when a job starts; release: lets a "wait" job finish.
A live window job (window_p) has no file: its sample rate picks the command (WINDOW_COMMANDS).
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from api.analyzer import AnalysisOutcome, AnalyzerInfo, AnalyzerUnavailable, MockAnalyzer, NoSpeech

WAIT_LIMIT_S = 60
# Sample rate of a window job -> command; any other rate scores WINDOW_P (pool-level tests).
WINDOW_COMMANDS = {8001: "hang", 8002: "exit", 8003: "error", 8004: "unavailable", 8005: "bad_reply", 8006: "wait",
                   8007: "dropped"}
WINDOW_P = 0.25


def take_build_ordinal(control: Path) -> int:
    n = 1
    while True:
        try:
            fd = os.open(control / f"build_{n}", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            n += 1
            continue
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return n


def builds(control: Path) -> int:
    return len(list(Path(control).glob("build_*")))


def started(control: Path) -> list[Path]:
    return sorted(Path(control).glob("started_*"))


class ScriptedAnalyzer(MockAnalyzer):
    """MockAnalyzer outcomes, unless the job file or the control folder's mode says otherwise.

    Commands: hang (sleep past any timeout), wait (until control/release exists), exit (os._exit: the
    worker dies mid-job), error (RuntimeError), unavailable (AnalyzerUnavailable), no_speech (NoSpeech, D63), modules (write which
    database modules this process has imported to control/modules_<pid>.json).
    fail_from_build: builds with this ordinal or later raise (start-up hook failure).
    start_delay_s: sleep this long while building (start timeout).
    pid_versions: report the pid as model_version, so workers disagree on info()."""

    def __init__(self, control: str, fail_from_build: int | None = None, start_delay_s: float = 0.0,
                 pid_versions: bool = False, ready: bool = True, deferral_on_fit: float = 0.0993):
        super().__init__(deferral_on_fit)
        self.control = Path(control)
        self.build = take_build_ordinal(self.control)
        self.pid_versions = pid_versions
        self.ready = ready
        if start_delay_s:
            time.sleep(start_delay_s)
        if fail_from_build is not None and self.build >= fail_from_build:
            raise RuntimeError(f"start-up hook failed on build {self.build}")

    def command(self, path: Path) -> str | None:
        head = Path(path).read_bytes()[:64]
        if head.startswith(b"cmd:"):
            return head[4:].split(b"\n", 1)[0].decode()
        mode = self.control / "mode"
        return mode.read_text().strip() if mode.exists() else None

    def analyze(self, path: Path) -> AnalysisOutcome:
        command = self.command(path)
        (self.control / f"started_{os.getpid()}_{time.monotonic_ns()}").touch()
        if command == "hang":
            time.sleep(3600)
        elif command == "wait":
            deadline = time.monotonic() + WAIT_LIMIT_S
            while not (self.control / "release").exists() and time.monotonic() < deadline:
                time.sleep(0.01)
        elif command == "exit":
            os._exit(3)
        elif command == "error":
            raise RuntimeError("analyzer error for the test")
        elif command == "unavailable":
            raise AnalyzerUnavailable()
        elif command == "no_speech":
            raise NoSpeech()
        elif command == "modules":
            loaded = {name: name in sys.modules for name in ("api.db", "api.repository", "psycopg", "psycopg_pool")}
            (self.control / f"modules_{os.getpid()}.json").write_text(json.dumps(loaded))
        return super().analyze(path)

    def window_p(self, pcm: bytes, sample_rate: int) -> float | None:
        command = WINDOW_COMMANDS.get(sample_rate)
        (self.control / f"started_{os.getpid()}_{time.monotonic_ns()}").touch()
        if command == "hang":
            time.sleep(3600)
        elif command == "wait":
            deadline = time.monotonic() + WAIT_LIMIT_S
            while not (self.control / "release").exists() and time.monotonic() < deadline:
                time.sleep(0.01)
        elif command == "exit":
            os._exit(3)
        elif command == "error":
            raise RuntimeError("analyzer error for the test")
        elif command == "unavailable":
            raise AnalyzerUnavailable()
        elif command == "bad_reply":
            return "not a probability"  # type: ignore[return-value]
        elif command == "dropped":
            return None
        return WINDOW_P

    def info(self) -> AnalyzerInfo:
        info = super().info()
        if self.pid_versions:
            info = AnalyzerInfo(**{**info.__dict__, "model_version": f"pid-{os.getpid()}"})
        return AnalyzerInfo(**{**info.__dict__, "ready": self.ready})


class FakeAnalyzer(MockAnalyzer):
    """A picklable stand-in for app-level tests: a fixed error or outcome, and info() fields overridden."""

    def __init__(self, ready: bool = True, error: BaseException | None = None, outcome: AnalysisOutcome | None = None,
                 info_overrides: dict | None = None, deferral_on_fit: float = 0.1):
        super().__init__(deferral_on_fit)
        self.ready, self.error, self.outcome = ready, error, outcome
        self.info_overrides = info_overrides or {}

    def analyze(self, path: Path) -> AnalysisOutcome:
        if self.error is not None:
            raise self.error
        return self.outcome or super().analyze(path)

    def info(self) -> AnalyzerInfo:
        return AnalyzerInfo(**{**super().info().__dict__, "ready": self.ready, **self.info_overrides})


# LiveFakeAnalyzer: the first int16 sample of a window picks what window_p does, so one session can mix
# results and failures window by window. 1..1000 -> p = s / 1000; 0 -> WINDOW_P; negative -> a command.
LIVE_COMMANDS = {-1: "hang", -2: "exit", -3: "error", -4: "unavailable", -5: "dropped", -6: "wait"}
LIVE_POLICY = {"threshold": 0.5, "half_width": 0.1, "target_deferral": 0.1, "n_spoof_fit": 100,
               "n_bonafide_fit": 120}
LIVE_SHA = "ab" * 32
LIVE_MODEL_VERSION = "live-fake-v1"


class LiveFakeAnalyzer(ScriptedAnalyzer):
    """A real (not mock) analyzer for /api/live tests: a bundle hash and policy values in info(), and window_p
    scripted by each window's first sample (LIVE_COMMANDS). A wait command blocks until control/release."""

    def window_p(self, pcm: bytes, sample_rate: int) -> float | None:
        first = int.from_bytes(pcm[:2], "little", signed=True)
        command = LIVE_COMMANDS.get(first)
        (self.control / f"started_{os.getpid()}_{time.monotonic_ns()}").touch()
        if command == "hang":
            time.sleep(3600)
        elif command == "wait":
            deadline = time.monotonic() + WAIT_LIMIT_S
            while not (self.control / "release").exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            return WINDOW_P
        elif command == "exit":
            os._exit(3)
        elif command == "error":
            raise RuntimeError("analyzer error for the test")
        elif command == "unavailable":
            raise AnalyzerUnavailable()
        elif command == "dropped":
            return None
        return min(first, 1000) / 1000 if first > 0 else WINDOW_P

    def info(self) -> AnalyzerInfo:
        info = super().info()
        return AnalyzerInfo(**{**info.__dict__, "mock": False, "bundle_manifest_sha256": LIVE_SHA,
                               "model_version": LIVE_MODEL_VERSION, **LIVE_POLICY})
