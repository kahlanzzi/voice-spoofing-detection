-- PostgreSQL schema 2 of the API store: D63 calibrated probability, policy values and windows
-- (ADR 0016; docs/api_design.md §7). Applied once by AnalysisRepository.create_schema() and
-- recorded in schema_migration. Never edit once merged: a change is a new numbered file.
--
-- Additive and forward-only: ten nullable columns with no default, so existing rows are not
-- rewritten and read back with every D63 value null (mock and legacy results, ADR 0016). The CHECKs
-- pass on those rows. An API older than this file refuses to start on a database that has it; the
-- rollback steps are in docs/setup.md.
--
-- A real result stores all ten values, a mock or legacy result none (analysis_record_d63_all_or_none).
-- windows_json holds the ordered window array of schema version 1 (api/windows_schema.py validates
-- each entry on write); uncertain_band is not stored: the server computes it from threshold and
-- half_width. Probabilities and rates are DOUBLE PRECISION (binary64); JSONB keeps the numbers'
-- decimal text, which reads back to the same binary64 value.

ALTER TABLE analysis_record
    ADD COLUMN spoof_probability      DOUBLE PRECISION CHECK (spoof_probability BETWEEN 0 AND 1),
    ADD COLUMN threshold              DOUBLE PRECISION CHECK (threshold BETWEEN 0 AND 1),
    -- BETWEEN rejects NaN and +/-Infinity (PostgreSQL orders NaN above every number, so >= 0 accepted them); 1 is the fitter's domain (src/tuning/risk_fit.py:29).
    ADD COLUMN half_width             DOUBLE PRECISION CHECK (half_width BETWEEN 0 AND 1),
    ADD COLUMN target_deferral        DOUBLE PRECISION CHECK (target_deferral BETWEEN 0 AND 1),
    ADD COLUMN deferral_on_fit        DOUBLE PRECISION CHECK (deferral_on_fit BETWEEN 0 AND 1),
    ADD COLUMN n_spoof_fit            INTEGER          CHECK (n_spoof_fit > 0),
    ADD COLUMN n_bonafide_fit         INTEGER          CHECK (n_bonafide_fit > 0),
    ADD COLUMN bundle_manifest_sha256 TEXT             CHECK (bundle_manifest_sha256 ~ '^[0-9a-f]{64}$'),
    -- CASE, not AND: jsonb_array_length raises on a non-array, and AND does not promise to skip it.
    ADD COLUMN windows_json           JSONB            CHECK (CASE WHEN windows_json IS NULL THEN true
                                                               WHEN jsonb_typeof(windows_json) = 'array'
                                                               THEN jsonb_array_length(windows_json) BETWEEN 1 AND 30
                                                               ELSE false END),
    ADD COLUMN windows_schema_version SMALLINT         CHECK (windows_schema_version = 1),
    ADD CONSTRAINT analysis_record_d63_all_or_none CHECK (num_nulls(
        spoof_probability, threshold, half_width, target_deferral, deferral_on_fit, n_spoof_fit,
        n_bonafide_fit, bundle_manifest_sha256, windows_json, windows_schema_version) IN (0, 10));
