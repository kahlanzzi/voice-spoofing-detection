"""tools/loadtest/audio.py: reproducible files of the brief's sizes, and every window kept by D17's filter."""
from __future__ import annotations

import hashlib
import io
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
import yaml

from tools.loadtest import audio

REPO = Path(__file__).resolve().parents[2]
# Pinned: if a platform computed a different sine table or WAV bytes, the "same seed, same file" claim would fail.
SINE_TABLE_SHA256 = "f264f2021541ff22411d3e7362fdc7a27febf877eba7290ef735861aa6858944"
WAV_SHA256 = {
    "short_wav": "20f5b8c5acc7",
    "max_wav": "4e7eada45dfeb0a18a11f6c122d6a01d74ae6ae3262ac3716ad3bf882dbda549",
}


@pytest.fixture(scope="module")
def files():
    return {name: audio.make(spec) for name, spec in audio.SPECS.items()}


@pytest.fixture(scope="module")
def limits():
    return yaml.safe_load((REPO / "configs/api.yaml").read_text(encoding="utf-8"))


def test_sine_table_is_pinned():
    assert hashlib.sha256(audio.sine_table().tobytes()).hexdigest() == SINE_TABLE_SHA256


def test_same_seed_same_bytes_other_seed_other_bytes(files):
    spec = audio.SPECS["short_wav"]
    assert audio.make(spec).data == files["short_wav"].data
    assert audio.make(spec, seed=7).sha256 != files["short_wav"].sha256


def test_wav_bytes_are_pinned(files):
    for name, expected in WAV_SHA256.items():
        assert files[name].sha256.startswith(expected), name


def test_brief_sizes(files):
    assert len(files["max_wav"].data) == 20_880_044  # brief U1: 87 kHz, 2 ch, 60 s
    assert audio.SPECS["max_wav"].duration_s == 60
    assert audio.SPECS["max_flac"].decoded_samples == 8 * 192_000 * 60
    assert audio.SPECS["bound_flac"].decoded_samples == 10_485_760  # D71 (8) max_decoded_samples
    assert audio.SPECS["bound_mono_wav"].decoded_samples <= 10_485_760


def test_every_file_fits_the_current_limits(files, limits):
    for f in files.values():
        assert len(f.data) <= limits["max_size_bytes"], f.spec.name
        assert f.spec.duration_s <= limits["max_duration_s"], f.spec.name
        assert f.spec.extension in limits["formats"], f.spec.name


def test_files_decode_to_their_spec(files):
    for f in files.values():
        info = sf.info(io.BytesIO(f.data))
        assert (info.samplerate, info.channels, info.frames) == (f.spec.sample_rate, f.spec.channels, f.spec.frames)


def test_max_flac_silent_channels(files):
    data, _ = sf.read(io.BytesIO(files["max_flac"].data), frames=48_000, dtype="int16")
    assert np.abs(data[:, :2]).max() > 0
    assert not data[:, 2:].any()


def test_peak_never_clips():
    mono = audio.mono_samples(16_000, 16_000)
    assert np.abs(mono.astype(np.int64)).max() <= audio.PEAK


@pytest.mark.parametrize("name", ["max_wav", "max_flac", "bound_mono_wav", "bound_flac", "short_wav"])
def test_every_window_is_kept_by_the_f3_speech_filter(files, name):
    """The API's path to windows: decode, F3 mono mean, F3 resample to 16 kHz, D17 speech_mask per 20 ms frame.
    Every frame must count as speech, so no 2 s window can be dropped as no_speech (D63)."""
    from src.preprocessing import load_profile
    from src.preprocessing.waveform import _mono, _resample, speech_mask

    profile = load_profile(REPO / "configs/preprocessing.yaml")
    f = files[name]
    frames = min(f.spec.frames, 10 * f.spec.sample_rate)  # the first 10 s: the signal is periodic
    data, sr = sf.read(io.BytesIO(f.data), frames=frames, dtype="float32", always_2d=True)
    mono = _resample(_mono(data, channel_axis=1), sr, profile)
    mask = speech_mask(mono, profile)
    assert mask.all(), f"{name}: {int((~mask).sum())} frames under the D17 threshold"
