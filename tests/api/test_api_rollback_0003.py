"""docs/setup.md "Rolling back schema 0003": the documented SQL, read from the page (never retyped here), run on
the test database. It must remove the live_session table and the version-3 row, keep every row of the other tables,
and leave a database the next L1 start migrates again (with an empty table)."""
from __future__ import annotations

import re
import textwrap
from pathlib import Path

from api.repository import TABLES, AccountRepository, AnalysisRecord, AnalysisRepository, LiveSessionRecord, \
    LiveSessionRepository
from tests.api._pg import query, tables
from tests.api.conftest import admin_connect

SETUP = Path(__file__).resolve().parents[2] / "docs" / "setup.md"
NOW = "2026-12-06T09:00:00Z"
HASH = "$argon2id$v=19$m=65536,t=3,p=4$c2FsdHNhbHRzYWx0c2FsdA$aGFzaGhhc2hoYXNoaGFzaGhhc2hoYXNoaGFzaGhhc2g"

RECORD = AnalysisRecord(
    request_id="req_" + "1" * 32, created_at="2026-12-06T08:00:00Z", prediction="authentic", confidence=0.91,
    risk_level="LOW", model_version="mock", profile_version="preprocessing-v1", policy_version="risk-v1",
    notice="Decision support only.", processing_ms=120, is_mock=True)


def live_record(account_id: int) -> LiveSessionRecord:
    return LiveSessionRecord(
        session_id="live_" + "a" * 32, account_id=account_id, started_at="2026-12-06T09:00:00Z",
        ended_at="2026-12-06T09:00:20Z", end_reason="stopped", sample_rate=16000, windows_total=10,
        windows_kept=8, prediction="synthetic", spoof_probability=0.8125, confidence=0.81, risk_level="HIGH",
        model_version="crnn-v2", profile_version="preprocessing-v1", policy_version="risk-v2",
        bundle_manifest_sha256="64d7464e" + "0" * 56, latency_p50_ms=40, latency_p95_ms=90, latency_max_ms=120,
        is_mock=False)


def rollback_sql() -> str:
    """The one sql block of the section, dedented (it sits inside a numbered list)."""
    text = SETUP.read_text(encoding="utf-8")
    section = re.search(r"^### Rolling back schema 0003\n(.*?)(?=^### )", text, re.M | re.S)
    assert section, "docs/setup.md has no section 'Rolling back schema 0003'"
    blocks = re.findall(r"^( *)```sql\n(.*?)^\1```", section.group(1), re.M | re.S)
    assert len(blocks) == 1, f"expected one sql block, found {len(blocks)}"
    return textwrap.dedent(blocks[0][1])


def test_the_page_holds_one_transaction_for_version_3():
    sql = rollback_sql()
    assert sql == ("BEGIN;\n"
                   "DROP TABLE live_session;\n"
                   "DELETE FROM schema_migration WHERE version = 3;\n"
                   "COMMIT;\n")


def counts(db) -> dict[str, int]:
    return {table: query(db, f"SELECT COUNT(*) FROM {table}")[0][0] for table in TABLES if table != "live_session"}


def test_the_documented_rollback_removes_0003_and_keeps_every_other_row(db, pg_database):
    repo = AnalysisRepository(db)
    repo.create_schema()
    account_id = AccountRepository(db).create_account("analyst01", HASH, NOW)
    repo.add(RECORD)
    repo.save_note(RECORD.request_id, "Called back.", NOW, account_id)
    LiveSessionRepository(db).add(live_record(account_id))
    before = counts(db)
    assert before == {"analysis_record": 1, "account": 1, "analysis_note": 1, "session": 0, "sign_in_failure": 0}

    # As the page says: psql as postgres in the database, the block as written (its own BEGIN and COMMIT).
    with admin_connect(pg_database) as admin:
        admin.execute(rollback_sql())

    assert "live_session" not in tables(db)
    assert query(db, "SELECT version FROM schema_migration ORDER BY version") == [(1,), (2,)]
    assert counts(db) == before
    assert repo.get(RECORD.request_id) == RECORD

    repo.create_schema()  # the next L1 start applies 0003 again
    assert repo.schema_versions() == [1, 2, 3]
    assert query(db, "SELECT COUNT(*) FROM live_session") == [(0,)]  # the deleted records stay gone
