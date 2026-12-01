import pytest
from pydantic import ValidationError

from api.schemas import AnalysisResponse, Error, Note, NoteRequest, NoteResponse, StoredAnalysis

# A mock or legacy result: every D63 summary field is present and null (ADR 0016).
NULL_D63 = {"spoof_probability": None, "threshold": None, "uncertain_band": None, "policy_provenance": None}

VALID = {
    "prediction": "uncertain",
    "confidence": 0.62,
    "risk_level": "MEDIUM",
    "model_version": "mock",
    "profile_version": "preprocessing-v1",
    "policy_version": "risk-v1",
    "request_id": "req_8fa98c02e4b14d0c9a1f3b7d6e5c2a10",
    "notice": "Decision support only.",
}


def test_valid_analysis_response_has_exactly_the_8_fields():
    assert AnalysisResponse(**VALID).model_dump() == VALID
    assert len(AnalysisResponse.model_fields) == 8


def test_ninth_field_is_rejected():
    with pytest.raises(ValidationError):
        AnalysisResponse(**VALID, processing_ms=840)


@pytest.mark.parametrize("field", sorted(VALID))
def test_missing_field_is_rejected(field):
    data = {k: v for k, v in VALID.items() if k != field}
    with pytest.raises(ValidationError):
        AnalysisResponse(**data)


@pytest.mark.parametrize("field, value", [
    ("prediction", "spoof"),
    ("risk_level", "low"),
    ("confidence", 1.5),
    ("confidence", -0.1),
    ("request_id", "req_8fa98c02"),
    ("request_id", "req_8FA98C02E4B14D0C9A1F3B7D6E5C2A10"),
])
def test_invalid_values_are_rejected(field, value):
    with pytest.raises(ValidationError):
        AnalysisResponse(**{**VALID, field: value})


def test_stored_analysis_keeps_the_section_11_object_whole():
    summary = {**VALID, **NULL_D63}
    stored = StoredAnalysis(analysis=summary, created_at="2026-10-30T09:14:05Z", note=None)
    assert stored.model_dump() == {"analysis": summary, "created_at": "2026-10-30T09:14:05Z", "note": None}
    with pytest.raises(ValidationError):
        StoredAnalysis(analysis=summary, created_at="2026-10-30T09:14:05Z", note=None, processing_ms=1)
    with pytest.raises(ValidationError):  # the D63 fields are required, even when null
        StoredAnalysis(analysis=VALID, created_at="2026-10-30T09:14:05Z", note=None)


def test_error_shape_allows_null_request_id_and_nothing_else():
    body = {"error": {"code": "not_found", "message": "Not found.", "request_id": None}}
    assert Error(**body).model_dump() == body
    with pytest.raises(ValidationError):
        Error(error={**body["error"], "prediction": "synthetic"})


def test_note_request_is_exactly_one_string_text():
    assert NoteRequest.model_validate_json('{"text": "ok"}').text == "ok"


@pytest.mark.parametrize("body", ['{}', '{"text": 5}', '{"text": null}', '{"text": ["a"]}',
                                  '{"text": "ok", "author": "x"}', '"ok"', 'not json'])
def test_note_request_refuses_anything_else(body):
    with pytest.raises(ValidationError):
        NoteRequest.model_validate_json(body)


def test_note_response_allows_a_null_note():
    assert NoteResponse(note=None).model_dump() == {"note": None}


def test_note_has_text_updated_at_and_a_nullable_updated_by():
    note = {"text": "ok", "updated_at": "2026-11-01T09:20:11Z", "updated_by": "analyst01"}
    assert NoteResponse(note=note).model_dump() == {"note": note}
    assert Note(text="ok", updated_at="2026-10-30T09:20:11Z", updated_by=None).updated_by is None
    with pytest.raises(ValidationError):  # always present, null for notes saved before sign-in (§4.6)
        Note(text="ok", updated_at="2026-10-30T09:20:11Z")


@pytest.mark.parametrize("half_width", [float("inf"), float("nan"), 1.5, -0.1])
def test_policy_provenance_half_width_is_in_0_1(half_width):
    from api.schemas import PolicyProvenance

    fields = {"threshold": 0.633, "half_width": 0.364, "target_deferral": 0.1, "deferral_on_fit": 0.0993,
              "n_spoof_fit": 100, "n_bonafide_fit": 120, "model_version": "m", "bundle_manifest_sha256": "a" * 64}
    assert PolicyProvenance(**{**fields, "half_width": 1.0}).half_width == 1.0
    with pytest.raises(ValidationError):
        PolicyProvenance(**{**fields, "half_width": half_width})
