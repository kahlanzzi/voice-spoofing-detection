"""BundleAnalyzer.window_p (api/bundle_analyzer.py) for live windows (§4.9, D52 (5)), on the synthetic cnn and
crnn bundles of test_api_bundle_d63.py: one window's calibrated p or None, calibration exactly once per kept
window, decide() never called, the exact window length, the policy values in info(), and parity: every live
window's p equals the upload's windows[i]["p"] for the same samples, bit for bit, in process and once through
a spawned pool worker (run_window). Nothing here reads F4, F5 or a dataset."""
from __future__ import annotations

import asyncio
import functools

import numpy as np
import pytest
import soundfile as sf

from tests._torch import require_torch

torch = require_torch()

from api.bundle_analyzer import BundleAnalyzer  # noqa: E402
from api.live_protocol import WindowAssembler  # noqa: E402
from api.pool import AnalysisPool  # noqa: E402
from src.risk.calibration import PlattCalibration  # noqa: E402
from src.risk.policy import RiskPolicy  # noqa: E402
from tests.api.test_api_bundle_d63 import (analyzer, bundle, pin, posix_only, restore_torch_threads,  # noqa: E402,F401
                                           signal)

SEGMENTS = [("speech", 2), ("silence", 2), ("speech", 4), ("silence", 1), ("speech", 3), ("silence", 2),
            ("speech", 3.3)]  # 17.3 s: 8 complete windows, kept and dropped, and a 1.3 s tail


def int16_samples(segments, rate: int, seed: int = 0) -> np.ndarray:
    return np.round(signal(segments, rate, seed=seed) * 32767).astype(np.int16)


def upload_file(tmp_path, samples: np.ndarray, rate: int):
    """The same samples as a PCM_16 WAV, the way an upload reaches analyze()."""
    path = tmp_path / f"clip_{rate}.wav"
    sf.write(path, samples, rate, subtype="PCM_16")
    return path


def live_windows(samples: np.ndarray, rate: int, seed: int = 1):
    """The live windows of the same samples, fed in random whole-sample chunks (api/live_protocol.py)."""
    data = samples.astype("<i2").tobytes()
    assembler = WindowAssembler(rate, 600)
    sizes = np.random.default_rng(seed).integers(1, 20000, 10_000) * 2
    windows, at = [], 0
    for size in sizes:
        if at >= len(data):
            break
        windows += assembler.push(data[at:at + int(size)])
        at += int(size)
    return windows


def one_window(kind: str, rate: int = 16000) -> bytes:
    return int16_samples([(kind, 2)], rate).astype("<i2").tobytes()


def test_window_p_is_none_for_silence_and_a_probability_for_speech(analyzer):
    assert analyzer.window_p(one_window("silence"), 16000) is None
    p = analyzer.window_p(one_window("speech"), 16000)
    assert isinstance(p, float) and 0.0 <= p <= 1.0


@pytest.mark.parametrize("delta", [-1, 1])
def test_window_p_needs_exactly_one_window_of_samples(analyzer, delta):
    pcm = b"\x00\x00" * (32000 + delta)
    with pytest.raises(ValueError, match="32000 samples at 16000 Hz"):
        analyzer.window_p(pcm, 16000)


def test_window_p_calibrates_once_per_kept_window_and_never_decides(analyzer, monkeypatch):
    calls = []
    transform = PlattCalibration.transform

    def counting(self, scores):
        calls.append(len(np.atleast_1d(scores)))
        return transform(self, scores)

    def decide(self, scores):
        raise AssertionError("RiskPolicy.decide() called on the live path")

    monkeypatch.setattr(PlattCalibration, "transform", counting)
    monkeypatch.setattr(RiskPolicy, "decide", decide)
    analyzer.window_p(one_window("speech"), 16000)
    analyzer.window_p(one_window("silence"), 16000)
    assert calls == [1]


def test_info_carries_the_bundle_policy_values(analyzer):
    info, policy = analyzer.info(), analyzer._policy
    assert (info.threshold, info.half_width, info.target_deferral, info.n_spoof_fit, info.n_bonafide_fit) == (
        policy.threshold, policy.half_width, policy.target_deferral, policy.n_spoof_fit, policy.n_bonafide_fit)
    assert info.deferral_on_fit == policy.deferral_on_fit and info.mock is False


@pytest.mark.parametrize("rate", [16000, 44100, 48000])
def test_parity_live_window_p_equals_the_upload_window_p_bit_for_bit(analyzer, tmp_path, rate):
    samples = int16_samples(SEGMENTS, rate)
    outcome = analyzer.analyze(upload_file(tmp_path, samples, rate))
    windows = live_windows(samples, rate)
    assert [(w.index, w.start_s, w.end_s) for w in windows] == [
        (u["index"], u["start_s"], u["end_s"]) for u in outcome.windows]
    live_p = [analyzer.window_p(w.pcm, rate) for w in windows]
    assert [u["p"] for u in outcome.windows] == live_p  # ==, not approx; None where no_speech
    assert [p is None for p in live_p] == [u["label"] == "no_speech" for u in outcome.windows]
    assert any(p is None for p in live_p) and any(p is not None for p in live_p)


@posix_only
def test_parity_through_a_spawned_worker(bundle, pin, analyzer, tmp_path):
    rate = 16000
    samples = int16_samples(SEGMENTS, rate, seed=3)
    upload_p = [u["p"] for u in analyzer.analyze(upload_file(tmp_path, samples, rate)).windows]
    windows = live_windows(samples, rate, seed=4)

    async def main():
        factory = functools.partial(BundleAnalyzer, str(bundle), pin, max_duration_s=60)
        pool = AnalysisPool(factory, size=1, start_timeout_s=120)
        await pool.start()
        try:
            assert pool.info() == analyzer.info()
            scored = []
            for w in windows:
                async with pool.slot(wait_s=60) as job:
                    scored.append(await pool.run_window(job, w.pcm, rate, 60))
            return scored
        finally:
            await pool.close()

    assert asyncio.run(main()) == upload_p  # bit for bit across the pipe
