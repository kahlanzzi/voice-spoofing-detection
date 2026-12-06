"""live_session storage in PostgreSQL (schema 0003; docs/api_design.md §4.9, §7; FR-25): the exact columns, the
migration on a database that already has schema 2, the refusal of an image without 0003, every CHECK (raw SQL as
vsd_app, the role the API writes with), the write validation of LiveSessionRepository.add, and the round trip."""
from __future__ import annotations

import dataclasses
import shutil

import psycopg
import pytest

import api.repository
from api.db import IntegrityViolation
from api.repository import (LIVE_SESSION_COLUMNS, TABLES, AccountRepository, AnalysisRecord, AnalysisRepository,
                            LiveSessionRecord, LiveSessionRepository, SchemaError)
from tests.api._pg import columns, foreign_keys, query, tables

SECTION_7 = ["session_id", "account_id", "started_at", "ended_at", "end_reason", "sample_rate", "windows_total",
             "windows_kept", "prediction", "spoof_probability", "confidence", "risk_level", "model_version",
             "profile_version", "policy_version", "bundle_manifest_sha256", "latency_p50_ms", "latency_p95_ms",
             "latency_max_ms", "is_mock"]
NOW = "2026-12-06T09:00:00Z"
HASH = "$argon2id$v=19$m=65536,t=3,p=4$c2FsdHNhbHRzYWx0c2FsdA$aGFzaGhhc2hoYXNoaGFzaGhhc2hoYXNoaGFzaGhhc2g"
SHA = "64d7464e" + "0" * 56

LEGACY = AnalysisRecord(
    request_id="req_" + "1" * 32, created_at="2026-12-01T09:00:00Z", prediction="authentic", confidence=0.91,
    risk_level="LOW", model_version="mock", profile_version="preprocessing-v1", policy_version="risk-v1",
    notice="Decision support only.", processing_ms=120, is_mock=True)


def real(account_id: int, **changes) -> LiveSessionRecord:
    """A valid real-model session that passed the warm-up (D52 (6)), with changes applied."""
    record = LiveSessionRecord(
        session_id="live_" + "a" * 32, account_id=account_id, started_at="2026-12-06T09:00:00Z",
        ended_at="2026-12-06T09:00:20Z", end_reason="stopped", sample_rate=16000, windows_total=10,
        windows_kept=8, prediction="synthetic", spoof_probability=0.8125, confidence=0.81, risk_level="HIGH",
        model_version="crnn-v2", profile_version="preprocessing-v1", policy_version="risk-v2",
        bundle_manifest_sha256=SHA, latency_p50_ms=40, latency_p95_ms=90, latency_max_ms=120, is_mock=False)
    return dataclasses.replace(record, **changes)


def mock(account_id: int, **changes) -> LiveSessionRecord:
    """A valid mock session: no result, no manifest; it still answered windows (latencies set)."""
    return real(account_id, **{"session_id": "live_" + "b" * 32, "windows_kept": 2, "prediction": None,
                               "spoof_probability": None, "confidence": None, "risk_level": None,
                               "model_version": "mock", "policy_version": "risk-v1",
                               "bundle_manifest_sha256": None, "is_mock": True, **changes})


NO_RESULT = {"prediction": None, "spoof_probability": None, "confidence": None, "risk_level": None}
NO_LATENCY = {"latency_p50_ms": None, "latency_p95_ms": None, "latency_max_ms": None}


@pytest.fixture
def repo(db):
    repository = AnalysisRepository(db)
    repository.create_schema()
    return repository


@pytest.fixture
def account(repo) -> int:
    return AccountRepository(repo.db).create_account("analyst01", HASH, NOW)


@pytest.fixture
def live(repo) -> LiveSessionRepository:
    return LiveSessionRepository(repo.db)


def stored(db, session_id) -> list[LiveSessionRecord]:
    rows = query(db, f"SELECT {', '.join(LIVE_SESSION_COLUMNS)} FROM live_session WHERE session_id = %s",
                 (session_id,))
    return [LiveSessionRecord(*row) for row in rows]


# --- Columns and migration --------------------------------------------------------------------------

def test_the_table_and_the_record_have_exactly_the_20_section_7_columns_in_order(repo):
    assert list(LIVE_SESSION_COLUMNS) == SECTION_7
    assert columns(repo.db, "live_session") == SECTION_7
    assert foreign_keys(repo.db, "live_session") == [("account", "account_id", "account_id")]
    assert "live_session" in TABLES


def test_an_empty_database_gets_schemas_1_2_and_3(empty_db):
    AnalysisRepository(empty_db).create_schema()
    assert tables(empty_db) == sorted([*TABLES, "schema_migration"])
    assert query(empty_db, "SELECT version, name FROM schema_migration ORDER BY version") == [
        (1, "0001_initial.sql"), (2, "0002_d63_policy_and_windows.sql"), (3, "0003_live_session.sql")]


@pytest.fixture
def schema_2_repo(empty_db, tmp_path, monkeypatch):
    """A database built by an API that knew 0001 and 0002 (v0.2.0), with an analysis, a note and an account."""
    for name in ("0001_initial.sql", "0002_d63_policy_and_windows.sql"):
        shutil.copy(api.repository.SCHEMA_DIR / name, tmp_path / name)
    real_dir = api.repository.SCHEMA_DIR
    monkeypatch.setattr(api.repository, "SCHEMA_DIR", tmp_path)
    repository = AnalysisRepository(empty_db)
    repository.create_schema()
    assert repository.schema_versions() == [1, 2]
    assert "live_session" not in tables(empty_db)
    repository.add(LEGACY)
    account_id = AccountRepository(empty_db).create_account("analyst01", HASH, NOW)
    repository.save_note(LEGACY.request_id, "Called back.", NOW, account_id)
    monkeypatch.setattr(api.repository, "SCHEMA_DIR", real_dir)
    return repository


def row_identities(db) -> list[tuple]:
    return [*query(db, "SELECT ctid, seq FROM analysis_record ORDER BY request_id"),
            *query(db, "SELECT ctid, request_id FROM analysis_note ORDER BY request_id"),
            *query(db, "SELECT ctid, account_id FROM account ORDER BY account_id")]


def test_0003_on_a_schema_2_database_adds_the_table_and_touches_no_row(schema_2_repo):
    before = row_identities(schema_2_repo.db)
    schema_2_repo.create_schema()
    assert schema_2_repo.schema_versions() == [1, 2, 3]
    assert row_identities(schema_2_repo.db) == before
    assert schema_2_repo.get(LEGACY.request_id) == LEGACY
    assert query(schema_2_repo.db, "SELECT COUNT(*) FROM live_session") == [(0,)]
    applied = query(schema_2_repo.db, "SELECT version, name, applied_at FROM schema_migration ORDER BY version")
    schema_2_repo.create_schema()  # a second start changes nothing
    assert query(schema_2_repo.db, "SELECT version, name, applied_at FROM schema_migration ORDER BY version") == \
        applied


def test_an_image_without_0003_refuses_a_schema_3_database(repo, tmp_path, monkeypatch):
    assert repo.schema_versions() == [1, 2, 3]
    for name in ("0001_initial.sql", "0002_d63_policy_and_windows.sql"):
        shutil.copy(api.repository.SCHEMA_DIR / name, tmp_path / name)
    monkeypatch.setattr(api.repository, "SCHEMA_DIR", tmp_path)
    with pytest.raises(SchemaError, match=r"\[3\]"):
        AnalysisRepository(repo.db).create_schema()


# --- The CHECKs, as vsd_app with raw SQL (the database refuses what add() would) ------------------------

class Refused(Exception):
    """Raised out of the transaction (so it rolls back) with the name of the constraint the server reported."""


def insert_raw(db, record: LiveSessionRecord) -> None:
    placeholders = ", ".join("%s" for _ in LIVE_SESSION_COLUMNS)
    with db.transaction() as conn:
        try:
            conn.execute(f"INSERT INTO live_session ({', '.join(LIVE_SESSION_COLUMNS)}) VALUES ({placeholders})",
                         dataclasses.astuple(record))
        except psycopg.errors.CheckViolation as exc:
            raise Refused(exc.diag.constraint_name) from None


# Each bad row breaks one rule; where a value necessarily breaks two (the column CHECK and a table rule), both
# names are accepted. windows_total >= 0 is implied by 0 <= windows_kept <= windows_total, so it fires with it.
BAD_ROWS = {
    "session-id-format": ({"session_id": "live_" + "A" * 32}, {"live_session_session_id_check"}),
    "session-id-prefix": ({"session_id": "req_" + "a" * 32}, {"live_session_session_id_check"}),
    "started-at-format": ({"started_at": "2026-12-06 09:00:00"}, {"live_session_started_at_check"}),
    "ended-at-offset": ({"ended_at": "2026-12-06T09:00:20+00:00"}, {"live_session_ended_at_check"}),
    "ends-before-start": ({"ended_at": "2026-12-06T08:59:59Z"}, {"live_session_ends_after_start"}),
    "end-reason": ({"end_reason": "crashed"}, {"live_session_end_reason_check"}),
    "sample-rate": ({"sample_rate": 0}, {"live_session_sample_rate_check"}),
    "total-negative": ({"windows_total": -1, "windows_kept": 0, **NO_RESULT},
                       {"live_session_windows_total_check", "live_session_kept_within_total"}),
    "kept-negative": ({"windows_total": 0, "windows_kept": -1, **NO_RESULT, **NO_LATENCY},
                      {"live_session_kept_within_total"}),
    "kept-above-total": ({"windows_total": 3, "windows_kept": 4}, {"live_session_kept_within_total"}),
    "prediction-value": ({"prediction": "fake"},
                         {"live_session_prediction_check", "live_session_risk_of_prediction"}),
    "probability-above-1": ({"spoof_probability": 1.5}, {"live_session_spoof_probability_check"}),
    "probability-nan": ({"spoof_probability": float("nan")}, {"live_session_spoof_probability_check"}),
    "probability-infinity": ({"spoof_probability": float("inf")}, {"live_session_spoof_probability_check"}),
    "confidence-negative": ({"confidence": -0.1}, {"live_session_confidence_check"}),
    "risk-level-value": ({"risk_level": "SEVERE"},
                         {"live_session_risk_level_check", "live_session_risk_of_prediction"}),
    "risk-of-prediction": ({"risk_level": "MEDIUM"}, {"live_session_risk_of_prediction"}),
    "sha-format": ({"bundle_manifest_sha256": "ABC"}, {"live_session_bundle_manifest_sha256_check"}),
    "p50-negative": ({"latency_p50_ms": -1}, {"live_session_latency_p50_ms_check"}),
    "p95-negative": ({"latency_p50_ms": 0, "latency_p95_ms": -1},
                     {"live_session_latency_p95_ms_check", "live_session_latency_order"}),
    "max-negative": ({"latency_p50_ms": 0, "latency_p95_ms": 0, "latency_max_ms": -1},
                     {"live_session_latency_max_ms_check", "live_session_latency_order"}),
    "result-partial": ({"confidence": None}, {"live_session_result_all_or_none"}),
    "result-before-warmup": ({"windows_kept": 2}, {"live_session_result_after_warmup"}),
    "no-result-after-warmup": ({"windows_kept": 3, **NO_RESULT}, {"live_session_result_after_warmup"}),
    "real-without-sha": ({"bundle_manifest_sha256": None, **NO_RESULT, "windows_kept": 2},
                         {"live_session_bundle_unless_mock"}),
    "mock-with-sha": ({"is_mock": True, **NO_RESULT, "windows_kept": 2}, {"live_session_bundle_unless_mock"}),
    "mock-with-result": ({"is_mock": True, "bundle_manifest_sha256": None}, {"live_session_no_mock_result"}),
    "latency-partial": ({"latency_p95_ms": None}, {"live_session_latency_all_or_none"}),
    "latency-without-window": ({"windows_total": 0, "windows_kept": 0, **NO_RESULT},
                               {"live_session_latency_when_answered"}),
    "no-latency-with-windows": ({**NO_LATENCY}, {"live_session_latency_when_answered"}),
    "latency-order": ({"latency_p50_ms": 100, "latency_p95_ms": 90}, {"live_session_latency_order"}),
}


def test_the_valid_rows_are_accepted_as_raw_sql(repo, account):
    insert_raw(repo.db, real(account))
    insert_raw(repo.db, mock(account))
    insert_raw(repo.db, mock(account, session_id="live_" + "c" * 32, windows_total=0, windows_kept=0,
                             end_reason="disconnected", **NO_LATENCY))
    assert query(repo.db, "SELECT COUNT(*) FROM live_session") == [(3,)]


@pytest.mark.parametrize("changes, names", BAD_ROWS.values(), ids=BAD_ROWS.keys())
def test_every_check_refuses_a_bad_row(repo, account, changes, names):
    with pytest.raises(Refused) as refused:
        insert_raw(repo.db, real(account, **changes))
    assert str(refused.value) in names
    assert query(repo.db, "SELECT COUNT(*) FROM live_session") == [(0,)]


def test_every_named_constraint_of_0003_is_exercised(repo):
    named = {name for (name,) in query(repo.db, "SELECT conname FROM pg_constraint WHERE contype = 'c' "
                                                "AND conrelid = 'live_session'::regclass")}
    covered = set().union(*(names for _, names in BAD_ROWS.values()))
    assert named == covered


def test_an_unknown_account_is_refused(repo):
    with pytest.raises(IntegrityViolation, match="ForeignKeyViolation"):
        insert_raw(repo.db, real(999))


def test_a_null_in_a_required_column_is_refused(repo, account):
    with pytest.raises(IntegrityViolation, match="NotNullViolation"):
        insert_raw(repo.db, real(account, end_reason=None))


# --- LiveSessionRepository.add ------------------------------------------------------------------

def test_add_round_trips_bit_for_bit(live, account):
    p = 1 - 2 ** -53
    record = real(account, spoof_probability=p, confidence=1.0)
    live.add(record)
    live.add(mock(account))
    assert stored(live.db, record.session_id) == [record]
    assert stored(live.db, record.session_id)[0].spoof_probability.hex() == p.hex()
    assert stored(live.db, mock(account).session_id) == [mock(account)]


@pytest.mark.parametrize("changes, message", [
    ({"session_id": "live_" + "a" * 31}, "session_id"),
    ({"account_id": 0}, "account_id"),
    ({"account_id": True}, "account_id"),
    ({"started_at": "2026-12-06T09:00:00.5Z"}, "started_at"),
    ({"ended_at": "2026-12-06T08:00:00Z"}, "before started_at"),
    ({"end_reason": "crashed"}, "end_reason"),
    ({"sample_rate": 16000.0}, "sample_rate"),
    ({"windows_total": -1, "windows_kept": 0, **NO_RESULT, **NO_LATENCY}, "windows_kept"),
    ({"windows_kept": 11}, "windows_kept"),
    ({"confidence": None}, "all four values"),
    ({"windows_kept": 2}, "running result is null"),
    ({"prediction": "fake"}, "FR-07"),
    ({"risk_level": "LOW"}, "FR-07"),
    ({"spoof_probability": float("nan")}, "finite floats"),
    ({"spoof_probability": 1}, "finite floats"),
    ({"confidence": 0.8125}, r"round\(max\(p, 1 - p\), 2\)"),
    ({"is_mock": True, "bundle_manifest_sha256": None}, "mock session never stores"),
    ({"model_version": ""}, "model_version"),
    ({"bundle_manifest_sha256": None, **NO_RESULT, "windows_kept": 2}, "exactly when the session is not mock"),
    ({"bundle_manifest_sha256": "A" * 64}, "64 lower-case hex"),
    ({"is_mock": 0}, "is_mock must be a bool"),
    ({"latency_p95_ms": None}, "three non-negative integer latencies"),
    ({"latency_max_ms": 120.0}, "three non-negative integer latencies"),
    ({"latency_p50_ms": 100}, "ordered"),
    ({"windows_total": 0, "windows_kept": 0, **NO_RESULT}, "no answered window"),
])
def test_add_refuses_an_invalid_record_and_writes_nothing(live, account, changes, message):
    with pytest.raises(ValueError, match=message):
        live.add(dataclasses.replace(real(account), **changes))
    assert query(live.db, "SELECT COUNT(*) FROM live_session") == [(0,)]


def test_a_duplicate_session_id_is_refused(live, account):
    live.add(real(account))
    with pytest.raises(IntegrityViolation, match="UniqueViolation"):
        live.add(real(account, end_reason="error"))
    assert stored(live.db, real(account).session_id) == [real(account)]
