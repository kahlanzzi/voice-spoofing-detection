"""tools/loadtest/host.py with docker and psql replaced by fakes: parsing, ID checks, the purge confirmation."""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pytest

from tools.loadtest import host

RID = ["req_" + c * 32 for c in "0a"]


def test_host_script_uses_the_standard_library_only():
    """It runs in the host's WSL Ubuntu, where numpy or httpx may be missing."""
    tree = ast.parse(Path(host.__file__).read_text(encoding="utf-8"))
    names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert names - {"__future__"} <= set(sys.stdlib_module_names)


def test_parse_start_seconds():
    log = "\n".join([
        "2026-12-07T09:00:00.000000000Z INFO:     Shutting down",
        "2026-12-07T09:00:01.250000000Z INFO:     Started server process [1]",
        "2026-12-07T09:00:01.500000000Z INFO:     Waiting for application startup.",
        "2026-12-07T09:00:06.660000000Z INFO:     Application startup complete.",
    ])
    assert host.parse_start_seconds(log) == pytest.approx(5.16)
    assert host.parse_start_seconds("2026-12-07T09:00:01Z INFO: Waiting for application startup.") is None


def test_containers_by_compose_label(monkeypatch):
    monkeypatch.setattr(host, "docker", lambda *a, **k: "abc123 api\ndef456 web\n0aa db\n")
    assert host.containers("vsd") == {"api": "abc123", "web": "def456", "db": "0aa"}
    monkeypatch.setattr(host, "docker", lambda *a, **k: "def456 web\n")
    with pytest.raises(SystemExit):
        host.containers("vsd")


def _client_file(tmp_path, records):
    path = tmp_path / "x_U1.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in [{"type": "header"}, *records]) + "\n")
    return path


def test_request_ids_only_201_from_the_api(tmp_path):
    path = _client_file(tmp_path, [
        {"type": "request", "status": 201, "source": "api", "request_id": RID[0]},
        {"type": "request", "status": 201, "source": "api", "request_id": RID[0]},
        {"type": "request", "status": 503, "source": "api", "request_id": RID[1]},
        {"type": "request", "status": 503, "source": "nginx", "request_id": None},
    ])
    assert host.request_ids([path]) == [RID[0]]


def test_request_ids_refuse_anything_else_before_sql(tmp_path):
    path = _client_file(tmp_path, [{"type": "request", "status": 201, "source": "api",
                                    "request_id": "req_x'); DELETE FROM account; --"}])
    with pytest.raises(SystemExit, match="malformed"):
        host.request_ids([path])


@pytest.fixture
def fake_db(monkeypatch):
    calls = []

    def psql(db, sql):
        calls.append(sql)
        if sql.startswith("SELECT request_id"):
            return f"{RID[0]}|812\n"
        if sql.startswith("WITH d AS"):
            return "1\n"
        return "0\n"
    monkeypatch.setattr(host, "containers", lambda project: {"api": "a", "db": "d"})
    monkeypatch.setattr(host, "psql", psql)
    return calls


def _purge(tmp_path, monkeypatch, answer):
    monkeypatch.setattr("builtins.input", lambda prompt: answer)
    path = _client_file(tmp_path, [{"type": "request", "status": 201, "source": "api", "request_id": RID[0]}])
    return host.main(["export-purge", "--out", str(tmp_path / "host"), str(path)])


def test_purge_deletes_only_after_the_exact_confirmation(tmp_path, monkeypatch, fake_db):
    assert _purge(tmp_path, monkeypatch, "yes") == 1
    assert not any(sql.startswith("WITH d AS") for sql in fake_db)
    assert _purge(tmp_path, monkeypatch, "DELETE 1") == 0
    delete = [sql for sql in fake_db if sql.startswith("WITH d AS")]
    assert delete == [f"WITH d AS (DELETE FROM analysis_record WHERE request_id IN ('{RID[0]}') RETURNING 1) "
                      "SELECT count(*) FROM d"]
    [export] = sorted((tmp_path / "host").glob("*_host_processing_ms.jsonl"))[-1:]
    rows = [json.loads(line) for line in export.read_text().splitlines()]
    assert {"type": "processing_ms", "request_id": RID[0], "processing_ms": 812} in rows


def test_parser_knows_every_command():
    parser = host.build_parser()
    for argv in (["config", "--host-label", "h", "--out", "c.json"], ["sample", "--out", "o", "--tmpfs"],
                 ["u5", "--out", "o"], ["u7", "--out", "o"], ["export-purge", "--out", "o", "f.jsonl"]):
        assert parser.parse_args(argv).command == argv[0]
