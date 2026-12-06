"""The stored window array, schema version 1 (D63, ADR 0016; docs/api_design.md §5, §7).

validate_windows() is called on write by AnalysisRepository.add(), before the array reaches the
database; the database's CHECKs (api/schema/0002_d63_policy_and_windows.sql) are the second line.

An entry is exactly {index, start_s, end_s, p, label}:
- index: int, 0, 1, 2, ... in array order (chronological, zero-based);
- start_s < end_s: finite floats in seconds from the input's start, windows not overlapping;
- label: synthetic | uncertain | authentic | no_speech;
- p: None if and only if label is no_speech, else a finite float in [0, 1] (unrounded binary64).
The array holds 1 to 30 entries: a result with no window is never stored (422 no_speech), and a
60-second upload has at most 30 two-second windows.
"""
from __future__ import annotations

import math

WINDOWS_SCHEMA_VERSION = 1
MAX_WINDOWS = 30
LABELS = ("synthetic", "uncertain", "authentic", "no_speech")
NO_SPEECH = "no_speech"
KEYS = frozenset({"index", "start_s", "end_s", "p", "label"})


def _finite_float(value) -> bool:
    return isinstance(value, float) and math.isfinite(value)


def validate_window_entry(entry, position: int, previous_end: float | None = None) -> float:
    """Raise ValueError unless entry is a valid schema-version-1 entry at array position `position` that does
    not start before previous_end (the end of the entry before it, None for the first). Return its end_s.
    Also used for each live window (api/live_protocol.py), whose timeline has no 30-entry cap."""
    where = f"window {position}"
    if not isinstance(entry, dict) or set(entry) != KEYS:
        got = sorted(entry) if isinstance(entry, dict) else type(entry).__name__
        raise ValueError(f"{where}: must have exactly the keys {sorted(KEYS)}, got {got}")
    index = entry["index"]
    if isinstance(index, bool) or not isinstance(index, int) or index != position:
        raise ValueError(f"{where}: index must be {position}, got {index!r}")
    start, end = entry["start_s"], entry["end_s"]
    if not (_finite_float(start) and _finite_float(end) and 0 <= start < end):
        raise ValueError(f"{where}: start_s and end_s must be finite floats with 0 <= start_s < end_s, "
                         f"got {start!r}, {end!r}")
    if previous_end is not None and start < previous_end:
        raise ValueError(f"{where}: starts at {start!r}, before the previous window ends ({previous_end!r})")
    label, p = entry["label"], entry["p"]
    if label not in LABELS:
        raise ValueError(f"{where}: label must be one of {LABELS}, got {label!r}")
    if label == NO_SPEECH:
        if p is not None:
            raise ValueError(f"{where}: p must be null for a no_speech window, got {p!r}")
    elif not (_finite_float(p) and 0.0 <= p <= 1.0):
        raise ValueError(f"{where}: p must be a finite float in [0, 1] for a {label} window, got {p!r}")
    return end


def validate_windows(windows) -> None:
    """Raise ValueError unless windows is a valid schema-version-1 array."""
    if not isinstance(windows, list):
        raise ValueError(f"windows must be a list, got {type(windows).__name__}")
    if not 1 <= len(windows) <= MAX_WINDOWS:
        raise ValueError(f"windows must hold 1 to {MAX_WINDOWS} entries, got {len(windows)}")
    previous_end = None
    for position, entry in enumerate(windows):
        previous_end = validate_window_entry(entry, position, previous_end)
