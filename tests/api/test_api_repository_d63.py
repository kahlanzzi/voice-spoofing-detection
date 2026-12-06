"""D63 storage in PostgreSQL (schema 0002, ADR 0016, docs/api_design.md §7): the migration on a database that
already has schema 1, the all-or-none rule, write validation, the JSONB binary64 round trip, and which reads
load the window array. Run as vsd_app, like the other repository tests."""
from __future__ import annotations

import dataclasses
import shutil

import pytest

import api.repository
from api.db import IntegrityViolation
from api.repository import LEGACY_COLUMNS, AnalysisRecord, AnalysisRepository, HistoryQuery
from tests.api._pg import query

SHA = "64d7464e" + "0" * 56

LEGACY = AnalysisRecord(
    request_id="req_" + "1" * 32, created_at="2026-12-01T09:00:00Z", prediction="authentic", confidence=0.91,
    risk_level="LOW", model_version="mock", profile_version="preprocessing-v1", policy_version="risk-v1",
    notice="Decision support only.", processing_ms=120, is_mock=True)

WINDOWS = [
    {"index": 0, "start_s": 0.0, "end_s": 2.0, "p": None, "label": "no_speech"},
    {"index": 1, "start_s": 2.0, "end_s": 4.0, "p": 0.1, "label": "authentic"},
    {"index": 2, "start_s": 4.0, "end_s": 6.0, "p": 1 / 3, "label": "authentic"},
]
REAL = dataclasses.replace(
    LEGACY, request_id="req_" + "2" * 32, created_at="2026-12-01T09:00:01Z", model_version="crnn-v2",
    policy_version="risk-v2", is_mock=False, confidence=0.78, spoof_probability=0.21666666666666667,
    threshold=0.633, half_width=0.364, target_deferral=0.1, deferral_on_fit=0.0993, n_spoof_fit=100,
    n_bonafide_fit=120, bundle_manifest_sha256=SHA, windows_json=WINDOWS, windows_schema_version=1)
D63_FIELDS = [f.name for f in dataclasses.fields(AnalysisRecord)][len(LEGACY_COLUMNS):]


@pytest.fixture
def repo(db):
    repository = AnalysisRepository(db)
    repository.create_schema()
    return repository


@pytest.fixture
def schema_1_repo(empty_db, tmp_path, monkeypatch):
    """A database built by an API that only knew 0001 (production before D63), with one legacy row."""
    shutil.copy(api.repository.SCHEMA_DIR / "0001_initial.sql", tmp_path / "0001_initial.sql")
    real_dir = api.repository.SCHEMA_DIR
    monkeypatch.setattr(api.repository, "SCHEMA_DIR", tmp_path)
    repository = AnalysisRepository(empty_db)
    repository.create_schema()
    assert repository.schema_versions() == [1]
    placeholders = ", ".join("%s" for _ in LEGACY_COLUMNS)
    query(empty_db, f"INSERT INTO analysis_record ({', '.join(LEGACY_COLUMNS)}) VALUES ({placeholders})",
          dataclasses.astuple(LEGACY)[:len(LEGACY_COLUMNS)])
    monkeypatch.setattr(api.repository, "SCHEMA_DIR", real_dir)
    return repository


def row_identity(repo, request_id):
    return query(repo.db, "SELECT ctid, seq FROM analysis_record WHERE request_id = %s", (request_id,))


def test_0002_on_a_schema_1_database_keeps_legacy_rows_with_null_d63_values(schema_1_repo):
    before = row_identity(schema_1_repo, LEGACY.request_id)
    schema_1_repo.create_schema()
    assert schema_1_repo.schema_versions() == [1, 2, 3]
    assert schema_1_repo.get(LEGACY.request_id) == LEGACY
    assert all(getattr(schema_1_repo.get(LEGACY.request_id), name) is None for name in D63_FIELDS)
    assert row_identity(schema_1_repo, LEGACY.request_id) == before  # adding nullable columns rewrites no row


def test_a_second_start_after_0002_changes_nothing(schema_1_repo):
    schema_1_repo.create_schema()
    applied = query(schema_1_repo.db, "SELECT version, name, applied_at FROM schema_migration ORDER BY version")
    before = row_identity(schema_1_repo, LEGACY.request_id)
    schema_1_repo.create_schema()
    assert query(schema_1_repo.db, "SELECT version, name, applied_at FROM schema_migration ORDER BY version") == applied
    assert row_identity(schema_1_repo, LEGACY.request_id) == before
    schema_1_repo.add(REAL)  # the migrated database takes a real D63 result
    assert schema_1_repo.get_stored(REAL.request_id)[0] == REAL


def test_real_and_mock_records_round_trip(repo):
    repo.add(REAL)
    repo.add(LEGACY)
    assert repo.get(REAL.request_id) == REAL
    assert repo.get_stored(REAL.request_id)[0] == REAL
    assert repo.get(LEGACY.request_id) == LEGACY


@pytest.mark.parametrize("p", [5e-324, 1 - 2 ** -53, 0.1, 1 / 3])
def test_window_p_reads_back_bit_identical(repo, p):
    windows = [{"index": 0, "start_s": 0.0, "end_s": 2.0, "p": p, "label": "authentic"}]
    record = dataclasses.replace(REAL, request_id=f"req_{abs(hash(p)) % 16 ** 32:032x}", windows_json=windows,
                                 spoof_probability=p)
    repo.add(record)
    stored = repo.get(record.request_id)
    assert stored.windows_json[0]["p"].hex() == p.hex()
    assert stored.spoof_probability.hex() == p.hex()


@pytest.mark.parametrize("record", [
    dataclasses.replace(LEGACY, spoof_probability=0.2),
    dataclasses.replace(REAL, windows_json=None, windows_schema_version=None),
    dataclasses.replace(REAL, bundle_manifest_sha256=None),
], ids=["legacy-plus-probability", "real-without-windows", "real-without-hash"])
def test_partial_d63_rows_are_rejected_by_the_all_or_none_check(repo, record):
    with pytest.raises(IntegrityViolation, match="CheckViolation"):
        repo.add(record)
    assert repo.count() == 0


@pytest.mark.parametrize("column, value", [
    ("spoof_probability", 1.5), ("threshold", -0.1), ("half_width", -0.01), ("deferral_on_fit", 1.1),
    ("n_spoof_fit", 0), ("bundle_manifest_sha256", "ABC"), ("windows_schema_version", 2),
])
def test_out_of_range_d63_values_are_rejected_by_the_database(repo, column, value):
    names = [f.name for f in dataclasses.fields(AnalysisRecord)]
    values = [value if name == column else v for name, v in zip(names, dataclasses.astuple(REAL))]
    values[names.index("windows_json")] = '[{"index": 0}]'
    with pytest.raises(IntegrityViolation, match="CheckViolation"):
        query(repo.db, f"INSERT INTO analysis_record ({', '.join(names)}) VALUES "
                       f"({', '.join('%s::jsonb' if n == 'windows_json' else '%s' for n in names)})", values)


@pytest.mark.parametrize("windows_json", ['{"index": 0}', '[]', "[" + ", ".join(['{}'] * 31) + "]"],
                         ids=["object", "empty", "31"])
def test_the_database_rejects_a_window_array_of_the_wrong_shape(repo, windows_json):
    names = [f.name for f in dataclasses.fields(AnalysisRecord)]
    values = list(dataclasses.astuple(REAL))
    values[names.index("windows_json")] = windows_json
    with pytest.raises(IntegrityViolation, match="CheckViolation"):
        query(repo.db, f"INSERT INTO analysis_record ({', '.join(names)}) VALUES "
                       f"({', '.join('%s::jsonb' if n == 'windows_json' else '%s' for n in names)})", values)


@pytest.mark.parametrize("change, match", [
    ({"windows_json": [{**WINDOWS[0], "p": 0.2}]}, "p must be null"),
    ({"windows_json": [{**WINDOWS[1], "index": 0, "start_s": 0.0, "end_s": 2.0, "p": float("nan")}]}, "finite float"),
    ({"windows_schema_version": 2}, "windows_schema_version must be 1"),
], ids=["p-with-no-speech", "nan", "version"])
def test_add_validates_the_windows_before_writing(repo, change, match):
    with pytest.raises(ValueError, match=match):
        repo.add(dataclasses.replace(REAL, **change))
    assert repo.count() == 0


def test_history_and_stats_do_not_load_windows_but_the_detail_does(repo):
    uncertain = dataclasses.replace(REAL, prediction="uncertain", risk_level="MEDIUM")  # awaits a note (§4.7)
    repo.add(uncertain)
    summary = dataclasses.replace(uncertain, windows_json=None)
    assert repo.history(HistoryQuery(), limit=10, offset=0).items == [(summary, None)]
    assert summary.spoof_probability == REAL.spoof_probability and summary.windows_schema_version == 1
    figures = repo.stats("2026-12-01", "2026-12-01", "2026-12-01", recent_limit=5)
    assert figures.awaiting_recent == [(summary, None)]
    assert repo.get_stored(REAL.request_id) == (uncertain, None)
    assert repo.get(REAL.request_id).windows_json == WINDOWS


@pytest.mark.parametrize("half_width", [float("nan"), float("inf"), 1.5], ids=["nan", "inf", "1.5"])
def test_half_width_outside_0_1_is_rejected_by_the_database(repo, half_width):
    # BETWEEN 0 AND 1: PostgreSQL orders NaN above every number, so a ">= 0" CHECK would have taken NaN and +inf.
    with pytest.raises(IntegrityViolation, match="CheckViolation"):
        repo.add(dataclasses.replace(REAL, half_width=half_width))
    assert repo.count() == 0


@pytest.mark.parametrize("half_width", [0.0, 1.0])
def test_half_width_bounds_0_and_1_are_stored(repo, half_width):
    record = dataclasses.replace(REAL, half_width=half_width)
    repo.add(record)
    assert repo.get(record.request_id).half_width == half_width
