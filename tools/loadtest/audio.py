"""Synthetic upload audio for P4, reproducible from a seed (brief "Audio"; D70 (4): never real recordings).

The signal is a sum of 27 tones, 125 Hz to 3,375 Hz, with seeded amplitudes and phases, at about -20 dBFS and
with no gap. D17's filter is an energy rule, not a speech detector: a 20 ms frame counts as speech when its RMS is
above -50 dBFS, and a window is kept when at least half its frames pass (configs/preprocessing.yaml "silence",
src/preprocessing/waveform.py speech_mask). So every 2 s window of these files is kept, and D63's 422 no_speech
cannot hide the model's work (tests/loadtest/test_loadtest_audio.py runs the real speech_mask on it). All tones
are below 8 kHz, so resampling to the F3 rate of 16 kHz keeps them.

After one sine table, the samples are made with integer arithmetic only, so the same seed gives the same samples
on every processor (the D58 lesson: float results can depend on the CPU). The table itself is pinned by a test.
"""
from __future__ import annotations

import hashlib
import io
import math
from dataclasses import dataclass

import numpy as np
import soundfile as sf

TABLE_SIZE = 4096
TABLE_SCALE = 32767
FUNDAMENTAL_HZ = 125
TONES = 27  # 125 Hz ... 3,375 Hz
PEAK = 16384  # the sum never exceeds this (-6 dBFS); its RMS is about -20 dBFS
PHASE_BITS = 16
DEFAULT_SEED = 2026


def sine_table() -> np.ndarray:
    """One period of a sine, rounded to int64; pinned by its SHA-256 in the tests."""
    return np.array([round(TABLE_SCALE * math.sin(2 * math.pi * i / TABLE_SIZE)) for i in range(TABLE_SIZE)],
                    dtype=np.int64)


@dataclass(frozen=True)
class AudioSpec:
    """One upload file: name, container format, sample rate, channels and exact frame count."""

    name: str
    fmt: str  # "WAV" or "FLAC"
    sample_rate: int
    channels: int
    frames: int
    signal_channels: int = 0  # channels that carry the signal; the rest are digital silence. 0 = all of them

    @property
    def extension(self) -> str:
        return self.fmt.lower()

    @property
    def duration_s(self) -> float:
        return self.frames / self.sample_rate

    @property
    def decoded_samples(self) -> int:
        """channels x frames, the quantity D71 (8)'s Q1 bound (max_decoded_samples) limits."""
        return self.channels * self.frames


# The brief's files (part 1 table and U7). Sizes are checked against GET /api/limits before any upload.
SPECS: dict[str, AudioSpec] = {
    # U1: a short file.
    "short_wav": AudioSpec("short_wav", "WAV", 16_000, 1, 3 * 16_000),
    # U1-U3, U7: the maximum WAV, 87 kHz, 2 channels, 60 s = 20,880,044 bytes (P1).
    "max_wav": AudioSpec("max_wav", "WAV", 87_000, 2, 60 * 87_000),
    # U1: the maximum FLAC, 8 channels, 192 kHz, 60 s; after the Q1 fix it must get 422 recording_too_large.
    # FLAC codes each channel on its own, so 8 signal channels would be about 35 MB, above the size limit; two carry
    # the signal and six are silence (the mono mean is then about -34 dBFS, still far above -50 dBFS). The decoded
    # size, which is what this file measures, is the same 92,160,000 samples.
    "max_flac": AudioSpec("max_flac", "FLAC", 192_000, 8, 60 * 192_000, signal_channels=2),
    # U7: a mono WAV as close to the Q1 bound as the 20 MiB size limit allows ((20,971,520 - 44) / 2 frames).
    "bound_mono_wav": AudioSpec("bound_mono_wav", "WAV", 192_000, 1, (20_971_520 - 44) // 2),
    # U7: a FLAC exactly at the Q1 bound: 96 kHz stereo, 5,242,880 frames (54.6 s), 10,485,760 samples.
    "bound_flac": AudioSpec("bound_flac", "FLAC", 96_000, 2, 10_485_760 // 2),
}


def tone_plan(seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Seeded integer amplitudes (1..100) and phase offsets (table steps) of the 27 tones."""
    rng = np.random.default_rng(seed)
    amplitudes = rng.integers(1, 101, size=TONES, dtype=np.int64)
    phases = rng.integers(0, TABLE_SIZE, size=TONES, dtype=np.int64)
    return amplitudes, phases


def mono_samples(sample_rate: int, frames: int, seed: int = DEFAULT_SEED) -> np.ndarray:
    """The int16 mono signal: integer phase accumulators into the sine table, summed and scaled to PEAK."""
    if sample_rate <= 2 * FUNDAMENTAL_HZ * TONES:
        raise ValueError(f"sample rate {sample_rate} Hz is too low for tones up to {FUNDAMENTAL_HZ * TONES} Hz")
    if frames <= 0:
        raise ValueError("frames must be positive")
    table = sine_table()
    amplitudes, phases = tone_plan(seed)
    n = np.arange(frames, dtype=np.int64)
    total = np.zeros(frames, dtype=np.int64)
    for k in range(TONES):
        freq = FUNDAMENTAL_HZ * (k + 1)
        step = (freq * TABLE_SIZE << PHASE_BITS) // sample_rate  # table steps per sample, fixed point
        index = (((phases[k] << PHASE_BITS) + n * step) >> PHASE_BITS) % TABLE_SIZE
        total += amplitudes[k] * table[index]
    scaled = np.floor_divide(total * PEAK, int(amplitudes.sum()) * TABLE_SCALE)
    return scaled.astype(np.int16)


@dataclass(frozen=True)
class AudioFile:
    spec: AudioSpec
    seed: int
    data: bytes
    sha256: str

    def record(self) -> dict:
        """What a result header keeps about the file (never the audio itself)."""
        s = self.spec
        return {"name": s.name, "format": s.fmt, "sample_rate": s.sample_rate, "channels": s.channels,
                "frames": s.frames, "signal_channels": s.signal_channels or s.channels, "duration_s": s.duration_s, "decoded_samples": s.decoded_samples,
                "bytes": len(self.data), "sha256": self.sha256, "seed": self.seed}


def make(spec: AudioSpec, seed: int = DEFAULT_SEED) -> AudioFile:
    """Encode the spec's file in memory (PCM 16-bit) and hash it."""
    mono = mono_samples(spec.sample_rate, spec.frames, seed)
    if spec.channels == 1:
        samples = mono
    else:
        samples = np.zeros((spec.frames, spec.channels), dtype=np.int16)
        samples[:, : spec.signal_channels or spec.channels] = mono[:, None]
    buf = io.BytesIO()
    sf.write(buf, samples, spec.sample_rate, format=spec.fmt, subtype="PCM_16")
    data = buf.getvalue()
    return AudioFile(spec, seed, data, hashlib.sha256(data).hexdigest())
