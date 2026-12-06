"""The analyzer seam (docs/api_design.md §8): the only place the API calls model code.

analyze(path) returns the verdict part of the §11 response; window_p(pcm, sample_rate) returns one live
window's calibrated p, or None if D17 drops it (§4.9); info() returns what GET /api/status reports and the
policy values a live session needs. The API adds request_id and notice. MockAnalyzer is the default (dev,
CI): it never imports torch or src.models. The frozen ModelBundle is served by api/bundle_analyzer.py (config: analyzer).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

MOCK_VERSIONS = {"model_version": "mock", "profile_version": "preprocessing-v1", "policy_version": "risk-v1"}
CHUNK_BYTES = 64 * 1024


@dataclass(frozen=True)
class AnalysisOutcome:
    """The verdict part of the §11 response, plus D63's values (ADR 0016) for a real result.

    The D63 fields are all set by the bundle analyzer and all None for the MockAnalyzer (its results have no
    calibrated probability, ADR 0016). spoof_probability is the unrounded mean of the kept windows' calibrated p;
    the policy values and the hash come from the verified bundle; windows is the ordered window array of
    api/windows_schema.py (schema version 1)."""
    prediction: str
    confidence: float
    risk_level: str
    model_version: str
    profile_version: str
    policy_version: str
    spoof_probability: float | None = None
    threshold: float | None = None
    half_width: float | None = None
    target_deferral: float | None = None
    deferral_on_fit: float | None = None
    n_spoof_fit: int | None = None
    n_bonafide_fit: int | None = None
    bundle_manifest_sha256: str | None = None
    windows: list[dict] | None = None


@dataclass(frozen=True)
class AnalyzerInfo:
    ready: bool
    model_version: str
    profile_version: str
    policy_version: str
    deferral_on_fit: float
    bundle_manifest_sha256: str | None
    mock: bool
    # The deployed policy's values a live session copies into LivePolicy (api/live_protocol.py); None for the mock.
    threshold: float | None = None
    half_width: float | None = None
    target_deferral: float | None = None
    n_spoof_fit: int | None = None
    n_bonafide_fit: int | None = None


class AnalyzerUnavailable(Exception):
    """The analyzer is not loaded or refuses work: 503 analysis_unavailable."""


class NoSpeech(Exception):
    """No complete window of the recording survives the D17 speech filter: 422 no_speech, nothing stored (D63)."""


class Analyzer(Protocol):
    def analyze(self, path: Path) -> AnalysisOutcome: ...

    def window_p(self, pcm: bytes, sample_rate: int) -> float | None: ...

    def info(self) -> AnalyzerInfo: ...


def file_sha256(path: Path) -> bytes:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(CHUNK_BYTES):
            digest.update(chunk)
    return digest.digest()


class MockAnalyzer:
    """Deterministic mock: the SHA-256 of the file bytes picks the outcome, so the same file always
    gives the same result. Outcomes follow risk-v1 shapes: synthetic 1.00 HIGH, uncertain
    0.50-1.00 MEDIUM, authentic 0.73-1.00 LOW."""

    def __init__(self, deferral_on_fit: float):
        self.deferral_on_fit = deferral_on_fit

    def analyze(self, path: Path) -> AnalysisOutcome:
        digest = file_sha256(path)
        u = int.from_bytes(digest[1:3], "big") / 0xFFFF  # in [0, 1]
        verdict = digest[0] % 3
        if verdict == 0:
            prediction, confidence, risk_level = "synthetic", 1.0, "HIGH"
        elif verdict == 1:
            prediction, confidence, risk_level = "uncertain", round(0.50 + 0.50 * u, 2), "MEDIUM"
        else:
            prediction, confidence, risk_level = "authentic", round(0.73 + 0.27 * u, 2), "LOW"
        return AnalysisOutcome(prediction=prediction, confidence=confidence, risk_level=risk_level,
                               **MOCK_VERSIONS)

    def window_p(self, pcm: bytes, sample_rate: int) -> float | None:
        """No mock rule for live windows (L1-R2): the router refuses live under the mock; this is the safety net."""
        raise AnalyzerUnavailable()

    def info(self) -> AnalyzerInfo:
        return AnalyzerInfo(ready=True, deferral_on_fit=self.deferral_on_fit, bundle_manifest_sha256=None,
                            mock=True, **MOCK_VERSIONS)
