-- PostgreSQL schema 3 of the API store: one metadata record per live session (FR-25, D51; docs/api_design.md
-- §4.9, §7). Applied once by AnalysisRepository.create_schema() and recorded in schema_migration. Never edit
-- once merged: a change is a new numbered file.
--
-- Additive and forward-only: one new table; no existing table or row is touched. An API older than this
-- file refuses to start on a database that has it; the rollback steps are in docs/setup.md.
-- One row per session that reached ready, written once at its end. Never stored: audio, window values
-- (UC-12), the client address, the vsd_session cookie or its hash. Times are TEXT, UTC, ISO 8601 with Z, as
-- in schema 1. sample_rate's accepted range is config (live_sample_rate_min/max), so the API enforces it; a
-- CHECK here would need a migration per change.

CREATE TABLE live_session (
    session_id             TEXT             PRIMARY KEY CHECK (session_id ~ '^live_[0-9a-f]{32}$'),
    account_id             INTEGER          NOT NULL REFERENCES account (account_id),
    started_at             TEXT             NOT NULL
                           CHECK (started_at ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$'),
    ended_at               TEXT             NOT NULL
                           CHECK (ended_at ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$'),
    end_reason             TEXT             NOT NULL
                           CHECK (end_reason IN ('stopped', 'disconnected', 'idle_timeout', 'too_long', 'overloaded',
                                                 'unavailable', 'timeout', 'session_expired', 'error')),
    sample_rate            INTEGER          NOT NULL CHECK (sample_rate > 0),
    windows_total          INTEGER          NOT NULL CHECK (windows_total >= 0),
    windows_kept           INTEGER          NOT NULL,
    prediction             TEXT             CHECK (prediction IN ('synthetic', 'uncertain', 'authentic')),
    -- BETWEEN rejects NaN and +/-Infinity, as in 0002.
    spoof_probability      DOUBLE PRECISION CHECK (spoof_probability BETWEEN 0 AND 1),
    confidence             DOUBLE PRECISION CHECK (confidence BETWEEN 0 AND 1),
    risk_level             TEXT             CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
    model_version          TEXT             NOT NULL,
    profile_version        TEXT             NOT NULL,
    policy_version         TEXT             NOT NULL,
    bundle_manifest_sha256 TEXT             CHECK (bundle_manifest_sha256 ~ '^[0-9a-f]{64}$'),
    latency_p50_ms         INTEGER          CHECK (latency_p50_ms >= 0),
    latency_p95_ms         INTEGER          CHECK (latency_p95_ms >= 0),
    latency_max_ms         INTEGER          CHECK (latency_max_ms >= 0),
    is_mock                BOOLEAN          NOT NULL,
    CONSTRAINT live_session_ends_after_start CHECK (ended_at >= started_at),
    CONSTRAINT live_session_kept_within_total CHECK (windows_kept BETWEEN 0 AND windows_total),
    CONSTRAINT live_session_result_all_or_none CHECK (num_nulls(prediction, spoof_probability, confidence,
                                                                risk_level) IN (0, 4)),
    CONSTRAINT live_session_result_after_warmup CHECK ((prediction IS NULL) = (windows_kept < 3)),
    CONSTRAINT live_session_risk_of_prediction CHECK (prediction IS NULL
        OR (prediction, risk_level) IN (('synthetic', 'HIGH'), ('uncertain', 'MEDIUM'), ('authentic', 'LOW'))),
    CONSTRAINT live_session_bundle_unless_mock CHECK ((bundle_manifest_sha256 IS NULL) = is_mock),
    CONSTRAINT live_session_no_mock_result CHECK (prediction IS NULL OR NOT is_mock),
    CONSTRAINT live_session_latency_all_or_none CHECK (num_nulls(latency_p50_ms, latency_p95_ms,
                                                                 latency_max_ms) IN (0, 3)),
    CONSTRAINT live_session_latency_when_answered CHECK ((latency_p50_ms IS NULL) = (windows_total = 0)),
    CONSTRAINT live_session_latency_order CHECK (latency_p50_ms <= latency_p95_ms
                                                 AND latency_p95_ms <= latency_max_ms)
);
