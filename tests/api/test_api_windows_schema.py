"""api/windows_schema.py: the stored window array, schema version 1 (D63, ADR 0016; api_design §5, §7)."""
from __future__ import annotations

import copy

import pytest

from api.windows_schema import LABELS, MAX_WINDOWS, WINDOWS_SCHEMA_VERSION, validate_window_entry, validate_windows


def window(index: int, p: float | None = 0.25, label: str = "authentic") -> dict:
    return {"index": index, "start_s": 2.0 * index, "end_s": 2.0 * (index + 1), "p": p, "label": label}


VALID = [window(0, None, "no_speech"), window(1, 0.9, "synthetic"), window(2, 0.5, "uncertain"), window(3)]


def test_constants():
    assert WINDOWS_SCHEMA_VERSION == 1
    assert MAX_WINDOWS == 30
    assert LABELS == ("synthetic", "uncertain", "authentic", "no_speech")


def test_valid_arrays_pass():
    validate_windows(VALID)
    validate_windows([window(0)])
    validate_windows([window(i) for i in range(30)])
    validate_windows([window(0, 0.0), window(1, 1.0, "synthetic")])
    validate_windows([window(0, 5e-324)])


@pytest.mark.parametrize("windows, match", [
    ([], "1 to 30"),
    ([window(i) for i in range(31)], "1 to 30"),
    (tuple(VALID), "must be a list"),
    (None, "must be a list"),
], ids=["empty", "31", "tuple", "none"])
def test_array_shape(windows, match):
    with pytest.raises(ValueError, match=match):
        validate_windows(windows)


def broken(position: int, **changes) -> list[dict]:
    windows = copy.deepcopy(VALID)
    windows[position].update(changes)
    return windows


@pytest.mark.parametrize("windows, match", [
    (broken(1, index=2), "index must be 1"),
    ([window(1)], "index must be 0"),
    (broken(0, index=False), "index must be 0"),
    (broken(1, index=1.0), "index must be 1"),
    (broken(1, label="spoof"), "label must be one of"),
    (broken(1, label="Synthetic"), "label must be one of"),
    (broken(0, p=0.1), "p must be null for a no_speech window"),
    (broken(1, p=None), "p must be a finite float"),
    (broken(1, p=1.0000001), "p must be a finite float"),
    (broken(1, p=-0.0001), "p must be a finite float"),
    (broken(1, p=float("nan")), "p must be a finite float"),
    (broken(1, p=float("inf")), "p must be a finite float"),
    (broken(1, p=1), "p must be a finite float"),
    (broken(1, p=True), "p must be a finite float"),
    (broken(1, p="0.9"), "p must be a finite float"),
    (broken(1, start_s=2), "start_s and end_s"),
    (broken(1, end_s=float("inf")), "start_s and end_s"),
    (broken(1, end_s=2.0), "start_s and end_s"),
    (broken(0, start_s=-2.0), "start_s and end_s"),
    (broken(2, start_s=3.0), "before the previous window ends"),
], ids=lambda value: None if isinstance(value, list) else value)
def test_entry_rules(windows, match):
    with pytest.raises(ValueError, match=match):
        validate_windows(windows)


@pytest.mark.parametrize("change", ["missing", "extra", "not a dict"])
def test_entry_keys_are_exact(change):
    windows = copy.deepcopy(VALID)
    if change == "missing":
        del windows[2]["p"]  # p is required and never omitted
    elif change == "extra":
        windows[2]["confidence"] = 0.5
    else:
        windows[2] = [2, 4.0, 6.0, 0.5, "uncertain"]
    with pytest.raises(ValueError, match="exactly the keys"):
        validate_windows(windows)


def test_validate_window_entry_checks_one_entry_and_returns_its_end():
    assert validate_window_entry(window(0), 0) == 2.0
    assert validate_window_entry(window(40), 40, 80.0) == 82.0  # no 30-entry cap on one entry
    with pytest.raises(ValueError, match="index must be 1"):
        validate_window_entry(window(0), 1)
    with pytest.raises(ValueError, match="before the previous window ends"):
        validate_window_entry(window(1), 1, 3.0)
    with pytest.raises(ValueError, match="p must be null"):
        validate_window_entry(window(0, 0.2, "no_speech"), 0)
