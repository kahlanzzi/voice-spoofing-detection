"""f5 layering and the state of the REAL committed evidence. No torch, no Drive, no data.

Without the v2 evidence (search, risk-v2, v2 Stage 11), F5 must be refused by expected_from_evidence;
that is checked on a fake repository under tmp_path, so the test runs whatever is committed. The F5
freeze (D66, Entry 249) pins the real values and the committed F5 files, as test_f4_evidence.py does
for F4. The append-only run registry may gain later records, but its frozen prefix must not change.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest

from src.bundle import f5

ROOT = Path(__file__).resolve().parents[2]


def _imports(path: Path, *, top_level_only: bool = False) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    nodes = tree.body if top_level_only else list(ast.walk(tree))
    names = [a.name for n in nodes if isinstance(n, ast.Import) for a in n.names]
    return names + [n.module or "" for n in nodes if isinstance(n, ast.ImportFrom)]


def test_f5_does_not_import_research_code():
    # Shared core (SDD Fig. 1): the API imports src.bundle, so no Evaluation or Tuning import anywhere.
    names = _imports(ROOT / "src" / "bundle" / "f5.py")
    assert [n for n in names if n.startswith(("src.evaluation", "src.tuning"))] == []
    assert "src.bundle.f4" in names  # the F4 helpers are reused, not copied


def test_f5_module_level_is_torch_free():
    # torch and the model loader are imported inside build/verify only.
    top = _imports(ROOT / "src" / "bundle" / "f5.py", top_level_only=True)
    assert [n for n in top if n.split(".")[0] in {"torch", "safetensors"} or n.startswith(
        ("src.models", "src.bundle.model_loader"))] == []


def test_registry_parser_agrees_with_run_registry_on_the_real_file():
    # f5 parses the registry without src.evaluation; on the real committed file it must give the
    # same records as the reviewed RunRegistry (the test may import it; f5 may not).
    from dataclasses import asdict

    from src.evaluation.run_registry import RunRegistry

    path = ROOT / f5.RUN_REGISTRY
    parsed = f5._registry_records(path.read_bytes())
    expected = [{**asdict(r), "model_set": list(r.model_set)} for r in RunRegistry(path).records()]
    assert parsed == expected and len(parsed) >= 2


def test_repository_without_the_v2_evidence_refuses_f5(tmp_path):
    # Always runs (D46 (2): no skip). expected_from_evidence reads the v2 search run report first, so a
    # fake repository holding nothing stands for one before the v2 evidence: F5 must be refused there.
    assert not (tmp_path / f5.SEARCH_REPORT).exists()
    with pytest.raises(ValueError, match="v2_search/run_report.json is missing"):
        f5.expected_from_evidence(tmp_path)


F5_DIR = ROOT / "docs" / "audit_evidence" / "v2_bundle"
F5_MANIFEST_SHA256 = "64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484"
F5_RECORD_SHA256 = "3828467b19057a9d207534157ea9802bd5f3b8ff0c85b84a0898a8b2aa47088f"


def test_expected_from_real_evidence():
    # D66: the values F5 was built and frozen with (f5_record.json, Entry 249).
    e = f5.expected_from_evidence(ROOT)
    assert e["architecture"] == "crnn"
    assert e["bundle_seed"] == 1
    assert e["checkpoint"] == {
        "sha256": "682c445a1d93e1c9933e91204e515e9b1be4fbdeabad6e1d95b2db5f55a075e2",
        "source": "runs/crnn_seed1/checkpoint",
        "version": "model-v2",
    }
    assert e["policy"]["sha256"] == "acd9ed07c870572586a594b059e9acd9d83e7059a446e6c44c43b7173a2cf908"
    assert e["policy"]["version"] == "risk-v2"
    assert e["profile"]["sha256"] == "7bd35bfdcb9270dd55ea9e73449c7bf6c6a359a80335b2551c0c89dde77c8630"
    assert e["profile"]["fingerprint"] == "5b4f5849a9bb63f9016dd79969ff5bfb9e37006acbff1e26bbfee4ee2bad68f2"
    assert e["profile"]["version"] == "preprocessing-v1"
    assert e["f2_ledger_sha256"] == "c9fc2e230c0883028459d0b2b8de4f6ee537676cd5a4e259e9d0f545c60943cc"
    assert e["protocol_version"] == "1.0"
    assert e["provenance"] == {
        "f2_manifest_sha256": "badfe948fb7b833357783dd18be00f6bb36253cf8699dc4c4beb4df2b07706f8",
        "selection_set_sha256": "7aaa69f916027f52bfa29a8cce935f48d3a9ac7d9481cf8a0fb04fdebfdc092e",
    }
    assert e["selection"]["winner"] == "crnn"
    assert e["stage11_v2"]["run_id"] == "2f296c2913e547238046ab3b46482c93"
    assert e["stage11_v2"]["model_set"] == ["crnn-v2-seed0", "crnn-v2-seed1", "crnn-v2-seed2"]
    assert all(c["ok"] for c in e["checks"]) and len(e["checks"]) >= 20


def test_committed_f5_files_match_the_freeze_and_the_evidence():
    # The two committed files are the build output byte for byte (D66), and the record's expected
    # values are still the ones the committed evidence gives at the F5 freeze.
    manifest_bytes = (F5_DIR / "bundle_manifest.json").read_bytes()
    record_bytes = (F5_DIR / "f5_record.json").read_bytes()
    assert hashlib.sha256(manifest_bytes).hexdigest() == F5_MANIFEST_SHA256
    assert hashlib.sha256(record_bytes).hexdigest() == F5_RECORD_SHA256
    assert b"\r" not in manifest_bytes and b"\r" not in record_bytes
    record = json.loads(record_bytes)
    assert record["manifest_sha256"] == F5_MANIFEST_SHA256
    assert record["bundle_version"] == f5.BUNDLE_VERSION == "bundle-v2"
    assert record["code_commit"] == "c022bc8377b429245226b179c0ec420184b71da8"
    assert record["created_at"] == "2026-12-01T17:46:39Z"
    assert len(record["checks"]) == 54 and all(c["ok"] for c in record["checks"])
    e = f5.expected_from_evidence(ROOT)
    for key in ("architecture", "bundle_seed", "f2_ledger_sha256", "protocol_version", "provenance",
                "selection", "stage11_v2"):
        assert record[key] == e[key], key
    registry_path = f5.RUN_REGISTRY
    assert record["evidence_sha256"].keys() == e["evidence_sha256"].keys()
    for path, digest in record["evidence_sha256"].items():
        if path != registry_path:
            assert digest == e["evidence_sha256"][path], path
    # F5 froze the registry after the completed v2 Stage 11 record. Later stages append
    # records, so hash the exact bytes through that completed line, including its newline.
    lines = (ROOT / registry_path).read_bytes().splitlines(keepends=True)
    frozen_run = record["stage11_v2"]["run_id"]
    completions = [i for i, line in enumerate(lines)
                   if (row := json.loads(line))["run_id"] == frozen_run
                   and row["status"] == "completed"]
    assert len(completions) == 1
    prefix = b"".join(lines[:completions[0] + 1])
    assert hashlib.sha256(prefix).hexdigest() == record["evidence_sha256"][registry_path]
    for name in ("checkpoint", "policy", "profile"):
        assert {k: record["components"][name][k] for k in e[name]} == e[name], name
