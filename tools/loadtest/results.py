"""Result files (brief "Result files"): one JSON Lines file per run, a header record first, then one record per
request, all times in UTC. Plus the percentile and summary helpers the measurements share.

The files never hold a password, a session cookie, a client address or audio (brief "Safety rules"): records are
built from explicit fields only, never from a response's headers as a whole.
"""
from __future__ import annotations

import hashlib
import json
import math
import secrets
import subprocess
import threading
from datetime import UTC, datetime
from pathlib import Path

SCHEMA_VERSION = 1
REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL_DIR = Path(__file__).resolve().parent


def utc_now() -> str:
    """UTC, ISO 8601 with Z and milliseconds (api_design §2 uses Z)."""
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def new_run_id() -> str:
    """Sortable and unique: UTC time plus 24 random bits."""
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(3)


def tool_commit() -> dict:
    """The tools/loadtest commit and whether tools/loadtest has local changes (an official run refuses them)."""
    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout
    try:
        sha = git("rev-parse", "HEAD").strip()
        dirty = bool(git("status", "--porcelain", "--", str(TOOL_DIR)).strip())
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"cannot read the tools/loadtest commit with git: {exc}") from exc
    return {"sha": sha, "tools_loadtest_dirty": dirty}


def check_out_dir(out_dir: Path) -> Path:
    """Results are written outside the repository (the decision PR commits them after a secret check)."""
    out = out_dir.resolve()
    if out == REPO_ROOT or REPO_ROOT in out.parents:
        raise SystemExit(f"--out must be outside the repository ({REPO_ROOT}); results are committed only by the "
                         "decision PR, after a secret and token check")
    out.mkdir(parents=True, exist_ok=True)
    return out


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ResultFile:
    """Append-only JSON Lines writer, safe across threads; every line is flushed at once (a crash keeps it)."""

    def __init__(self, out_dir: Path, run_id: str, measurement: str):
        self.path = check_out_dir(out_dir) / f"{run_id}_{measurement}.jsonl"
        if self.path.exists():
            raise SystemExit(f"{self.path} already exists; every run gets a new file")
        self._lock = threading.Lock()
        self._fh = self.path.open("x", encoding="utf-8", newline="\n")

    def write(self, record: dict) -> None:
        line = json.dumps(record, sort_keys=True, allow_nan=False)
        with self._lock:
            self._fh.write(line + "\n")
            self._fh.flush()

    def close(self) -> None:
        with self._lock:
            self._fh.close()


def read_records(path: Path) -> list[dict]:
    """All records of one result file; the first must be the header."""
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not records or records[0].get("type") != "header":
        raise ValueError(f"{path}: the first record is not a header")
    if records[0].get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"{path}: schema_version {records[0].get('schema_version')}, expected {SCHEMA_VERSION}")
    return records


def percentile(values: list[float], q: float) -> float | None:
    """Linear interpolation between closest ranks (NumPy's default, "type 7"); None for no values."""
    if not 0 <= q <= 100:
        raise ValueError("q must be in [0, 100]")
    data = sorted(values)
    if not data:
        return None
    pos = (len(data) - 1) * q / 100
    lo, hi = math.floor(pos), math.ceil(pos)
    return data[lo] + (data[hi] - data[lo]) * (pos - lo)


def latency_summary(values: list[float]) -> dict:
    """n, p50, p95, p99 and max, in seconds."""
    return {"n": len(values), "p50": percentile(values, 50), "p95": percentile(values, 95),
            "p99": percentile(values, 99), "max": max(values) if values else None}
