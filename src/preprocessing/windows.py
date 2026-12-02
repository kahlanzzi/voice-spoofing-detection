"""Upload windows for the application (D63, ADR 0016; D5, D17).

complete_windows() cuts a decoded recording into complete, non-overlapping windows of the profile's
duration (2 s, D5), in order from the start of the input; a trailing fragment shorter than one
window is dropped. Each window keeps the input's sample rate and channels: the caller runs the
frozen preprocessing profile on every window (preprocess_waveform), then is_kept() applies the D17
speech filter to that window's speech fraction.

The window length and the D17 threshold come from the profile passed in, which in the API is the
bundle's frozen copy of configs/preprocessing.yaml (profile.py enforces 2.0 s and 0.50). This module
is pure: no I/O, no model, and it does not import src.evaluation (Stage 13 entry point, D35).
"""
from __future__ import annotations

from dataclasses import dataclass
from numbers import Real

import numpy as np

from .profile import PreprocessingProfile


@dataclass(frozen=True)
class RawWindow:
    """One complete window: zero-based index, start (inclusive) and end (exclusive) in seconds from
    the start of the input, and its samples at the input's rate and channel layout."""

    index: int
    start_s: float
    end_s: float
    samples: np.ndarray


def _window_seconds(profile: PreprocessingProfile) -> float:
    seconds = profile.waveform["duration_seconds"]
    if isinstance(seconds, bool) or not isinstance(seconds, Real) or not np.isfinite(seconds) or seconds <= 0:
        raise ValueError(f"profile duration_seconds must be a positive number, got {seconds!r}")
    return float(seconds)


def window_samples(sample_rate: int, profile: PreprocessingProfile) -> int:
    """Samples per window at sample_rate; ValueError unless the duration is a whole number of samples."""
    if isinstance(sample_rate, bool) or not isinstance(sample_rate, (int, np.integer)) or sample_rate <= 0:
        raise ValueError(f"sample_rate must be a positive integer, got {sample_rate!r}")
    exact = _window_seconds(profile) * int(sample_rate)
    samples = round(exact)
    if samples <= 0 or samples != exact:
        raise ValueError(f"profile duration does not map to a whole number of samples at {sample_rate} Hz")
    return samples


def _frame_axis(array: np.ndarray, channel_axis: int) -> int:
    if array.ndim == 1:
        return 0
    if array.ndim != 2:
        raise ValueError(f"waveform must be one- or two-dimensional, got shape {array.shape}")
    axis = channel_axis if channel_axis >= 0 else array.ndim + channel_axis
    if axis not in (0, 1):
        raise ValueError(f"channel_axis must identify axis 0 or 1, got {channel_axis}")
    return 1 - axis


def complete_windows(
    waveform: np.ndarray,
    sample_rate: int,
    profile: PreprocessingProfile,
    *,
    channel_axis: int = -1,
) -> list[RawWindow]:
    """Every complete, non-overlapping window from the start of the input, in order (D63, D5).

    A recording shorter than one window gives an empty list; the caller decides what that means.
    """
    array = np.asarray(waveform)
    axis = _frame_axis(array, channel_axis)
    size = window_samples(sample_rate, profile)
    seconds = _window_seconds(profile)
    windows = []
    for index in range(array.shape[axis] // size):
        cut = [slice(None)] * array.ndim
        cut[axis] = slice(index * size, (index + 1) * size)
        windows.append(RawWindow(index=index, start_s=index * seconds, end_s=(index + 1) * seconds,
                                 samples=array[tuple(cut)]))
    return windows


def min_speech_fraction(profile: PreprocessingProfile) -> float:
    """The D17 threshold of the profile (silence.external_min_speech_fraction)."""
    value = profile.silence["external_min_speech_fraction"]
    if isinstance(value, bool) or not isinstance(value, Real) or not 0 <= value <= 1:
        raise ValueError(f"D17 speech fraction must be a number in [0, 1], got {value!r}")
    return float(value)


def is_kept(speech_fraction: float, profile: PreprocessingProfile) -> bool:
    """D17: a window is kept when its speech fraction is at least the profile's threshold."""
    if (isinstance(speech_fraction, bool) or not isinstance(speech_fraction, Real)
            or not np.isfinite(speech_fraction) or not 0 <= speech_fraction <= 1):
        raise ValueError(f"speech_fraction must be a number in [0, 1], got {speech_fraction!r}")
    return float(speech_fraction) >= min_speech_fraction(profile)
