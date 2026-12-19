"""D76 preparation checks use invented metadata and arrays only."""
from datetime import datetime, timezone
import json
import hashlib
import sys
from types import SimpleNamespace

import numpy as np
import pytest

from tools import cpu_pilot as pilot


def metadata(per_group=1):
    rows, sources = [], {}
    for split in ("development", "heldout"):
        for label in (0, 1):
            for i in range(per_group):
                key = f"{split}-{label}" + (f"-{i}" if per_group != 1 else "")
                rows.append(dict(id=key, path=key+".wav", sha256=hashlib.sha256(key.encode()).hexdigest(),
                                 split=split, label=label, speaker=key, source=key, voice=key,
                                 generator=key, corpus="invented-test-corpus", license="test-only",
                                 rights_url="https://example.invalid/rights", provenance_key=key))
                sources[key] = dict(status="eligible", corpus="invented-test-corpus", speaker=key,
                                    speaker_separation_evidence="unit-test fixture",
                                    source_separation_evidence="unit-test fixture", rights_evidence="unit-test fixture")
    data = dict(schema=1, protocol_commit=pilot.PROTOCOL, clips=rows)
    proof = dict(reviewed_manifest_sha256="a"*64, reviewer="malakbensalemm",
                 review_url="https://example.invalid/test-fixture", sources=sources)
    return data, proof


def test_metadata_validation_does_not_open_audio():
    data, proof = metadata()
    pilot.validate_manifest(data, proof, "a"*64, per_group=1)


@pytest.mark.parametrize("corpus", ["ASVspoof 5", "CD-ADD", "CVoiceFake", "CFAD", "LibriSpeech",
                                  "AMI", "MINDS14", "FoR-2sec", "Common Voice", "MLS", "VoxPopuli"])
def test_excluded_corpora_are_refused(corpus):
    data, proof = metadata()
    data["clips"][0]["corpus"] = corpus
    with pytest.raises(ValueError, match="excluded"):
        pilot.validate_manifest(data, proof, "a"*64, per_group=1)


@pytest.mark.parametrize("kind", ["speaker", "source", "voice", "generator"])
def test_no_cross_split_group_reuse(kind):
    data, proof = metadata()
    if kind == "generator":
        data["clips"][3][kind] = data["clips"][1][kind]
    else:
        data["clips"][2][kind] = data["clips"][0][kind]
        if kind == "speaker":
            proof["sources"]["heldout-0"]["speaker"] = data["clips"][0][kind]
    with pytest.raises(ValueError, match="overlap"):
        pilot.validate_manifest(data, proof, "a"*64, per_group=1)


@pytest.mark.parametrize("change", ["duplicate_id", "duplicate_hash", "rights", "unverified", "missing_class", "stale"])
def test_incomplete_or_ambiguous_manifest_is_refused(change):
    data, proof = metadata()
    if change == "duplicate_id":
        data["clips"][1]["id"] = data["clips"][0]["id"]
    elif change == "duplicate_hash":
        data["clips"][1]["sha256"] = data["clips"][0]["sha256"]
    elif change == "rights":
        proof["sources"]["development-0"]["rights_evidence"] = ""
    elif change == "unverified":
        proof["sources"]["development-0"]["status"] = "unknown"
    elif change == "missing_class":
        data["clips"].pop()
    else:
        proof["reviewed_manifest_sha256"] = "b"*64
    with pytest.raises(ValueError):
        pilot.validate_manifest(data, proof, "a"*64, per_group=1)


@pytest.mark.parametrize("path", ["../elsewhere.wav", "C:/elsewhere.wav", "nested/../../x.wav", "dir\\x.wav"])
def test_manifest_paths_stay_in_audio_root(path):
    data, proof = metadata()
    data["clips"][0]["path"] = path
    with pytest.raises(ValueError, match="relative"):
        pilot.validate_manifest(data, proof, "a"*64, per_group=1)


def test_cutoffs_do_not_gain_recall_by_more_false_alarms_or_deferral():
    labels = [0, 0, 1, 1]
    f5 = [0.1, 0.2, 0.15, 0.9]
    candidate = [0.1, 0.3, 0.7, 0.95]
    policy = pilot.fit_cutoffs(labels, candidate, f5, 0.4, 0.6)
    assert policy["development"]["false_alarm"] == 0
    assert policy["development"]["deferred"] == 0
    assert policy["development"]["detected"] == 2
    assert policy["development"]["missed"] == 0


def test_cutoff_fit_is_deterministic_with_ties():
    inputs = ([0, 0, 1, 1], [0.1, 0.5, 0.5, 0.9], [0.1, 0.1, 0.9, 0.9], 0.4, 0.6)
    first = pilot.fit_cutoffs(*inputs)
    assert first == pilot.fit_cutoffs(*inputs)
    assert first["development"]["false_alarm"] == 0
    assert first["development"]["deferred"] == 0


def test_no_speech_is_counted_separately_as_deferred():
    result = pilot.counts([0, 1], [None, 0.9], 0.2, 0.8)
    assert result["matrix"] == [[0, 0, 0, 1], [0, 1, 0, 0]]
    assert result["deferred"] == 1


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -0.1, 1.1])
def test_invalid_candidate_scores_are_refused(value):
    with pytest.raises(ValueError):
        pilot.fit_cutoffs([0, 1], [0.1, value], [0.1, 0.9], 0.3, 0.7)


def test_softmax_positive_class_is_fake_and_handles_large_logits():
    assert pilot.fake_score(np.array([[1001, 1000]])) == pytest.approx(0.7310585786)
    with pytest.raises(ValueError):
        pilot.fake_score(np.array([float("nan"), 1]))
    with pytest.raises(ValueError):
        pilot.fake_score(np.zeros((3,)))


def test_normalization_preserves_shape_and_uses_published_epsilon():
    x = np.arange(32000, dtype=np.float32)/32000
    result = pilot.candidate_window(x)
    expected = ((x-x.mean())/np.sqrt(x.var()+1e-7))[None, :]
    np.testing.assert_allclose(result, expected, atol=1e-6)
    assert result.shape == (1, 32000) and result.dtype == np.float32
    assert np.isfinite(pilot.candidate_window(np.zeros(32000))).all()
    with pytest.raises(ValueError):
        pilot.candidate_window(np.zeros(31999))


def test_deadline_stops_at_exact_cutoff():
    pilot.before_deadline(datetime(2026, 12, 21, 10, 59, 59, tzinfo=timezone.utc))
    with pytest.raises(ValueError, match="not completed"):
        pilot.before_deadline(pilot.DEADLINE)


def test_receipts_cannot_be_overwritten(tmp_path):
    p = tmp_path/"receipt.json"
    pilot.save_new(p, {"phase": "development"})
    with pytest.raises(FileExistsError):
        pilot.save_new(p, {"phase": "heldout"})
    assert json.loads(p.read_text()) == {"phase": "development"}


def test_heldout_requires_policy_before_models_or_audio(tmp_path, monkeypatch):
    # Bypass only metadata validation, so this tests ordering at the scoring boundary.
    data, proof = metadata()
    manifest, provenance, plan = [tmp_path/name for name in ("manifest.json", "provenance.json", "plan.json")]
    pilot.save_new(manifest, data)
    pilot.save_new(provenance, proof)
    pilot.save_new(plan, dict(candidate_revision=pilot.MODEL_REVISION, candidate_sha256=pilot.MODEL_HASH,
                              f5_manifest_sha256=pilot.F5_HASH, protocol_commit=pilot.PROTOCOL,
                              manifest_sha256=pilot.digest(manifest), provenance_sha256=pilot.digest(provenance)))
    monkeypatch.setattr(pilot, "validate_manifest", lambda *a, **kw: None)
    monkeypatch.setattr(pilot, "before_deadline", lambda: None)
    args = SimpleNamespace(plan=plan, manifest=manifest, provenance=provenance,
                           phase="heldout", policy=None, output=tmp_path/"should-not-exist")
    with pytest.raises(ValueError, match="frozen development"):
        pilot.score_phase(args)
    assert not args.output.exists()


def test_fit_requires_development_run(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, "before_deadline", lambda: None)
    pilot.save_new(tmp_path/"plan.json", {})
    pilot.save_new(tmp_path/"started.json", {"phase": "heldout", "plan_sha256": pilot.digest(tmp_path/"plan.json")})
    pilot.save_new(tmp_path/"finished.json", {})
    args = SimpleNamespace(plan=tmp_path/"plan.json", development=tmp_path, output=tmp_path/"policy.json")
    with pytest.raises(ValueError, match="development"):
        pilot.fit_phase(args)
    assert not args.output.exists()


def result_rows():
    return [
        dict(id=str(i), label=y, f5=f, candidate=c, f5_lower=0.3, f5_upper=0.7,
             speaker=str(i), source=str(i), f5_window_s=[0.1], candidate_window_s=[0.2])
        for i, (y, f, c) in enumerate([(0, .1, .1), (0, .1, .1), (1, .1, .9), (1, .9, .9)])
    ]


def test_report_uses_all_fake_clips_and_counts_no_speech():
    rows = result_rows()
    rows[0]["f5"] = rows[0]["candidate"] = None
    m = pilot.describe_results(rows, {"lower": .3, "upper": .7})
    assert m["f5"]["synthetic_recall_all_fake"] == .5
    assert m["candidate"]["synthetic_recall_all_fake"] == 1
    assert m["candidate"]["deferral"] == .25
    assert m["candidate"]["common_scored_clips"] == 3
    assert m["candidate"]["roc_auc_common_scored"] == 1
    assert m["candidate"]["latency_window_s_p95"] == pytest.approx(.2)


def test_report_refuses_duplicates_and_mixed_policies():
    rows = result_rows()
    rows[1]["id"] = rows[0]["id"]
    with pytest.raises(ValueError, match="duplicate"):
        pilot.describe_results(rows, {"lower": .3, "upper": .7})
    rows = result_rows()
    rows[0]["f5_lower"] = .2
    with pytest.raises(ValueError, match="mixed"):
        pilot.describe_results(rows, {"lower": .3, "upper": .7})


def test_source_cluster_bootstrap_merges_shared_sources_and_is_reproducible():
    rows = result_rows()
    rows[1]["source"] = rows[0]["source"]
    p = {"lower": .3, "upper": .7}
    result = pilot.paired_source_intervals(rows, p, resamples=100)
    assert result["components"] == 3
    assert result == pilot.paired_source_intervals(rows, p, resamples=100)
    assert result["candidate_minus_f5_95pct"]["real_false_alarm_delta"] == [0, 0]


def test_report_refuses_changed_score_bytes(tmp_path):
    policy = {"plan_sha256": "a"*64, "lower": .3, "upper": .7}
    pilot.save_new(tmp_path/"policy.json", policy)
    pilot.save_new(tmp_path/"started.json", {"phase": "heldout", "plan_sha256": "a"*64,
                                            "policy_sha256": pilot.digest(tmp_path/"policy.json")})
    pilot.save_new(tmp_path/"finished.json", {"scores_sha256": "b"*64})
    (tmp_path/"scores.jsonl").write_text("{}\n")
    args = SimpleNamespace(policy=tmp_path/"policy.json", heldout=tmp_path, output=tmp_path/"report.json")
    with pytest.raises(ValueError, match="changed"):
        pilot.report_phase(args)


def test_freeze_requires_actual_approval_states(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, "before_deadline", lambda: None)
    approvals = {
        "protocol_commit": pilot.PROTOCOL,
        "approvals": [dict(login=n, url="https://github.com/kahlanzzi/voice-spoofing-detection/pull/308#test")
                      for n in ("Doniaa00", "malakbensalemm", "kahlanzzi", "dridi-khalil")],
    }
    pilot.save_new(tmp_path/"approvals.json", approvals)
    with pytest.raises(ValueError, match="approvals"):
        pilot.make_plan(tmp_path/"not-opened.json", tmp_path/"not-opened-again.json",
                        tmp_path/"plan.json", tmp_path/"approvals.json")
    assert not (tmp_path/"plan.json").exists()


@pytest.mark.parametrize("condition", pilot.CONDITIONS)
def test_scoring_receipt_precedes_models_and_scores_same_retained_windows(tmp_path, monkeypatch, condition):
    import soundfile as sf
    import api.bundle_analyzer

    monkeypatch.setattr(pilot, "before_deadline", lambda: None)
    monkeypatch.setattr(pilot, "validate_manifest", lambda *a, **kw: None)
    monkeypatch.setattr(pilot, "code_identity", lambda: {"commit": "synthetic-unit-test"})
    model = tmp_path/"test-model-placeholder"
    model.write_bytes(b"synthetic unit-test placeholder; never a model")
    monkeypatch.setattr(pilot, "MODEL_HASH", pilot.digest(model))
    audio = tmp_path/"synthetic.wav"
    sf.write(audio, np.r_[np.zeros(32000), .5*np.ones(32000)], 16000, subtype="FLOAT")
    audio2 = tmp_path/"synthetic2.wav"
    sf.write(audio2, np.r_[np.zeros(32000), .25*np.ones(32000)], 16000, subtype="FLOAT")
    manifest = {"clips": [dict(id="test", label=1, speaker="unit-speaker", source="unit-source",
                               path=audio.name, sha256=pilot.digest(audio), split="development"),
                          dict(id="test2", label=0, speaker="unit-speaker2", source="unit-source2",
                               path=audio2.name, sha256=pilot.digest(audio2), split="development")]}
    if condition != "direct":
        for row in manifest["clips"]:
            row["variants"] = {condition: {"path": row["path"], "sha256": row["sha256"]}}
    pilot.save_new(tmp_path/"manifest.json", manifest)
    pilot.save_new(tmp_path/"provenance.json", {})
    plan = dict(candidate_revision=pilot.MODEL_REVISION, candidate_sha256=pilot.MODEL_HASH,
                f5_manifest_sha256=pilot.F5_HASH, protocol_commit=pilot.PROTOCOL,
                runner_commit="synthetic-unit-test",
                manifest_sha256=pilot.digest(tmp_path/"manifest.json"),
                provenance_sha256=pilot.digest(tmp_path/"provenance.json"))
    pilot.save_new(tmp_path/"plan.json", plan)
    output = tmp_path/"run"
    observed = []

    def session(*a, **kw):
        assert (output/"started.json").is_file()
        assert kw["providers"] == ["CPUExecutionProvider"]

        def run(_, values):
            observed.append(values["input_values"].shape)
            return [np.array([[2.0, 0.0]])]

        return SimpleNamespace(run=run)

    monkeypatch.setitem(sys.modules, "onnxruntime",
                        SimpleNamespace(SessionOptions=SimpleNamespace, InferenceSession=session, __version__="unit-test"))
    monkeypatch.setitem(sys.modules, "psutil",
                        SimpleNamespace(Process=lambda: SimpleNamespace(memory_info=lambda: SimpleNamespace(rss=123))))
    monkeypatch.setitem(sys.modules, "librosa", SimpleNamespace())

    class FakeF5:
        def __init__(self, bundle, expected, max_duration_s):
            assert (output/"started.json").is_file()
            assert expected == pilot.F5_HASH
            self._policy = SimpleNamespace(threshold=.5, half_width=.1,
                                           calibration=SimpleNamespace(transform=lambda x: np.array([.6])))
            self._profile = SimpleNamespace(silence={"external_min_speech_fraction": .5})

        def _prepare(self, samples, rate):
            return SimpleNamespace(waveform=samples, speech_fraction=1.0 if np.any(samples) else 0.0)

        def _score_prepared(self, samples):
            return .2

    monkeypatch.setattr(api.bundle_analyzer, "BundleAnalyzer", FakeF5)
    args = SimpleNamespace(plan=tmp_path/"plan.json", manifest=tmp_path/"manifest.json",
                           provenance=tmp_path/"provenance.json", phase="development",
                           policy=None, output=output, model=model, bundle=tmp_path/"unused",
                           audio_root=tmp_path, condition=condition)
    pilot.score_phase(args)
    rows = [json.loads(line) for line in (output/"scores.jsonl").read_text().splitlines()]
    assert observed == [(1, 32000), (1, 32000)]
    assert rows[0]["kept_windows"] == 1
    assert rows[0]["f5"] == pytest.approx(.6)
    assert rows[0]["candidate"] == pytest.approx(.8807970779)
    summary = pilot.read_json(output/"finished.json")
    assert summary["required_conditions_missing"] == [c for c in pilot.CONDITIONS if c != condition]
    assert summary["overall_pilot_status"] == "condition scored; full pilot not completed"
    assert summary["scores_sha256"] == pilot.digest(output/"scores.jsonl")
    assert summary["windows_sha256"] == pilot.digest(output/"windows.jsonl")
    windows = [json.loads(line) for line in (output/"windows.jsonl").read_text().splitlines()]
    assert [w["kept"] for w in windows] == [False, True, False, True]
    assert windows[1]["candidate_logits"] == [[2.0, 0.0]]
    receipt = pilot.read_json(output/"started.json")
    assert receipt["original_process_argv"] == sys.orig_argv
    assert receipt["executable"] == sys.executable


def test_scoring_asset_error_leaves_failed_receipt(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, "before_deadline", lambda: None)
    monkeypatch.setattr(pilot, "validate_manifest", lambda *a, **kw: None)
    monkeypatch.setattr(pilot, "code_identity", lambda: {"commit": "synthetic-unit-test"})
    for name in ("manifest", "provenance"):
        pilot.save_new(tmp_path/(name+".json"), {})
    plan = dict(candidate_revision=pilot.MODEL_REVISION, candidate_sha256=pilot.MODEL_HASH,
                f5_manifest_sha256=pilot.F5_HASH, protocol_commit=pilot.PROTOCOL,
                runner_commit="synthetic-unit-test",
                manifest_sha256=pilot.digest(tmp_path/"manifest.json"),
                provenance_sha256=pilot.digest(tmp_path/"provenance.json"))
    pilot.save_new(tmp_path/"plan.json", plan)
    args = SimpleNamespace(plan=tmp_path/"plan.json", manifest=tmp_path/"manifest.json",
                           provenance=tmp_path/"provenance.json", phase="development",
                           policy=None, output=tmp_path/"run", model=tmp_path/"absent")
    with pytest.raises(FileNotFoundError):
        pilot.score_phase(args)
    assert (args.output/"started.json").is_file()
    assert pilot.read_json(args.output/"failed.json")["error"] == "FileNotFoundError"


def test_variants_require_recorded_source_and_acquisition_evidence():
    data, proof = metadata()
    row = data["clips"][0]
    row["variants"] = {"matched_codec": {"path": "encoded/test.wav", "sha256": "a"*64}}
    with pytest.raises(ValueError, match="original source"):
        pilot.validate_manifest(data, proof, "a"*64, per_group=1)
    row["variants"]["matched_codec"].update(source_sha256=row["sha256"], acquisition_evidence="unit-test fixture")
    with pytest.raises(ValueError, match="codec command"):
        pilot.validate_manifest(data, proof, "a"*64, per_group=1)
    row["variants"]["matched_codec"]["transformation_command"] = ["unit-test fixture, never executed"]
    pilot.validate_manifest(data, proof, "a"*64, per_group=1)


def test_experiment_artifacts_cannot_be_written_inside_repository():
    with pytest.raises(ValueError, match="outside"):
        pilot.external_output(pilot.Path(pilot.__file__).resolve().parents[1]/"plan.json")


def test_freeze_pins_reviewed_manifest_and_clean_code_without_opening_audio(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, "before_deadline", lambda: None)
    monkeypatch.setattr(pilot, "code_identity", lambda: {"commit": "unit-test"})
    data, proof = metadata(per_group=100)
    pilot.save_new(tmp_path/"manifest.json", data)
    proof["reviewed_manifest_sha256"] = pilot.digest(tmp_path/"manifest.json")
    pilot.save_new(tmp_path/"review.json", proof)
    approvals = {
        "protocol_commit": pilot.PROTOCOL, "qualification": "synthetic test fixture",
        "approvals": [dict(login=n, state="COMMENTED" if n == "dridi-khalil" else "APPROVED",
                           url="https://github.com/kahlanzzi/voice-spoofing-detection/pull/308#synthetic-test-fixture")
                      for n in ("Doniaa00", "malakbensalemm", "kahlanzzi", "dridi-khalil")],
    }
    pilot.save_new(tmp_path/"approvals.json", approvals)
    pilot.make_plan(tmp_path/"manifest.json", tmp_path/"review.json", tmp_path/"plan.json", tmp_path/"approvals.json")
    plan = pilot.read_json(tmp_path/"plan.json")
    assert plan["manifest_sha256"] == pilot.digest(tmp_path/"manifest.json")
    assert plan["runner_commit"] == "unit-test"
    assert plan["conditions_required"] == list(pilot.CONDITIONS)
    with pytest.raises(FileExistsError):
        pilot.make_plan(tmp_path/"manifest.json", tmp_path/"review.json", tmp_path/"plan.json", tmp_path/"approvals.json")


def test_fit_saves_development_only_policy_and_hashes(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, "before_deadline", lambda: None)
    monkeypatch.setattr(pilot, "code_identity", lambda: {"commit": "unit-test"})
    pilot.save_new(tmp_path/"plan.json", {"runner_commit": "unit-test"})
    rows = [dict(result_rows()[i % 4], id=str(i)) for i in range(200)]
    (tmp_path/"scores.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
    pilot.save_new(tmp_path/"started.json", {"phase": "development", "condition": "direct",
                                            "plan_sha256": pilot.digest(tmp_path/"plan.json"),
                                            "commit": "unit-test"})
    pilot.save_new(tmp_path/"finished.json", {"scores_sha256": pilot.digest(tmp_path/"scores.jsonl")})
    args = SimpleNamespace(plan=tmp_path/"plan.json", development=tmp_path, output=tmp_path/"policy.json")
    pilot.fit_phase(args)
    p = pilot.read_json(args.output)
    assert p["development"]["detected"] == 100
    assert p["development_sha256"] == pilot.digest(tmp_path/"scores.jsonl")
    assert p["runner_commit"] == "unit-test"


def test_full_report_requires_every_condition_under_same_policy(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, "paired_source_intervals", lambda *a, **kw: {"synthetic_unit_test": True})
    policy = {"lower": .3, "upper": .7, "plan_sha256": "a"*64, "runner_commit": "unit-test"}
    pilot.save_new(tmp_path/"policy.json", policy)
    folders = []
    for condition in pilot.CONDITIONS:
        folder = tmp_path/condition
        folder.mkdir()
        folders.append(folder)
        rows = [dict(result_rows()[i % 4], id=str(i), condition=condition) for i in range(200)]
        (folder/"scores.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
        pilot.save_new(folder/"started.json", {
            "phase": "heldout", "condition": condition, "plan_sha256": "a"*64, "commit": "unit-test",
            "policy_sha256": pilot.digest(tmp_path/"policy.json")})
        pilot.save_new(folder/"finished.json", {
            "scores_sha256": pilot.digest(folder/"scores.jsonl"),
            "finished_at_utc": "2026-12-20T00:00:00+00:00", "peak_sampled_combined_rss_bytes": 123})
    pilot.report_phase(SimpleNamespace(heldout=folders[:1], policy=tmp_path/"policy.json", output=tmp_path/"partial.json"))
    assert pilot.read_json(tmp_path/"partial.json")["overall_pilot_status"] == "not completed"
    pilot.report_phase(SimpleNamespace(heldout=folders, policy=tmp_path/"policy.json", output=tmp_path/"full.json"))
    assert pilot.read_json(tmp_path/"full.json")["overall_pilot_status"] == "results ready for review"
