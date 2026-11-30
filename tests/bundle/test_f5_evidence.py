"""f5 layering and the state of the REAL committed evidence. No torch, no Drive, no data.

Without the v2 evidence (search, risk-v2, v2 Stage 11), F5 must be refused by expected_from_evidence;
that is checked on a fake repository under tmp_path, so the test runs whatever is committed. The freeze
PR adds a test pinning the real values (as test_f4_evidence.py does for F4).
"""
from __future__ import annotations

import ast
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
