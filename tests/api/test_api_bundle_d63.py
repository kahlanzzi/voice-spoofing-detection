"""D63 on the real analyzer (api/bundle_analyzer.py) with synthetic cnn and crnn bundles: windows, the D17 filter,
calibration exactly once per kept window, decide() never called, the unrounded mean, 0/1/2 kept windows, the
30-window start check, and the API end to end (201 with windows, 422 no_speech). Nothing here reads F4, F5 or a
dataset."""
from __future__ import annotations

import dataclasses
import functools
import io
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from tests._torch import require_torch

torch = require_torch()

from api.analyzer import NoSpeech  # noqa: E402
from api.bundle_analyzer import BundleAnalyzer  # noqa: E402
from api.main import create_app  # noqa: E402
from api.pool import NEEDS_SELECTOR_LOOP, PoolStartError  # noqa: E402
from src.preprocessing.windows import complete_windows  # noqa: E402
from src.risk.calibration import PlattCalibration  # noqa: E402
from src.risk.decisions import three_way_decisions  # noqa: E402
from src.risk.policy import RISK_LEVELS, RiskPolicy  # noqa: E402
from tests.api._bundle import build_synthetic_bundle, build_synthetic_v2_bundle  # noqa: E402
from tests.api.conftest import signed_in_client  # noqa: E402

posix_only = pytest.mark.skipif(sys.platform == "win32", reason=NEEDS_SELECTOR_LOOP)


@pytest.fixture(autouse=True)
def restore_torch_threads():
    before = torch.get_num_threads()
    yield
    torch.set_num_threads(before)


@pytest.fixture(scope="module", params=["cnn", "crnn"])
def bundle(request, tmp_path_factory) -> Path:
    """Every test below runs on a synthetic F4-layout (cnn) and F5-layout (crnn) bundle: one D63 path serves both."""
    folder = tmp_path_factory.mktemp(f"d63-{request.param}") / "made"
    if request.param == "cnn":
        return build_synthetic_bundle(folder)
    return build_synthetic_v2_bundle(folder, request.param)


@pytest.fixture(scope="module")
def pin(bundle) -> str:
    import hashlib
    return hashlib.sha256((bundle / "bundle_manifest.json").read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def analyzer(bundle, pin) -> BundleAnalyzer:
    return BundleAnalyzer(str(bundle), pin, max_duration_s=60)


def signal(segments, rate=16000, channels=1, seed=0) -> np.ndarray:
    """Concatenated ("speech" | "silence", seconds) parts: speech is loud noise (kept by D17), silence is zeros."""
    rng = np.random.default_rng(seed)
    parts = []
    for kind, seconds in segments:
        n = int(round(seconds * rate))
        shape = (n, channels) if channels > 1 else (n,)
        parts.append(rng.uniform(-0.3, 0.3, shape) if kind == "speech" else np.zeros(shape))
    return np.concatenate(parts).astype(np.float32)


def wav(tmp_path, segments, rate=16000, channels=1, name="clip.wav") -> Path:
    path = tmp_path / name
    sf.write(path, signal(segments, rate, channels), rate, subtype="FLOAT")
    return path


def by_hand(analyzer: BundleAnalyzer, path: Path):
    """The D63 outcome recomputed from logit() on each window: (kept p per window or None, mean)."""
    waveform, rate = sf.read(path, dtype="float32", always_2d=False)
    policy = analyzer._policy
    p = []
    for window in complete_windows(waveform, int(rate), analyzer._profile):
        prepared = analyzer._prepare(window.samples, int(rate))
        if prepared.speech_fraction >= 0.5:
            p.append(float(policy.calibration.transform([analyzer.logit(window.samples, int(rate))])[0]))
        else:
            p.append(None)
    kept = [v for v in p if v is not None]
    return p, float(np.mean(np.asarray(kept, dtype=np.float64), dtype=np.float64))


@pytest.mark.parametrize("rate, channels", [(16000, 1), (44100, 2)])
def test_windowed_outcome_equals_the_by_hand_recomputation(analyzer, tmp_path, rate, channels):
    path = wav(tmp_path, [("silence", 2), ("speech", 2), ("silence", 2), ("speech", 2), ("speech", 1.5)],
               rate, channels)
    outcome = analyzer.analyze(path)
    p, mean = by_hand(analyzer, path)
    assert [w["p"] is None for w in outcome.windows] == [True, False, True, False]  # 1.5 s tail dropped
    assert [w["p"] for w in outcome.windows] == p
    assert [(w["index"], w["start_s"], w["end_s"]) for w in outcome.windows] == [
        (0, 0.0, 2.0), (1, 2.0, 4.0), (2, 4.0, 6.0), (3, 6.0, 8.0)]
    policy = analyzer._policy
    labels = ["no_speech" if v is None else str(three_way_decisions([v], policy.threshold, policy.half_width)[0])
              for v in p]
    assert [w["label"] for w in outcome.windows] == labels
    assert outcome.spoof_probability == mean  # unrounded, bit for bit; dropped windows not in the mean
    (prediction,) = three_way_decisions([mean], policy.threshold, policy.half_width)
    assert (outcome.prediction, outcome.risk_level) == (prediction, RISK_LEVELS[str(prediction)])
    assert outcome.confidence == round(max(mean, 1 - mean), 2)
    assert (outcome.threshold, outcome.half_width, outcome.target_deferral, outcome.deferral_on_fit,
            outcome.n_spoof_fit, outcome.n_bonafide_fit) == (policy.threshold, policy.half_width,
                                                             policy.target_deferral, policy.deferral_on_fit,
                                                             policy.n_spoof_fit, policy.n_bonafide_fit)
    assert outcome.bundle_manifest_sha256 == analyzer._manifest_sha256


def test_calibration_once_per_kept_window_and_decide_never_called(analyzer, tmp_path, monkeypatch):
    path = wav(tmp_path, [("speech", 2), ("silence", 2), ("speech", 2), ("speech", 2)])
    calls = []
    transform = PlattCalibration.transform

    def counting(self, scores):
        calls.append(len(np.atleast_1d(scores)))
        return transform(self, scores)

    def decide(self, scores):
        raise AssertionError("RiskPolicy.decide() called on the windowed path")

    monkeypatch.setattr(PlattCalibration, "transform", counting)
    monkeypatch.setattr(RiskPolicy, "decide", decide)
    outcome = analyzer.analyze(path)
    assert calls == [3]  # one call, one value per kept window
    assert sum(w["p"] is not None for w in outcome.windows) == 3


@pytest.mark.parametrize("segments", [
    [("silence", 4)],
    [("speech", 1.9)],  # no complete window
    [("silence", 2), ("speech", 1.9)],  # the speech is in the dropped tail
], ids=["silence", "shorter-than-a-window", "speech-only-in-the-tail"])
def test_zero_kept_windows_raise_no_speech(analyzer, tmp_path, segments):
    with pytest.raises(NoSpeech):
        analyzer.analyze(wav(tmp_path, segments))


@pytest.mark.parametrize("segments, kept", [
    ([("speech", 2)], 1),
    ([("silence", 2), ("speech", 2), ("speech", 2)], 2),
], ids=["one", "two"])
def test_one_or_two_kept_windows_give_a_normal_result(analyzer, tmp_path, segments, kept):
    path = wav(tmp_path, segments)
    outcome = analyzer.analyze(path)
    p, mean = by_hand(analyzer, path)
    assert sum(v is not None for v in p) == kept
    assert outcome.spoof_probability == mean
    assert outcome.prediction in ("synthetic", "uncertain", "authentic")


def test_start_check_refuses_more_than_30_windows(bundle, pin):
    with pytest.raises(ValueError, match="D63 stores at most 30"):
        BundleAnalyzer(str(bundle), pin, max_duration_s=62)
    assert BundleAnalyzer(str(bundle), pin, max_duration_s=61)._profile.waveform["duration_seconds"] == 2.0


def test_max_duration_is_passed_from_the_config_to_the_analyzer(config, bundle, pin):
    from api.main import analyzer_factory_for

    factory = analyzer_factory_for(dataclasses.replace(config, analyzer="bundle", bundle_dir=str(bundle),
                                                       bundle_manifest_sha256=pin))
    assert factory.keywords == {"max_duration_s": config.max_duration_s}


@posix_only
def test_a_too_long_duration_refuses_to_start_the_pool(config, bundle, pin):
    factory = functools.partial(BundleAnalyzer, str(bundle), pin, max_duration_s=62)
    with pytest.raises(PoolStartError, match="D63 stores at most 30"):
        with signed_in_client(create_app(dataclasses.replace(config, analysis_worker_start_timeout_s=120),
                                         analyzer_factory=factory)):
            pass


@posix_only
def test_real_bundle_through_the_api(config, bundle, pin, tmp_path):
    config = dataclasses.replace(config, analysis_worker_start_timeout_s=120)
    factory = functools.partial(BundleAnalyzer, str(bundle), pin, max_duration_s=config.max_duration_s)
    speech = io.BytesIO()
    sf.write(speech, signal([("silence", 2), ("speech", 4), ("speech", 1)]), 16000, format="WAV", subtype="PCM_16")
    silence = io.BytesIO()
    sf.write(silence, signal([("silence", 5)]), 16000, format="WAV", subtype="PCM_16")
    with signed_in_client(create_app(config, analyzer_factory=factory)) as client:
        posted = client.post("/api/analyses", files={"file": ("call.wav", speech.getvalue(), "audio/wav")})
        assert posted.status_code == 201, posted.text
        rejected = client.post("/api/analyses", files={"file": ("quiet.wav", silence.getvalue(), "audio/wav")})
        detail = client.get(posted.headers["location"]).json()
        count = client.app.state.repository.count()
    body = posted.json()
    assert [w["label"] == "no_speech" for w in body["windows"]] == [True, False, False]
    kept = [w["p"] for w in body["windows"] if w["p"] is not None]
    assert body["spoof_probability"] == float(np.mean(np.asarray(kept, dtype=np.float64), dtype=np.float64))
    assert body["policy_provenance"]["bundle_manifest_sha256"] == pin
    assert detail["analysis"] == body
    assert rejected.status_code == 422 and rejected.json()["error"]["code"] == "no_speech"
    assert count == 1
