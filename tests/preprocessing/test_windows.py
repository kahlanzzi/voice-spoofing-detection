"""Tests for src/preprocessing/windows.py: complete 2 s windows and the D17 keep rule (D63, ADR 0016 l.53-62)."""
from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pytest

from src.preprocessing import load_profile
from src.preprocessing.windows import complete_windows, is_kept, min_speech_fraction, window_samples

PROFILE_PATH = Path(__file__).resolve().parents[2] / "configs" / "preprocessing.yaml"


@pytest.fixture(scope="module")
def profile():
    return load_profile(PROFILE_PATH)


def _ramp(seconds: float, rate: int) -> np.ndarray:
    return np.arange(round(seconds * rate), dtype=np.float32)


# Hand-computed from ADR 0016 l.53-62 with 2 s windows (D5): floor(duration / 2) windows, tail dropped.
@pytest.mark.parametrize("seconds, rate, expected", [
    (1.9, 16000, 0),
    (2.0, 16000, 1),
    (5.3, 16000, 2),   # 1.3 s tail dropped
    (60.0, 16000, 30),
    (4.0, 44100, 2),
])
def test_window_count_by_hand(profile, seconds, rate, expected):
    assert len(complete_windows(_ramp(seconds, rate), rate, profile)) == expected


def test_index_start_end_are_exact_and_in_order(profile):
    windows = complete_windows(_ramp(5.3, 16000), 16000, profile)
    assert [(w.index, w.start_s, w.end_s) for w in windows] == [(0, 0.0, 2.0), (1, 2.0, 4.0)]
    sixty = complete_windows(_ramp(60.0, 16000), 16000, profile)
    assert [w.index for w in sixty] == list(range(30))
    assert [(w.start_s, w.end_s) for w in sixty] == [(2.0 * i, 2.0 * (i + 1)) for i in range(30)]


def test_window_samples_are_the_input_samples(profile):
    rate = 16000
    waveform = _ramp(5.3, rate)
    windows = complete_windows(waveform, rate, profile)
    assert all(w.samples.shape == (32000,) for w in windows)
    np.testing.assert_array_equal(windows[0].samples, waveform[:32000])
    np.testing.assert_array_equal(windows[1].samples, waveform[32000:64000])
    assert float(windows[1].samples[-1]) == 63999.0  # the 1.3 s tail (64000..84799) is in no window


def test_44100_hz_windows_keep_the_input_rate(profile):
    windows = complete_windows(_ramp(4.0, 44100), 44100, profile)
    assert [w.samples.shape for w in windows] == [(88200,), (88200,)]
    assert window_samples(44100, profile) == 88200


def test_stereo_is_cut_along_frames_and_keeps_channels(profile):
    rate = 16000
    frames = round(5.3 * rate)
    stereo = np.stack([np.arange(frames), -np.arange(frames)], axis=1).astype(np.float32)  # (frames, 2)
    windows = complete_windows(stereo, rate, profile)
    assert [w.samples.shape for w in windows] == [(32000, 2), (32000, 2)]
    np.testing.assert_array_equal(windows[1].samples, stereo[32000:64000])
    channels_first = complete_windows(stereo.T, rate, profile, channel_axis=0)
    assert [w.samples.shape for w in channels_first] == [(2, 32000), (2, 32000)]
    np.testing.assert_array_equal(channels_first[1].samples, stereo.T[:, 32000:64000])


def test_parity_with_the_stage13_window_cutter(profile):
    # Test-only import: the API code never imports src.evaluation (D35); the cut must still match Stage 13's.
    from src.evaluation.external_run import iter_complete_windows

    rng = np.random.default_rng(63)
    for seconds, rate, stereo in [(5.3, 16000, False), (60.0, 16000, False), (7.9, 44100, True), (1.9, 16000, False)]:
        frames = round(seconds * rate)
        waveform = rng.standard_normal((frames, 2) if stereo else frames).astype(np.float32)
        ours = complete_windows(waveform, rate, profile)
        theirs = list(iter_complete_windows(waveform, rate, profile))
        assert [w.index for w in ours] == [index for index, _ in theirs]
        for window, (_, samples) in zip(ours, theirs):
            np.testing.assert_array_equal(window.samples, samples)


@pytest.mark.parametrize("rate", [0, -16000, 16000.0, True])
def test_bad_sample_rate_raises(profile, rate):
    with pytest.raises(ValueError, match="sample_rate"):
        complete_windows(_ramp(2.0, 16000), rate, profile)


def test_three_dimensional_input_raises(profile):
    with pytest.raises(ValueError, match="one- or two-dimensional"):
        complete_windows(np.zeros((2, 2, 32000), dtype=np.float32), 16000, profile)


def test_window_length_comes_from_the_profile(profile):
    three = dataclasses.replace(profile, waveform={**profile.waveform, "duration_seconds": 3.0})
    assert len(complete_windows(_ramp(7.0, 16000), 16000, three)) == 2
    assert profile.waveform["duration_seconds"] == 2.0


def test_d17_threshold_is_read_from_the_profile(profile):
    assert min_speech_fraction(profile) == 0.5


def test_d17_exactly_half_speech_is_kept_just_below_is_dropped(profile):
    assert is_kept(0.50, profile) is True
    assert is_kept(0.4999, profile) is False
    assert is_kept(1.0, profile) is True
    assert is_kept(0.0, profile) is False


@pytest.mark.parametrize("fraction", [-0.1, 1.1, float("nan"), True, "0.5"])
def test_d17_rejects_invalid_fractions(profile, fraction):
    with pytest.raises(ValueError, match="speech_fraction"):
        is_kept(fraction, profile)
