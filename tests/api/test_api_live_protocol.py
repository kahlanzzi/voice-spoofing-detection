"""api/live_protocol.py: the /api/live protocol core (docs/api_design.md §4.9, §5; D52, D63).

Pure tests: no socket, no pool, no database. T-eq1 to T-eq3 check that a live session and an upload of the
same samples decode, window and calibrate to the same values (D52 (5)); they use soundfile, the profile and
the committed risk policies, which only the tests import.
"""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from api.config import load_api_config
from api.live_protocol import (LIVE_ERRORS, TREND_KEPT, WARMUP_KEPT, LiveAggregator, LiveError, LiveLimits,
                               LivePolicy, LiveSession, LiveWindow, Phase, WindowAssembler, check_audio,
                               error_message, new_live_session_id, parse_start, parse_text, pcm_s16le_to_float32,
                               ready_message, window_size)
from api.windows_schema import validate_window_entry
from src.risk.aggregate import file_decision, label_windows
from src.risk.policy import RiskPolicy

REPO = Path(__file__).resolve().parents[2]
POLICY_FILES = [REPO / "docs" / "audit_evidence" / "stage10_risk" / "risk_policy.json",
                REPO / "docs" / "audit_evidence" / "v2_risk" / "risk_policy.json"]
LIMITS = LiveLimits(rate_min=8000, rate_max=192000, max_message_bytes=65536, backlog=2, max_session_s=600,
                    idle_timeout_s=30)
POLICY = LivePolicy(threshold=0.5, half_width=0.2, target_deferral=0.1, deferral_on_fit=0.099, n_spoof_fit=669,
                    n_bonafide_fit=660, model_version="crnn-v2", profile_version="preprocessing-v1",
                    policy_version="risk-v2", bundle_manifest_sha256="a" * 64)
IDENTITY_KEYS = ["type", "model_version", "profile_version", "policy_version", "bundle_manifest_sha256", "threshold",
                 "uncertain_band", "policy_provenance", "window", "running_result"]


def start(rate=48000, fmt="pcm_s16le") -> str:
    return json.dumps({"type": "start", "sample_rate": rate, "format": fmt})


STOP = json.dumps({"type": "stop"})


def streaming(limits=LIMITS, rate=16000) -> LiveSession:
    session = LiveSession(limits)
    assert session.on_text(start(rate)) == "start"
    return session


def code_of(call) -> tuple[str, int]:
    with pytest.raises(LiveError) as info:
        call()
    return info.value.code, info.value.close_code


def pcm(samples: np.ndarray) -> bytes:
    return np.asarray(samples, dtype="<i2").tobytes()


def int16_noise(n: int, seed: int = 0) -> np.ndarray:
    return np.random.default_rng(seed).integers(-32768, 32768, n, dtype=np.int16)


def win(index: int) -> LiveWindow:
    return LiveWindow(index=index, start_s=2.0 * index, end_s=2.0 * (index + 1), pcm=b"")


# --- 1-8: parsing, codes and phases -------------------------------------------------------------------

@pytest.mark.parametrize("text", ["not json", "[1, 2]", '"start"', "3", "{}", '{"kind": "start"}',
                                  '{"type": "pause"}', '{"type": 1}', '{"type": ["start"]}'])
def test_1_bad_text_is_invalid_request_4400(text):
    assert code_of(lambda: parse_text(text)) == ("invalid_request", 4400)
    session = LiveSession(LIMITS)
    assert code_of(lambda: session.on_text(text)) == ("invalid_request", 4400)
    assert session.phase is Phase.DONE


@pytest.mark.parametrize("text", [json.dumps({"type": "start", "sample_rate": 48000, "format": "pcm_s16le", "x": 1}),
                                  json.dumps({"type": "start", "sample_rate": 48000}),
                                  json.dumps({"type": "stop", "reason": "done"})])
def test_2_unknown_or_missing_fields_are_invalid_request(text):
    assert code_of(lambda: parse_text(text)) == ("invalid_request", 4400)


@pytest.mark.parametrize("rate", [48000.0, True, "48000", None, 7999, 192001, -1, 0])
def test_3_bad_sample_rate_is_unsupported_audio(rate):
    assert code_of(lambda: parse_start(parse_text(start(rate)), LIMITS)) == ("unsupported_audio", 4400)


@pytest.mark.parametrize("rate", [8000, 192000, 44100])
def test_3_sample_rate_limits_are_accepted(rate):
    assert parse_start(parse_text(start(rate)), LIMITS) == rate


@pytest.mark.parametrize("fmt", ["pcm_f32le", "PCM_S16LE", "", None, 16])
def test_4_other_formats_are_unsupported_audio(fmt):
    session = LiveSession(LIMITS)
    assert code_of(lambda: session.on_text(start(fmt=fmt))) == ("unsupported_audio", 4400)
    assert session.phase is Phase.DONE


def test_5_transitions_outside_the_table_are_invalid_request():
    repeated = streaming()
    assert code_of(lambda: repeated.on_text(start())) == ("invalid_request", 4400)
    assert repeated.phase is Phase.DONE

    stop_first = LiveSession(LIMITS)
    assert code_of(lambda: stop_first.on_text(STOP)) == ("invalid_request", 4400)

    audio_first = LiveSession(LIMITS)
    assert code_of(lambda: audio_first.on_binary(b"\x00\x00")) == ("invalid_request", 4400)

    twice = streaming()
    assert twice.on_text(STOP) == "stop" and twice.phase is Phase.DRAINING
    assert code_of(lambda: twice.on_text(STOP)) == ("invalid_request", 4400)

    after_stop = streaming()
    after_stop.on_text(STOP)
    assert code_of(lambda: after_stop.on_binary(b"\x00\x00")) == ("invalid_request", 4400)
    assert after_stop.phase is Phase.DONE


def test_6_message_size_then_parity():
    assert code_of(lambda: check_audio(b"\x00" * 65537, LIMITS)) == ("message_too_large", 1009)
    assert code_of(lambda: check_audio(b"\x00" * 65539, LIMITS)) == ("message_too_large", 1009)  # size first
    assert code_of(lambda: check_audio(b"\x00" * 3, LIMITS)) == ("invalid_request", 4400)
    check_audio(b"\x00" * 65536, LIMITS)
    session = streaming()
    assert session.on_binary(b"") == []  # 0 bytes: accepted, adds nothing
    assert code_of(lambda: session.on_binary(b"\x00" * 65537)) == ("message_too_large", 1009)
    assert session.phase is Phase.DONE


def test_7_error_table_and_error_events():
    assert {code: close for code, (close, _) in LIVE_ERRORS.items()} == {
        "invalid_request": 4400, "unsupported_audio": 4400, "message_too_large": 1009, "analysis_unavailable": 1013,
        "live_overloaded": 1013, "analysis_timeout": 1013, "session_expired": 4401, "live_idle_timeout": 4408,
        "live_too_long": 4408, "internal_error": 1011}
    for code, (_, message) in LIVE_ERRORS.items():
        retry = 30 if code == "analysis_unavailable" else None
        event = error_message(code, "live_" + "0" * 32, retry)
        expected = {"type", "error", "session_id"} | ({"retry_after_s"} if retry else set())
        assert set(event) == expected
        assert event["error"] == {"code": code, "message": message, "request_id": None}
    assert error_message("internal_error")["session_id"] is None
    with pytest.raises(ValueError):
        error_message("analysis_unavailable")
    with pytest.raises(ValueError):
        error_message("live_overloaded", retry_after_s=30)
    with pytest.raises(ValueError):
        error_message("no_such_code")


def test_8_ready_message_and_session_id():
    config = load_api_config()
    limits = LiveLimits.from_config(config)
    session_id = new_live_session_id()
    assert re.fullmatch(r"live_[0-9a-f]{32}", session_id) and new_live_session_id() != session_id
    assert ready_message(session_id, limits, is_mock=True) == {
        "type": "ready", "session_id": session_id, "window_s": 2.0, "warmup_kept_windows": 3,
        "max_message_bytes": config.live_max_message_bytes, "idle_timeout_s": config.live_idle_timeout_s,
        "max_session_s": config.live_max_session_s, "is_mock": True}
    assert ready_message(session_id, limits, is_mock=False)["is_mock"] is False


# --- 9-14: windowing ----------------------------------------------------------------------------------

def _windows_by_chunks(data: bytes, rate: int, sizes) -> list[LiveWindow]:
    assembler = WindowAssembler(rate, 600)
    out, at, i = [], 0, 0
    while at < len(data):
        size = sizes[i % len(sizes)]
        out += assembler.push(data[at:at + size])
        at, i = at + size, i + 1
    return out


def test_9_chunking_does_not_change_the_windows():
    rate = 16000
    data = pcm(int16_noise(int(rate * 7.3)))
    reference = _windows_by_chunks(data, rate, [len(data)])
    random_sizes = [2 * int(n) for n in np.random.default_rng(1).integers(1, 20000, 200)]
    for sizes in ([2], [9600], [65536], random_sizes):
        assert _windows_by_chunks(data, rate, sizes) == reference
    assert len(reference) == 3


@pytest.mark.parametrize("rate", [8000, 16000, 44100, 48000, 192000])
def test_10_index_start_end_at_each_rate(rate):
    assert window_size(rate) == 2 * rate
    windows = WindowAssembler(rate, 600).push(pcm(np.zeros(2 * rate * 3 + 5, dtype=np.int16)))
    assert [(w.index, w.start_s, w.end_s, len(w.pcm)) for w in windows] == [
        (0, 0.0, 2.0, 4 * rate), (1, 2.0, 4.0, 4 * rate), (2, 4.0, 6.0, 4 * rate)]


def test_11_stop_drops_the_remainder_and_a_short_session_has_no_window():
    session = streaming(rate=16000)
    assert session.on_binary(pcm(np.zeros(31999, dtype=np.int16))) == []
    assert session.on_text(STOP) == "stop"
    assert session.dropped_samples == 31999
    long = streaming(rate=16000)
    assert len(long.on_binary(pcm(np.zeros(32000 + 10, dtype=np.int16)))) == 1
    long.window_started()
    long.on_text(STOP)
    assert long.dropped_samples == 10


def test_12_session_length_limit_is_stream_time():
    assembler = WindowAssembler(8000, 2)  # 2 s at 8 kHz = 16,000 samples
    assert len(assembler.push(pcm(np.zeros(16000, dtype=np.int16)))) == 1
    assert assembler.stream_s == 2.0
    assert code_of(lambda: assembler.push(b"\x00\x00")) == ("live_too_long", 4408)
    session = streaming(LiveLimits(**{**LIMITS.__dict__, "max_session_s": 2}), rate=8000)
    session.on_binary(pcm(np.zeros(16000, dtype=np.int16)))
    session.window_started()
    assert code_of(lambda: session.on_binary(b"\x00\x00")) == ("live_too_long", 4408)
    assert session.phase is Phase.DONE


def test_13_indexes_go_past_the_upload_cap():
    assembler = WindowAssembler(8000, 600)
    windows = assembler.push(pcm(np.zeros(8000 * 2 * 32, dtype=np.int16)))
    assert [w.index for w in windows] == list(range(32))
    aggregator = LiveAggregator(POLICY)
    for w in windows:
        update, _ = aggregator.add(w, 0.1)
    assert update["window"]["index"] == 31 and update["window"]["start_s"] == 62.0


def test_14_backlog_counts_waiting_windows_not_the_one_in_flight():
    session = streaming(rate=8000)  # backlog 2
    one_window = pcm(np.zeros(16000, dtype=np.int16))
    session.on_binary(one_window)
    session.window_started()  # window 0 in flight: not counted
    session.on_binary(one_window)
    session.on_binary(one_window)
    assert session.waiting == 2
    assert code_of(lambda: session.on_binary(one_window)) == ("live_overloaded", 1013)
    assert session.phase is Phase.DONE
    with pytest.raises(ValueError):
        LiveSession(LIMITS).window_started()


# --- 15-17: equality with uploads (D52 (5)) -----------------------------------------------------------

def _wav(samples: np.ndarray, rate: int) -> bytes:
    buffer = io.BytesIO()
    sf.write(buffer, samples, rate, format="WAV", subtype="PCM_16")
    return buffer.getvalue()


def test_15_t_eq1_decoding_equals_soundfile_float32():
    samples = np.concatenate([np.array([-32768, -1, 0, 1, 32767], dtype=np.int16), int16_noise(100000, 2)])
    uploaded, _ = sf.read(io.BytesIO(_wav(samples, 16000)), dtype="float32", always_2d=False)
    live = pcm_s16le_to_float32(pcm(samples))
    assert live.dtype == uploaded.dtype == np.float32
    assert np.array_equal(live, uploaded)
    assert live.tobytes() == uploaded.tobytes()


@pytest.mark.parametrize("rate", [16000, 44100, 48000])
def test_16_t_eq2_windows_equal_the_upload_windows(rate):
    from src.preprocessing import load_profile
    from src.preprocessing.windows import complete_windows, window_samples

    profile = load_profile(REPO / "configs" / "preprocessing.yaml")
    assert window_size(rate) == window_samples(rate, profile)
    samples = int16_noise(int(rate * 9.7), 3)
    waveform, read_rate = sf.read(io.BytesIO(_wav(samples, rate)), dtype="float32", always_2d=False)
    upload = complete_windows(waveform, int(read_rate), profile)
    data = pcm(samples)
    sizes = [2 * int(n) for n in np.random.default_rng(4).integers(1, 30000, 100)]
    live = _windows_by_chunks(data, rate, sizes)
    assert [(w.index, w.start_s, w.end_s) for w in live] == [(w.index, w.start_s, w.end_s) for w in upload]
    for lw, uw in zip(live, upload):
        assert pcm_s16le_to_float32(lw.pcm).tobytes() == np.ascontiguousarray(uw.samples).tobytes()


@pytest.mark.parametrize("path", POLICY_FILES, ids=lambda p: p.parent.name)
def test_17_t_eq3_per_window_calibration_equals_the_batch(path):
    policy = RiskPolicy.from_json(path.read_text(encoding="utf-8"))
    rng = np.random.default_rng(5)
    logits = np.concatenate([rng.normal(0.0, 4.0, 3000), [0.0, -0.0, 1e-300, -1e-300, 40.0, -40.0, 700.0, -700.0]])
    differing = []
    for n in range(1, 31):  # an upload calibrates its kept windows, 1 to 30, in one call
        for start_at in range(0, len(logits) - n, 97):
            batch = logits[start_at:start_at + n]
            together = np.asarray(policy.calibration.transform(batch), dtype=np.float64).reshape(-1)
            alone = np.array([np.asarray(policy.calibration.transform(np.asarray([v], dtype=np.float64)),
                                         dtype=np.float64).reshape(-1)[0] for v in batch])
            if together.tobytes() != alone.tobytes():
                differing += [(float(v), float(a), float(b)) for v, a, b in zip(batch, together, alone) if a != b]
    assert differing == [], differing[:10]


# --- 18-23: aggregation -------------------------------------------------------------------------------

def _feed(p_values, policy=POLICY):
    aggregator = LiveAggregator(policy)
    events = [aggregator.add(win(i), p) for i, p in enumerate(p_values)]
    return aggregator, events


def test_18_interleaved_no_speech():
    _, events = _feed([0.1, None, 0.2, 0.15])
    updates = [u for u, _ in events]
    assert [u["window"]["index"] for u in updates] == [0, 1, 2, 3]
    assert updates[1]["window"]["p"] is None and updates[1]["window"]["label"] == "no_speech"
    assert [u["running_result"] is None for u in updates] == [True, True, True, False]
    assert all(t["last5_mean_p"] is None for _, t in events)
    assert [t["window_index"] for _, t in events] == [0, 1, 2, 3]


def test_19_trend_is_the_last_five_kept():
    p = [0.1, 0.2, 0.3, 0.4, 0.5, None, 0.9]
    _, events = _feed(p)
    trends = [t["last5_mean_p"] for _, t in events]
    first = file_decision([0.1, 0.2, 0.3, 0.4, 0.5], POLICY).spoof_probability
    assert trends[:4] == [None] * 4
    assert trends[4] == first and trends[5] == first  # a no-speech window changes nothing
    assert trends[6] == float(np.mean(np.asarray([0.2, 0.3, 0.4, 0.5, 0.9], dtype=np.float64)))
    assert events[5][0]["running_result"] == events[4][0]["running_result"]


def test_20_labels_and_running_result_equal_the_upload_functions():
    policy_v2 = RiskPolicy.from_json(POLICY_FILES[1].read_text(encoding="utf-8"))
    live_policy = LivePolicy(threshold=policy_v2.threshold, half_width=policy_v2.half_width,
                             target_deferral=policy_v2.target_deferral, deferral_on_fit=policy_v2.deferral_on_fit,
                             n_spoof_fit=policy_v2.n_spoof_fit, n_bonafide_fit=policy_v2.n_bonafide_fit,
                             model_version="crnn-v2", profile_version="preprocessing-v1",
                             policy_version=policy_v2.version, bundle_manifest_sha256="b" * 64)
    rng = np.random.default_rng(6)
    p = [None if rng.random() < 0.2 else float(v) for v in rng.random(40)]
    aggregator, events = _feed(p, live_policy)
    assert [u["window"]["label"] for u, _ in events] == label_windows(p, policy_v2)
    kept = [v for v in p if v is not None]
    upload = file_decision(kept, policy_v2)
    assert events[-1][0]["running_result"] == {"spoof_probability": upload.spoof_probability,
                                               "prediction": upload.prediction, "confidence": upload.confidence,
                                               "risk_level": upload.risk_level}
    assert aggregator.final("live_" + "1" * 32)["running_result"] == events[-1][0]["running_result"]


def test_21_band_edges_and_an_unclamped_band():
    lower, upper = 0.5 - 0.2, 0.5 + 0.2
    _, events = _feed([lower, upper, np.nextafter(lower, 0.0), np.nextafter(upper, 0.0)])
    assert [u["window"]["label"] for u, _ in events] == ["uncertain", "synthetic", "authentic", "uncertain"]
    assert events[0][0]["window"]["p"] == lower  # unrounded
    wide = LivePolicy(**{**POLICY.__dict__, "threshold": 0.9, "half_width": 0.3})
    (update, _), = _feed([0.95], wide)[1]
    assert update["uncertain_band"] == [0.9 - 0.3, 0.9 + 0.3] and update["uncertain_band"][1] > 1.0


@pytest.mark.parametrize("p_values, total, kept", [([], 0, 0), ([None, 0.2], 2, 1), ([0.2, None, 0.3], 3, 2),
                                                   ([0.2, 0.3, None, 0.4], 4, 3)])
def test_22_final(p_values, total, kept):
    aggregator, _ = _feed(p_values)
    final = aggregator.final("live_" + "2" * 32)
    assert (final["windows_total"], final["windows_kept"]) == (total, kept)
    assert set(final) == {"type", "session_id", "windows_total", "windows_kept", "running_result"}
    if kept < WARMUP_KEPT:
        assert final["running_result"] is None  # §4.9 as written (L1-R1)
    else:
        assert final["running_result"]["spoof_probability"] == file_decision([0.2, 0.3, 0.4], POLICY).spoof_probability


def test_23_every_window_update_has_the_d63_fields_and_a_valid_window():
    p = [0.1, None, 0.6, 0.95, 0.4, 0.2]
    _, events = _feed(p)
    previous_end = None
    for i, (update, trend) in enumerate(events):
        assert list(update) == IDENTITY_KEYS
        assert update["type"] == "window_update" and trend["type"] == "trend"
        assert update["policy_provenance"] == {
            "threshold": 0.5, "half_width": 0.2, "target_deferral": 0.1, "deferral_on_fit": 0.099,
            "n_spoof_fit": 669, "n_bonafide_fit": 660, "model_version": "crnn-v2", "bundle_manifest_sha256": "a" * 64}
        assert update["uncertain_band"] == [0.5 - 0.2, 0.5 + 0.2]
        previous_end = validate_window_entry(update["window"], i, previous_end)
        json.dumps(update)  # serialisable as sent


def test_window_results_must_come_in_order_and_be_probabilities():
    aggregator = LiveAggregator(POLICY)
    with pytest.raises(ValueError):
        aggregator.add(win(1), 0.5)
    for bad in (1.5, -0.1, float("nan"), True, "0.5"):
        with pytest.raises(ValueError):
            aggregator.add(win(0), bad)
    assert aggregator.windows_total == 0


def test_constants_match_the_contract():
    assert (WARMUP_KEPT, TREND_KEPT) == (3, 5)
    with pytest.raises(ValueError):
        window_size(True)
    with pytest.raises(ValueError):
        window_size(16000, 2.00001)
    with pytest.raises(ValueError):
        LiveError("no_such_code")


def test_the_core_imports_no_heavy_library():
    import subprocess
    import sys

    code = ("import sys, api.live_protocol; print(sorted({m.split('.')[0] for m in sys.modules} "
            "& {'torch', 'librosa', 'soundfile', 'soxr'}))")
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]"
