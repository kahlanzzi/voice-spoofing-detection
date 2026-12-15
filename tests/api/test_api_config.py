import dataclasses
import json
from pathlib import Path

import pytest
import yaml

from api.config import DEFAULT_PATH, ENV_VAR, REPO_ROOT, ApiConfig, config_path, load_api_config, resolve_path

SECTION_9 = {
    "formats": ("wav", "flac", "mp3"),
    "max_size_bytes": 20_971_520,
    "max_duration_s": 60,
    "max_decoded_samples": 10_485_760,
    "audio_deletion": "Deleted when processing finishes",
    "analysis_timeout_s": 10,
    "analysis_workers": 2,
    "analysis_retry_after_s": 5,
    "analysis_worker_start_timeout_s": 40,
    "live_sessions_max": 3,
    "live_max_message_bytes": 65_536,
    "live_window_backlog": 2,
    "live_idle_timeout_s": 30,
    "live_max_session_s": 600,
    "live_sample_rate_min": 8_000,
    "live_sample_rate_max": 192_000,
    "page_size_max": 50,
    "note_max_chars": 2000,
    "stats_time_zone": "UTC",
    "notice_text": "Decision support only. This result estimates whether the recording is synthetic. "
                   "It does not prove fraud and does not verify identity.",
    "analyzer": "mock",
    "bundle_dir": "/app/bundle/bundle-v2",
    "bundle_manifest_sha256": "64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484",
    "mock_deferral_on_fit": 0.0993,
    "temp_dir": None,
    "database_host": "db",
    "database_port": 5432,
    "database_name": "vsd",
    "database_user": "vsd_app",
    "database_pool_max": 4,
    "database_timeout_s": 5,
    "session_idle_minutes": 30,
    "session_absolute_hours": 12,
    "lockout_threshold": 5,
    "lockout_minutes": 15,
    "password_min_chars": 15,
    "password_max_chars": 128,
    "allowed_origins": ("http://localhost:8001", "http://127.0.0.1:8001"),
}


def write_config(tmp_path: Path, **changes) -> Path:
    cfg = yaml.safe_load(DEFAULT_PATH.read_text(encoding="utf-8"))
    for key, value in changes.items():
        if value is ...:
            del cfg[key]
        else:
            cfg[key] = value
    path = tmp_path / "api.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return path


def test_repo_config_has_the_section_9_values(monkeypatch):
    monkeypatch.delenv(ENV_VAR, raising=False)
    assert load_api_config() == ApiConfig(**SECTION_9)


def test_env_var_points_to_another_file(tmp_path, monkeypatch):
    path = write_config(tmp_path, page_size_max=7)
    monkeypatch.setenv(ENV_VAR, str(path))
    assert config_path() == path
    assert load_api_config().page_size_max == 7


def test_default_path_without_env_var(monkeypatch):
    monkeypatch.delenv(ENV_VAR, raising=False)
    assert config_path() == DEFAULT_PATH


@pytest.mark.parametrize("changes", [
    {"page_size_max": ...},               # missing key
    {"max_decoded_samples": ...},         # missing key (D71 (8))
    {"max_decoded_samples": 0},           # must be positive
    {"extra_key": 1},                     # unknown key
    {"max_size_bytes": "20MB"},           # wrong type
    {"max_duration_s": True},             # bool is not an int here
    {"analysis_timeout_s": 30.5},         # float is not an int
    {"mock_deferral_on_fit": 1},          # int is not a float
    {"mock_deferral_on_fit": 1.5},        # outside [0, 1]
    {"note_max_chars": 0},                # must be positive
    {"formats": []},                      # empty
    {"formats": ["WAV"]},                 # not lower case
    {"notice_text": "  "},                # empty notice
    {"temp_dir": 5},                      # neither str nor null
    {"database_path": "var/api.sqlite"},  # the SQLite key is gone (D53 (4)): unknown key
    {"database_host": None},              # required string
    {"database_host": " "},               # empty host
    {"database_port": 0},                 # must be positive
    {"database_port": 70000},             # above 65535
    {"database_port": "5432"},            # not an int
    {"database_name": "Vsd"},             # not a lower-case PostgreSQL name
    {"database_user": "vsd_app; DROP"},   # not a plain name
    {"database_user": "postgres" * 10},   # longer than 63
    {"database_pool_max": 0},             # must be positive
    {"database_timeout_s": 2.5},          # float is not an int
    {"session_idle_minutes": ...},        # sign-in keys are required (§9)
    {"lockout_threshold": 0},             # must be positive
    {"session_absolute_hours": 12.0},     # float is not an int
    {"password_min_chars": True},         # bool is not an int
    {"password_min_chars": 129},          # above password_max_chars
    {"allowed_origins": []},              # empty
    {"allowed_origins": "http://localhost:8001"},   # not a list
    {"allowed_origins": ["http://localhost:8001/"]},  # trailing slash
    {"allowed_origins": ["http://localhost:8001/api"]},  # a path
    {"allowed_origins": ["localhost:8001"]},  # no scheme
    {"allowed_origins": [8001]},          # not a string
], ids=lambda c: next(iter(c)) + "=" + repr(next(iter(c.values()))))
def test_invalid_config_raises(tmp_path, changes):
    with pytest.raises(ValueError):
        load_api_config(write_config(tmp_path, **changes))


def test_unreadable_or_non_mapping_config_raises(tmp_path):
    with pytest.raises(ValueError, match="cannot read"):
        load_api_config(tmp_path / "missing.yaml")
    path = tmp_path / "list.yaml"
    path.write_text("- a\n- b\n", encoding="utf-8")
    with pytest.raises(ValueError, match="mapping"):
        load_api_config(path)


def test_resolve_path_is_relative_to_the_repo_root(tmp_path):
    assert resolve_path("var/uploads") == REPO_ROOT / "var" / "uploads"
    assert resolve_path(str(tmp_path / "uploads")) == tmp_path / "uploads"


def test_the_config_holds_no_database_password():
    text = DEFAULT_PATH.read_text(encoding="utf-8")
    assert "password:" not in text.replace("password_min_chars:", "").replace("password_max_chars:", "")
    assert "VSD_DB_APP_PASSWORD" in text  # it says where the password comes from instead


@pytest.mark.parametrize("workers", [0, -1, True, 1.5, "2", None])
def test_config_rejects_fewer_than_one_worker(tmp_path, workers):
    with pytest.raises(ValueError, match="analysis_workers"):
        load_api_config(write_config(tmp_path, analysis_workers=workers))


def test_config_accepts_one_worker(tmp_path):
    assert load_api_config(write_config(tmp_path, analysis_workers=1)).analysis_workers == 1


@pytest.mark.parametrize("retry_after", [0, 31, 2.5, True])
def test_retry_after_must_be_positive_and_not_exceed_timeout(tmp_path, retry_after):
    with pytest.raises(ValueError, match="analysis_retry_after_s"):
        load_api_config(write_config(tmp_path, analysis_retry_after_s=retry_after))


@pytest.mark.parametrize("start_timeout", [0, -5, 60.0, None])
def test_start_timeout_must_be_positive(tmp_path, start_timeout):
    with pytest.raises(ValueError, match="analysis_worker_start_timeout_s"):
        load_api_config(write_config(tmp_path, analysis_worker_start_timeout_s=start_timeout))


# --- analyzer selection and the bundle pin ---------------------------------------------------------

F5_RECORD = REPO_ROOT / "docs" / "audit_evidence" / "v2_bundle" / "f5_record.json"


def test_bundle_config_differs_only_in_analyzer():
    default, bundle = load_api_config(DEFAULT_PATH), load_api_config(DEFAULT_PATH.with_name("api.bundle.yaml"))
    assert (default.analyzer, bundle.analyzer) == ("mock", "bundle")
    assert dataclasses.replace(bundle, analyzer="mock") == default


def test_the_pin_is_f5():
    record = json.loads(F5_RECORD.read_text(encoding="utf-8"))
    config = load_api_config(DEFAULT_PATH)
    assert config.bundle_manifest_sha256 == record["manifest_sha256"]
    assert config.bundle_dir == f"/app/bundle/{record['bundle_version']}"


@pytest.mark.parametrize("changes", [
    {"analyzer": "Bundle"}, {"analyzer": ""}, {"analyzer": None}, {"analyzer": ...},
    {"bundle_dir": "bundle/bundle-v2"}, {"bundle_dir": ""}, {"bundle_dir": None}, {"bundle_dir": ...},
    {"bundle_manifest_sha256": "edf4a205"}, {"bundle_manifest_sha256": "E" * 64},
    {"bundle_manifest_sha256": "a" * 64 + "\n"}, {"bundle_manifest_sha256": None}, {"bundle_manifest_sha256": ...},
])
def test_invalid_analyzer_settings_are_refused(tmp_path, changes):
    with pytest.raises(ValueError):
        load_api_config(write_config(tmp_path, **changes))


# --- D63 window cap (ADR 0016) ----------------------------------------------------------------------

def test_window_seconds_is_pinned_to_the_preprocessing_profile():
    # The API image does not ship configs/preprocessing.yaml, so the constant stands in for it (G2).
    from api.config import D5_WINDOW_SECONDS, MAX_STORED_WINDOWS
    from api.windows_schema import MAX_WINDOWS
    from src.preprocessing import load_profile

    assert D5_WINDOW_SECONDS == load_profile(REPO_ROOT / "configs" / "preprocessing.yaml").waveform["duration_seconds"]
    assert MAX_STORED_WINDOWS == MAX_WINDOWS == 30


@pytest.mark.parametrize("seconds", [60, 61])
def test_durations_up_to_30_windows_are_accepted(tmp_path, seconds):
    assert load_api_config(write_config(tmp_path, max_duration_s=seconds)).max_duration_s == seconds


@pytest.mark.parametrize("seconds", [62, 600])
def test_a_duration_allowing_more_than_30_windows_is_refused_citing_d63(tmp_path, seconds):
    with pytest.raises(ValueError, match=r"max_duration_s .* D63 stores at most 30"):
        load_api_config(write_config(tmp_path, max_duration_s=seconds))


# --- live analysis /api/live (§4.9, §9; D53 (2), (6)) -------------------------------------------------

LIVE_KEYS = ("live_sessions_max", "live_max_message_bytes", "live_window_backlog", "live_idle_timeout_s",
             "live_max_session_s", "live_sample_rate_min", "live_sample_rate_max")
LIVE_VALUES = (3, 65_536, 2, 30, 600, 8_000, 192_000)  # D75 (P4): L = 3; the other live values confirmed


@pytest.mark.parametrize("name", ["api.yaml", "api.bundle.yaml"])
def test_shipped_configs_load_the_live_values(name):
    config = load_api_config(DEFAULT_PATH.with_name(name))
    assert tuple(getattr(config, key) for key in LIVE_KEYS) == LIVE_VALUES


def test_live_keys_are_positive_and_in_section_9():
    from api.config import POSITIVE, TYPES
    assert all(key in POSITIVE and TYPES[key] is int and key in SECTION_9 for key in LIVE_KEYS)


@pytest.mark.parametrize("key", LIVE_KEYS)
@pytest.mark.parametrize("value", [0, -1, 1.5, True, "1", None, ...])
def test_live_keys_must_be_positive_ints(tmp_path, key, value):
    with pytest.raises(ValueError, match=key if value is not ... else "missing keys"):
        load_api_config(write_config(tmp_path, **{key: value}))


def test_live_sample_rate_min_above_max_is_refused(tmp_path):
    with pytest.raises(ValueError, match="live_sample_rate_min must not exceed live_sample_rate_max"):
        load_api_config(write_config(tmp_path, live_sample_rate_min=48_001, live_sample_rate_max=48_000))


def test_live_sample_rate_min_equal_to_max_is_accepted(tmp_path):
    config = load_api_config(write_config(tmp_path, live_sample_rate_min=48_000, live_sample_rate_max=48_000))
    assert (config.live_sample_rate_min, config.live_sample_rate_max) == (48_000, 48_000)


@pytest.mark.parametrize("cap", [1, 3, 65_535])
def test_live_message_cap_below_two_or_odd_is_refused(tmp_path, cap):
    with pytest.raises(ValueError, match=r"live_max_message_bytes must be an even number of at least 2 .*§4\.9"):
        load_api_config(write_config(tmp_path, live_max_message_bytes=cap))


@pytest.mark.parametrize("cap", [2, 65_536])
def test_live_message_cap_even_and_at_least_two_is_accepted(tmp_path, cap):
    assert load_api_config(write_config(tmp_path, live_max_message_bytes=cap)).live_max_message_bytes == cap
