"""H9 uses only authenticated, paired stored scores from two completed runs."""
import json
import shutil

import numpy as np
import pytest

from src.evaluation.clip_scores import _sidecar_bytes, write_clip_scores
from src.evaluation.robustness import CONDITION_IDS, RobustnessError
from src.evaluation.run_registry import RunRegistry
from src.evaluation.stage14_v2_report import CONDITION, compare_h9
from src.preprocessing.validation import sha256_file


def _world(tmp_path):
    registry_path = tmp_path / "registry.jsonl"
    registry = RunRegistry(registry_path)
    roots = []
    for index, (model_id, role) in enumerate((
            ("cnn-v1-seed0", "cnn_bundle_seed"),
            ("crnn-v2-seed1", "v2_bundle_seed"))):
        root = tmp_path / f"run{index}"
        folder = root / "conditions" / CONDITION / "clip_scores"
        folder.mkdir(parents=True)
        run_id = registry.claim("for", "test", (model_id,), "a" * 40,
                                evaluation_purpose="stage14_robustness")
        registry.complete(run_id, results_ref=f"results/{index}.json")
        labels = ["REAL", "FAKE"] * 10
        scores = ([0.9, 0.1] if index == 0 else [0.1, 0.9]) * 10
        csv_path, sidecar_path = write_clip_scores(
            folder, evaluation_purpose="stage14_robustness", run_id=run_id,
            model_id=model_id, model_role=role, model_artifact_sha256="b" * 64,
            manifest_sha256="c" * 64,
            clip_id=[f"clip/{n:02}.wav" for n in range(20)], label=labels,
            group_id=[f"group-{n // 2}" for n in range(20)], raw_score=np.array(scores),
            p=np.array(scores), prediction=["authentic", "synthetic"] * 10)
        claim = root / "claim.json"
        claim.write_text("{}\n", encoding="utf-8")
        conditions = {condition: {} for condition in CONDITION_IDS}
        conditions[CONDITION] = {
            "csv_sha256": sha256_file(csv_path),
            "sidecar_sha256": sha256_file(sidecar_path), "n_rows": 20}
        report = {
            "schema_version": 1, "dataset": "for", "split": "test",
            "evaluation_purpose": "stage14_robustness", "run_id": run_id,
            "code_commit": "a" * 40, "model_id": model_id, "model_role": role,
            "model_kind": "cnn_bundle" if index == 0 else "v2_bundle",
            "model_artifact_sha256": "b" * 64,
            "claim_sha256": sha256_file(claim), "conditions": conditions}
        (root / "run_report.json").write_text(json.dumps(report), encoding="utf-8")
        roots.append(root)
    evidence = tmp_path / "v1-evidence.json"
    shutil.copy2(roots[0] / "run_report.json", evidence)
    return registry_path, roots[0], evidence, roots[1]


def test_h9_paired_gain_is_supported_without_audio(tmp_path):
    registry, v1, evidence, v2 = _world(tmp_path)
    result = compare_h9(registry_path=registry, v1_root=v1,
                        v1_evidence_report=evidence, v2_root=v2)
    assert result["h9_supported"] is True
    assert result["paired_eer_gain_v1_minus_v2"]["estimate"] == pytest.approx(1.0)
    assert result["paired_eer_gain_v1_minus_v2"]["n_resamples"] == 2000


def test_h9_rejects_a_changed_score(tmp_path):
    registry, v1, evidence, v2 = _world(tmp_path)
    score = next((v2 / "conditions" / CONDITION / "clip_scores").glob("*.csv"))
    score.write_bytes(score.read_bytes() + b"changed\n")
    with pytest.raises(RobustnessError, match="score hash differs"):
        compare_h9(registry_path=registry, v1_root=v1,
                   v1_evidence_report=evidence, v2_root=v2)


def test_h9_requires_the_v2_completed_registry_record(tmp_path):
    registry, v1, evidence, v2 = _world(tmp_path)
    lines = registry.read_bytes().splitlines(keepends=True)
    registry.write_bytes(b"".join(lines[:-1]))  # the v2 started record remains
    with pytest.raises(RobustnessError, match="no matching completed registry claim"):
        compare_h9(registry_path=registry, v1_root=v1,
                   v1_evidence_report=evidence, v2_root=v2)


def test_h9_rejects_different_group_pairing(tmp_path):
    registry, v1, evidence, v2 = _world(tmp_path)
    sidecar = next((v2 / "conditions" / CONDITION / "clip_scores").glob("*.json"))
    csv_path = sidecar.with_suffix(".csv")
    old = csv_path.read_text(encoding="utf-8")
    csv_path.write_text(old.replace("group-0", "other-0"), encoding="utf-8", newline="\n")
    meta = json.loads(sidecar.read_text(encoding="utf-8"))
    meta["csv_sha256"] = sha256_file(csv_path)
    sidecar.write_bytes(_sidecar_bytes(meta))
    report_path = v2 / "run_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["conditions"][CONDITION]["csv_sha256"] = sha256_file(csv_path)
    report["conditions"][CONDITION]["sidecar_sha256"] = sha256_file(sidecar)
    report_path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(RobustnessError, match="identical test clip IDs"):
        compare_h9(registry_path=registry, v1_root=v1,
                   v1_evidence_report=evidence, v2_root=v2)
