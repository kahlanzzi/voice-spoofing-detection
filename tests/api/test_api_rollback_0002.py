"""docs/setup.md "Rolling back schema 0002": the documented SQL, read from the page (never retyped here), run on
the test database. It must remove the ten D63 columns and the version-2 row, keep every analysis row, and leave a
database the next D63 start migrates again."""
from __future__ import annotations

import dataclasses
import re
import textwrap
from pathlib import Path

import pytest

from api.repository import AnalysisRecord, AnalysisRepository
from tests.api._pg import columns, query
from tests.api.conftest import admin_connect
from tests.api.test_api_rollback_0003 import rollback_sql as rollback_0003_sql

SETUP = Path(__file__).resolve().parents[2] / "docs" / "setup.md"
D63_COLUMNS = ["spoof_probability", "threshold", "half_width", "target_deferral", "deferral_on_fit", "n_spoof_fit",
               "n_bonafide_fit", "bundle_manifest_sha256", "windows_json", "windows_schema_version"]

MOCK = AnalysisRecord(
    request_id="req_" + "1" * 32, created_at="2026-12-02T09:00:00Z", prediction="authentic", confidence=0.91,
    risk_level="LOW", model_version="mock", profile_version="preprocessing-v1", policy_version="risk-v1",
    notice="Decision support only.", processing_ms=120, is_mock=True)
REAL = dataclasses.replace(
    MOCK, request_id="req_" + "2" * 32, created_at="2026-12-02T09:00:01Z", model_version="cnn-v1", is_mock=False,
    confidence=0.81, spoof_probability=0.19, threshold=0.633, half_width=0.364, target_deferral=0.1,
    deferral_on_fit=0.0993, n_spoof_fit=100, n_bonafide_fit=120, bundle_manifest_sha256="a" * 64,
    windows_json=[{"index": 0, "start_s": 0.0, "end_s": 2.0, "p": 0.19, "label": "authentic"}],
    windows_schema_version=1)


def rollback_sql() -> str:
    """The one sql block of the section, dedented (it sits inside a numbered list)."""
    text = SETUP.read_text(encoding="utf-8")
    section = re.search(r"^### Rolling back schema 0002\n(.*?)(?=^### )", text, re.M | re.S)
    assert section, "docs/setup.md has no section 'Rolling back schema 0002'"
    blocks = re.findall(r"^( *)```sql\n(.*?)^\1```", section.group(1), re.M | re.S)
    assert len(blocks) == 1, f"expected one sql block, found {len(blocks)}"
    return textwrap.dedent(blocks[0][1])


def test_the_page_holds_one_transaction_for_version_2():
    sql = rollback_sql()
    assert sql.startswith("BEGIN;\n") and sql.rstrip().endswith("COMMIT;")
    assert "DELETE FROM schema_migration WHERE version = 2;" in sql
    assert sorted(re.findall(r"DROP COLUMN (\w+)", sql)) == sorted(D63_COLUMNS)


@pytest.fixture
def repo(db):
    repository = AnalysisRepository(db)
    repository.create_schema()
    return repository


def test_the_documented_rollback_removes_0002_and_keeps_every_row(repo, pg_database):
    repo.add(REAL)
    repo.add(MOCK)
    assert set(D63_COLUMNS) <= set(columns(repo.db, "analysis_record"))

    # As the page says: "Rolling back schema 0003" first, then this block, each as written (its own BEGIN and
    # COMMIT), with psql as postgres in the database.
    with admin_connect(pg_database) as admin:
        admin.execute(rollback_0003_sql())
        admin.execute(rollback_sql())

    left = columns(repo.db, "analysis_record")
    assert not set(D63_COLUMNS) & set(left)
    assert query(repo.db, "SELECT column_name FROM information_schema.columns WHERE table_name = 'analysis_record' "
                          "AND column_name = ANY(%s)", (D63_COLUMNS,)) == []
    assert query(repo.db, "SELECT version FROM schema_migration ORDER BY version") == [(1,)]
    assert query(repo.db, "SELECT request_id, prediction FROM analysis_record ORDER BY request_id") == [
        (MOCK.request_id, MOCK.prediction), (REAL.request_id, REAL.prediction)]
    assert query(repo.db, "SELECT conname FROM pg_constraint WHERE conname = 'analysis_record_d63_all_or_none'") == []

    repo.create_schema()  # the next start applies 0002 (and 0003) again
    assert repo.schema_versions() == [1, 2, 3]
    assert set(D63_COLUMNS) <= set(columns(repo.db, "analysis_record"))
    again = repo.get(REAL.request_id)
    assert again.prediction == REAL.prediction and again.spoof_probability is None  # the deleted values stay gone
    assert repo.get(MOCK.request_id) == MOCK
