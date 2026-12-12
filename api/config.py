"""configs/api.yaml: the Stage 17 API settings (docs/api_design.md §9), validated.

The loader refuses a missing key, an unknown key or a value of the wrong type (True for 1, 30.5
for 30), so a typo in the file stops the API at start instead of changing its behaviour.
VSD_API_CONFIG, when set, points to another file (tests, deployments).
"""
from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from api.windows_schema import MAX_WINDOWS

# D63: an upload is scored in complete 2 s windows (D5; the frozen profile's duration_seconds, which the API image
# does not ship as configs/preprocessing.yaml: tests/api/test_api_config.py pins the two together) and at most
# MAX_STORED_WINDOWS are stored, so floor(max_duration_s / D5_WINDOW_SECONDS) must not exceed it. The bundle
# analyzer repeats the check against its own profile at start.
D5_WINDOW_SECONDS = 2.0
MAX_STORED_WINDOWS = MAX_WINDOWS

ENV_VAR = "VSD_API_CONFIG"
REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = REPO_ROOT / "configs" / "api.yaml"

# §9 key -> accepted type (a tuple accepts several; NoneType allows null).
TYPES = {
    "formats": list,
    "max_size_bytes": int,
    "max_duration_s": int,
    "max_decoded_samples": int,
    "audio_deletion": str,
    "analysis_timeout_s": int,
    "analysis_workers": int,
    "analysis_retry_after_s": int,
    "analysis_worker_start_timeout_s": int,
    "live_sessions_max": int,
    "live_max_message_bytes": int,
    "live_window_backlog": int,
    "live_idle_timeout_s": int,
    "live_max_session_s": int,
    "live_sample_rate_min": int,
    "live_sample_rate_max": int,
    "page_size_max": int,
    "note_max_chars": int,
    "stats_time_zone": str,
    "notice_text": str,
    "analyzer": str,
    "bundle_dir": str,
    "bundle_manifest_sha256": str,
    "mock_deferral_on_fit": float,
    "temp_dir": (str, type(None)),
    "database_host": str,
    "database_port": int,
    "database_name": str,
    "database_user": str,
    "database_pool_max": int,
    "database_timeout_s": int,
    "session_idle_minutes": int,
    "session_absolute_hours": int,
    "lockout_threshold": int,
    "lockout_minutes": int,
    "password_min_chars": int,
    "password_max_chars": int,
    "allowed_origins": list,
}
POSITIVE = ("max_size_bytes", "max_duration_s", "max_decoded_samples", "analysis_timeout_s", "analysis_workers",
            "analysis_retry_after_s",
            "analysis_worker_start_timeout_s", "live_sessions_max", "live_max_message_bytes", "live_window_backlog",
            "live_idle_timeout_s", "live_max_session_s", "live_sample_rate_min", "live_sample_rate_max",
            "page_size_max", "note_max_chars",
            "session_idle_minutes", "session_absolute_hours", "lockout_threshold", "lockout_minutes",
            "password_min_chars", "password_max_chars", "database_port", "database_pool_max",
            "database_timeout_s")
ANALYZERS = ("mock", "bundle")
SHA256 = re.compile(r"[0-9a-f]{64}")
# PostgreSQL identifiers in the config (database and role names): plain lower-case names only.
DB_IDENTIFIER = re.compile(r"[a-z_][a-z0-9_]{0,62}")
# An Origin header value: scheme://host[:port], no path, no trailing slash (§4.8 CSRF).
ORIGIN = re.compile(r"https?://[A-Za-z0-9.-]+(:[0-9]{1,5})?")


@dataclass(frozen=True)
class ApiConfig:
    formats: tuple[str, ...]
    max_size_bytes: int
    max_duration_s: int
    max_decoded_samples: int
    audio_deletion: str
    analysis_timeout_s: int
    analysis_workers: int
    analysis_retry_after_s: int
    analysis_worker_start_timeout_s: int
    live_sessions_max: int
    live_max_message_bytes: int
    live_window_backlog: int
    live_idle_timeout_s: int
    live_max_session_s: int
    live_sample_rate_min: int
    live_sample_rate_max: int
    page_size_max: int
    note_max_chars: int
    stats_time_zone: str
    notice_text: str
    analyzer: str
    bundle_dir: str
    bundle_manifest_sha256: str
    mock_deferral_on_fit: float
    temp_dir: str | None
    database_host: str
    database_port: int
    database_name: str
    database_user: str
    database_pool_max: int
    database_timeout_s: int
    session_idle_minutes: int
    session_absolute_hours: int
    lockout_threshold: int
    lockout_minutes: int
    password_min_chars: int
    password_max_chars: int
    allowed_origins: tuple[str, ...]


def config_path() -> Path:
    """The config file to load: $VSD_API_CONFIG if set, else configs/api.yaml in this repo."""
    override = os.environ.get(ENV_VAR)
    return Path(override) if override else DEFAULT_PATH


def _type_ok(value, expected) -> bool:
    if isinstance(value, bool):  # bool is an int subclass; never accept it for a number
        return False
    return isinstance(value, expected)


def load_api_config(path=None) -> ApiConfig:
    """Read the API config with yaml.safe_load; strict keys and types; raise ValueError if invalid."""
    path = Path(path) if path is not None else config_path()
    try:
        cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError(f"cannot read API config {path}: {exc}") from exc
    if not isinstance(cfg, dict):
        raise ValueError(f"{path} must hold a YAML mapping")
    missing = sorted(set(TYPES) - set(cfg))
    extra = sorted(set(cfg) - set(TYPES))
    if missing or extra:
        raise ValueError(f"{path}: missing keys {missing}, unknown keys {extra}")
    for key, expected in TYPES.items():
        if not _type_ok(cfg[key], expected):
            raise ValueError(f"{path}: {key} has the wrong type: {cfg[key]!r}")
    for key in POSITIVE:
        if cfg[key] <= 0:
            raise ValueError(f"{path}: {key} must be > 0, got {cfg[key]!r}")
    formats = cfg["formats"]
    if not formats or not all(isinstance(f, str) and f and f == f.lower() for f in formats):
        raise ValueError(f"{path}: formats must be a non-empty list of lower-case extensions, got {formats!r}")
    windows = math.floor(cfg["max_duration_s"] / D5_WINDOW_SECONDS)
    if windows > MAX_STORED_WINDOWS:
        raise ValueError(f"{path}: max_duration_s {cfg['max_duration_s']} allows {windows} windows of "
                         f"{D5_WINDOW_SECONDS:g} s; D63 stores at most {MAX_STORED_WINDOWS} "
                         f"(floor(max_duration_s / {D5_WINDOW_SECONDS:g}) <= {MAX_STORED_WINDOWS})")
    if cfg["analysis_retry_after_s"] > cfg["analysis_timeout_s"]:
        # The analysis deadline is the longest an analysis holds a worker (D53 (2)).
        raise ValueError(f"{path}: analysis_retry_after_s must not exceed analysis_timeout_s")
    if cfg["live_sample_rate_min"] > cfg["live_sample_rate_max"]:
        raise ValueError(f"{path}: live_sample_rate_min must not exceed live_sample_rate_max")
    if cfg["live_max_message_bytes"] < 2 or cfg["live_max_message_bytes"] % 2:
        # §4.9: a binary message holds whole pcm_s16le samples (2 bytes each), so an even byte count.
        raise ValueError(f"{path}: live_max_message_bytes must be an even number of at least 2 (whole 2-byte "
                         f"pcm_s16le samples, an even byte count, §4.9), got {cfg['live_max_message_bytes']!r}")
    if cfg["analyzer"] not in ANALYZERS:
        raise ValueError(f"{path}: analyzer must be one of {ANALYZERS}, got {cfg['analyzer']!r}")
    if not cfg["bundle_dir"].startswith("/"):  # a mount point in the container, never a folder of the repo
        raise ValueError(f"{path}: bundle_dir must be an absolute path, got {cfg['bundle_dir']!r}")
    if not SHA256.fullmatch(cfg["bundle_manifest_sha256"]):
        raise ValueError(f"{path}: bundle_manifest_sha256 must be 64 lower-case hex characters, "
                         f"got {cfg['bundle_manifest_sha256']!r}")
    if not 0.0 <= cfg["mock_deferral_on_fit"] <= 1.0:
        raise ValueError(f"{path}: mock_deferral_on_fit must be in [0, 1], got {cfg['mock_deferral_on_fit']!r}")
    if not cfg["notice_text"].strip():
        raise ValueError(f"{path}: notice_text must not be empty")
    if not cfg["database_host"].strip():
        raise ValueError(f"{path}: database_host must not be empty")
    if cfg["database_port"] > 65535:
        raise ValueError(f"{path}: database_port must be at most 65535, got {cfg['database_port']!r}")
    for key in ("database_name", "database_user"):
        if not DB_IDENTIFIER.fullmatch(cfg[key]):
            raise ValueError(f"{path}: {key} must be a lower-case PostgreSQL name, got {cfg[key]!r}")
    if cfg["password_min_chars"] > cfg["password_max_chars"]:
        raise ValueError(f"{path}: password_min_chars must not exceed password_max_chars")
    origins = cfg["allowed_origins"]
    if not origins or not all(isinstance(o, str) and ORIGIN.fullmatch(o) for o in origins):
        raise ValueError(f"{path}: allowed_origins must be a non-empty list of scheme://host[:port], got {origins!r}")
    return ApiConfig(**{**cfg, "formats": tuple(formats), "allowed_origins": tuple(origins)})


def resolve_path(value: str) -> Path:
    """A path from config: absolute as given, relative to the repo root otherwise (not the cwd)."""
    path = Path(value)
    return path if path.is_absolute() else REPO_ROOT / path
