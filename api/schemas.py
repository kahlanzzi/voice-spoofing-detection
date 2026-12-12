"""Request and response shapes (docs/api_design.md §4.1, §4.2, §4.4, §4.6, §4.7, §4.8, §5, §6). Every model
forbids extra fields.

AnalysisResponse is exactly the 8 Protocol §11 fields; the web app mirrors it (ADR 0008 §3), so a
field is added or removed only through a contract change. D63 (ADR 0016) extends it without changing it:
AnalysisSummary adds the calibrated spoof probability and the policy values (History items), AnalysisDetail
adds the ordered windows (POST /analyses and GET /analyses/{request_id}). For a mock or legacy result every
D63 field is null; for a real one every field is set.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictStr, model_validator

REQUEST_ID_PATTERN = r"^req_[0-9a-f]{32}$"

Verdict = Literal["synthetic", "uncertain", "authentic"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AnalysisResponse(_Strict):
    prediction: Verdict
    confidence: float = Field(ge=0.0, le=1.0)
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    model_version: str
    profile_version: str
    policy_version: str
    request_id: str = Field(pattern=REQUEST_ID_PATTERN)
    notice: str


class PolicyProvenance(_Strict):
    """Copied from the verified RiskPolicy and bundle manifest of the response's policy_version (ADR 0016)."""
    threshold: float = Field(ge=0.0, le=1.0)
    half_width: float = Field(ge=0.0, le=1.0)
    target_deferral: float = Field(ge=0.0, le=1.0)
    deferral_on_fit: float = Field(ge=0.0, le=1.0)
    n_spoof_fit: int = Field(gt=0)
    n_bonafide_fit: int = Field(gt=0)
    model_version: str
    bundle_manifest_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class AnalysisWindow(_Strict):
    """One complete 2 s window: p is the unrounded calibrated probability, null if and only if D17 dropped it."""
    index: int = Field(ge=0)
    start_s: float = Field(ge=0.0)
    end_s: float = Field(gt=0.0)
    p: float | None = Field(ge=0.0, le=1.0)
    label: Literal["synthetic", "uncertain", "authentic", "no_speech"]

    @model_validator(mode="after")
    def _p_null_iff_no_speech(self):
        if (self.p is None) != (self.label == "no_speech"):
            raise ValueError("p must be null if and only if label is no_speech")
        return self


class AnalysisSummary(AnalysisResponse):
    spoof_probability: float | None = Field(ge=0.0, le=1.0)
    threshold: float | None = Field(ge=0.0, le=1.0)
    uncertain_band: tuple[float, float] | None
    policy_provenance: PolicyProvenance | None

    @model_validator(mode="after")
    def _all_or_none(self):
        present = [v is not None for v in (self.spoof_probability, self.threshold, self.uncertain_band,
                                           self.policy_provenance)]
        if any(present) and not all(present):
            raise ValueError("the D63 fields are all set (real result) or all null (mock or legacy result)")
        return self


class AnalysisDetail(AnalysisSummary):
    windows: list[AnalysisWindow] | None

    @model_validator(mode="after")
    def _windows_with_probability(self):
        if (self.windows is None) != (self.spoof_probability is None):
            raise ValueError("windows are present if and only if spoof_probability is")
        return self


class Note(_Strict):
    text: str
    updated_at: str  # UTC, ISO 8601 with Z
    updated_by: str | None  # the author's username; None for notes saved before sign-in existed


class NoteRequest(_Strict):
    text: StrictStr  # §4.6 body; trimming and the length check are done by the route


class NoteResponse(_Strict):
    note: Note | None


class StoredAnalysis(_Strict):
    """A History or stats item: the summary, without windows (§4.4)."""
    analysis: AnalysisSummary
    created_at: str  # UTC, ISO 8601 with Z
    note: Note | None


class StoredAnalysisDetail(_Strict):
    """GET /analyses/{request_id}: the detail, with windows (§4.5)."""
    analysis: AnalysisDetail
    created_at: str  # UTC, ISO 8601 with Z
    note: Note | None


class VerdictCounts(_Strict):
    synthetic: int
    uncertain: int
    authentic: int


class HistoryResponse(_Strict):
    items: list[StoredAnalysis]
    total: int
    page: int
    page_size: int
    counts: VerdictCounts


class ErrorDetail(_Strict):
    code: str
    message: str
    request_id: str | None


class Error(_Strict):
    error: ErrorDetail


class StatusChecks(_Strict):
    analysis: Literal["available", "unavailable"]
    history_and_stats: Literal["available", "unavailable"]


class StatusVersions(_Strict):
    model_version: str
    profile_version: str
    policy_version: str


class StatusResponse(_Strict):
    state: Literal["ready", "degraded", "unavailable"]
    checked_at: str  # UTC, ISO 8601 with Z
    checks: StatusChecks
    versions: StatusVersions
    bundle_manifest_sha256: str | None
    deferral_on_fit: float
    mock: bool


class StatsToday(_Strict):
    date: str  # YYYY-MM-DD in stats_time_zone
    total: int


class StatsDay(_Strict):
    date: str  # YYYY-MM-DD in stats_time_zone
    synthetic: int
    uncertain: int
    authentic: int
    total: int


class AwaitingNote(_Strict):
    total: int
    recent: list[StoredAnalysis]


class MonitoringMarker(_Strict):
    deferral_on_fit: float
    policy_version: str
    mock: bool


class StatsResponse(_Strict):
    from_: str = Field(alias="from")  # "from" is a Python keyword
    to: str
    time_zone: str
    generated_at: str  # UTC, ISO 8601 with Z
    today: StatsToday
    total: int
    counts: VerdictCounts
    uncertain_share: float | None
    median_processing_ms: int | None
    awaiting_note: AwaitingNote
    days: list[StatsDay]
    monitoring_marker: MonitoringMarker


class LimitsResponse(_Strict):
    formats: list[str]
    max_size_bytes: int
    max_duration_s: int
    max_decoded_samples: int
    audio_deletion: str


class SignInRequest(_Strict):
    # §4.8 body; the password length limit is config, checked by the route. Never trimmed.
    username: StrictStr = Field(min_length=1)
    password: StrictStr = Field(min_length=1)


class SessionResponse(_Strict):
    username: str
    signed_in_at: str
    expires_at: str


class HealthResponse(_Strict):
    ok: Literal[True]
