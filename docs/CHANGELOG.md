# Changelog

All notable changes to this project. Newest at the top. Keep entries short and human: one line per
change. Based on [Keep a Changelog](https://keepachangelog.com). Detailed history with evidence is
in `project_log.md`.

Categories: **Added**, **Changed**, **Fixed**, **Removed**.

## [Unreleased]

### Added
- Document the post-deadline DFADD comparison and replay failures separately from accepted results (Entry ??).

### Fixed
- Stage 18 nginx acceptance fixes (N9 and H5); fixed on main, not deployed; production runs v0.3.1 (Entry 365).
- Stage 18 web acceptance fixes (X4, Y2 and R7); fixed on main, not deployed; production runs v0.3.1 (Entry 364).

### Changed
- Align Stage 13, 15 and 16 report status labels with merged reviews (Entry 358).

### Changed
- Record Stage 13 independent D32 acceptance and propose administrative closeout under D74 (Entry 357).

### Added
- Record D76's approvals, CPU preparation tools and unresolved data eligibility (Entry ??, assigned at merge).
- Propose D76, an offline CPU comparison with F5, and number Entries 366–368 (Entry 369).
- Record Khalil's screenshot-supported F1/F3/F4/F5 confirmations; F2 remains N/A (Entry 368).
- Record the four reported paper/PDF academic honesty signatures and require each member’s PR approval (Entry 367).
- Part E: E.0, E.1.1–E.1.6, E.2.1, E.2.7, E.4 and E.5 written from the repository (Entry 366).
- Part E Flagged reviews and Sign-in sections from the built screens, with their evidence limits (Entry 363).
- Record the `v0.3.1` acceptance checklist table and six UI-failure screenshots; correct P3 and F2 and label user-reported manual checks (Entry 362).
- AI usage log, academic honesty statement, proposal PDF, Execution Plan PDF at the freeze and `ruff.toml` for the final submission; 13 unused imports removed (Entry 361).
- Final course deliverables in `docs/final/` (requirement map, final backlog, methodology, UML index, implementation and coverage, refactoring, documentation index, OpenAPI file), the analyst user guide, line coverage in CI, and a refreshed README and docs index (Entry 360).
- Status at the feature freeze, host-log findings, the D70 (4) decision for Donia's uploads and the `v0.3.1` acceptance checklist summary (Entry 359).
- Part E: Analyze/Result, History and Live Check report sections, including local evidence limits (Entry 355).
- P4 report P4.10–P4.11: the D75 values in production on `v0.3.1`, the F11b checks and the limitations shown by the results (Entry 353).
- Stage 16 frozen-F3 FoR cue export and hash-bound H7/D43 analysis, with train-only quartiles, D14 intervals, preserved Colab evidence and report/brief for independent review; no model inference or external data access.

### Fixed
- P4.11: the host started cleanly before both P4 windows; Monday's Windows Update download began after startup and did not cause it (Entry 359).
- Track V report: after Khalil's review, H8 is stated as not established under D74 (V.0, V.5, V.6.2, V.6.4) and the V.6.1 seed-noise inference is qualified (Entry 356).
- Live Check timeline keeps scores and labels visible in narrow desktop panels; browser geometry regression and qualified local manual acceptance evidence added (Entry 351).
- Stage 13 brief applies the three reviewers' D74 corrections: replaces H8 comparisons with the preserved report identity, labels D52/run-preparation history, and retains the pending independent D32 gate.
- nginx (ADR 0020 points 7 and 12): at most 4 uploads buffered at once (the 5th gets 503 with Retry-After); sign-in limited per visitor from the Funnel sidecar's X-Forwarded-For, plus a global backstop; neutral 429 text (Entry 331).
- Live capture test worklet mock declares its asynchronous return type, so the delayed-load regression compiles in a clean TypeScript build (PR #279).
- Live Check uses the shared decision-support verdict wording and D67 verdict icons in its running result and window timeline; server values are unchanged.
- Stage 13 brief: remove the invalid H8 interpretation and distinguish author-confirmed responses from the pending independent D32 reviewer teach-back (Entry 326).

### Added
- Stage 14 v2 H9 FoR result and D32 brief accepted after Donia's results review and independent teach-back on #285; report and status closeout (Entry 349).
- Part E §E.6 records the FoR-only evidence limit, invalid external run, and explicitly informal synthetic-voice observations (Entry 350).
- `docs/releases.md`: the production release record and tag types; PRs merged by their authors listed in one entry; the backup-location departure (ADR 0020 point 6) and the D68 (6) note (Entry 343).
- Stage 15 FoR-only calibration analysis from accepted saved scores: reliability/ECE, frozen-band summaries and aggregate evidence; Donia's content review and independent D32 record linked, revised-head acceptance pending. No external analysis under D74 (Entry 344).
- Stage 14 v2 H9 observation, D32 brief and report draft from committed small evidence; computed H9 awaits results review and teach-back (Entry 341).
- P4 part 1 (uploads) measured on the production host on `v0.2.0`, two windows, no stop; results in the team Drive, committed with the P4 decision (Entry 334).
- Part E §E.3 and the Stage 18 usability closeout record: preparation and four participants [stated by Malak], no usable task or SUS results, D55 (4) unmet, and the 14 Dec all-four no-repeat decision (Entry 337).
- Opt-in loopback-only real-bundle Live Check browser verification with generated microphone input, private disposable credentials, preserved check evidence and explicit remaining acceptance limits.
- P4 part 2 tools: live sessions V1–V6 over `/api/live` (`tools/loadtest/live.py`), the `live_*` values in the host config and `host.py export-live`, with tests against a scripted `/api/live` (Entry 330).
- Report Part E §E.2.2 Overview written from the Overview entries; E.3 Usability writer set to Donia (Entry 329).
- Stage 16 partial FoR error analysis from accepted Stage 11 v1/v2/baseline scores: subgroup, displayed-confidence and deferral counts, accepted H5 source, aggregate evidence and draft brief/report. H7/D43 await F3 metadata; no external analysis or stage closeout (Entries 345–348).
- Stage 18 D67 sign-in layout: desktop introduction and form, narrow-screen brand and form, with the existing D47 session behavior (Entry 328).
- Stage 14 v1 report source links for D46 CPU scoring, the four-person H6 approval and the official CNN claim (Entry 327).
- Stage 14 v2 D73 session evidence: the preserved claim completed once, with small reports, registry and hashes; H9 remains pending results review and D32 teach-back (Entry 324).
- Stage 18 L2 Live Check page and browser microphone client: consent-gated native-rate PCM streaming, strict `/api/live` message validation, server-only verdicts, ordered window timeline, and recoverable stop/error states; host validation and team acceptance remain open.
- Part E report skeleton `docs/report/part-e.md`: E.0–E.6 with the writer of each subsection; P4 stays in `p4.md` (Entry 323).
- P4 report: part 2 measurements (setups A and B, U7 on `v0.3.0`, V1–V6) recorded in P4.3 before part 2 (Entry 322).
- Execution Plan status for week 6 (12 Dec): deploys, P4 dates, D73 and D74, report sections, Open items (Entry 321).
- Decoded-size bound `max_decoded_samples` (D71 (8), proposed): uploads above it get `422 recording_too_large`; published by `GET /api/limits` (Entry 320).
- D73 approved: all four approvals on #253 recorded after merge; the Stage 14 v2 scoring session may follow (Entry 319).
- D74 / ADR 0021 remains Proposed after #259 merged; the approval record and Stage 13 brief distinguish the proposal from an approved disposition. No external result accepted (Entries 316–317).
- Stage 14 v1 report draft: guarded FoR robustness method, H6 result and limits; v2 reserved until accepted scoring (Entry 315).
- Part B report draft (Stages 4–6): leakage-aware FoR split, F2 dataset freeze, F3 preprocessing, hand-over and limitations (Entry 314).
- Stage 18 200% zoom and isolated live-stack review evidence for Overview and Flagged reviews, with generated mock-result limits (Entry 313).
- P4 report: the rule for each value the P4 decision sets, from Iheb's brief, recorded in P4.4 before part 1, with six readings dated 9 Dec (Entry 318).
- Decision D73 proposed: score the existing Stage 14 v2 claim (8 Dec, `ddd491a5…`, never scored) once, in a second session at `56e041e`, with three replacement cells; evidence in `docs/audit_evidence/stage14_v2_resume/` (Entry 310).
- Decisions D71 (production host on Khalil's PC, ADR 0020) and D72 (usability test without the live task) approved by all four; approvals recorded after merge (Entry 309).
- Stage 13 incident vote status: three written invalid/no-rerun dispositions, Khalil's report of Iheb's verbal answer, and a proposed invalid disposition pending the all-four decision (Entry 311).
- Report section `docs/report/p4.md`: the P4 method (P4.0–P4.6), written before any measurement (Entry 305).

### Changed
- P4 decision D75: `analysis_timeout_s` 10, `analysis_retry_after_s` 5 (nginx `Retry-After` 5), `analysis_worker_start_timeout_s` 40 (healthcheck start period 70 s), `live_sessions_max` 3; K, tmpfs, Q1 bound and live limits confirmed; evidence in `docs/audit_evidence/p4/` (Entries 335–336).
- Stage 13 brief and status now record approved D74 and Khalil's confirmed D32 responses with the assistant-drafted wording disclosed; no external result is accepted (Entry 339).

### Fixed
- Part B distinguishes 90 converted FoR clips from 180 feature comparisons and cites the Stage 1 audit for class totals (Entry 325).
- Stage 13 brief separates intended procedure and incident facts from authorization to analyze preserved scores; its D32 answer reflects the proposed no-analysis disposition (Entry 317).
- P4 part 1 not run on Tue 8 Dec because the Mon 7 `v0.2.0` deploy did not start; recorded from the operators' written answers (Entry 304).
- Decision D72 proposed: usability test Fri 11 – Sun 13 Dec without the live task (amends D55 (4) and D69 (3)) (Entry 302); #242 merged before its approvals, (2) amended in the record PR (Entry 303).
- UML alignment: no staging (D70), extension marked future work (D69), built live protocol (L1), and F5 CRNN detector (D48); four PlantUML sources and SVGs updated (Entry 301).
- Stage 14 v2 exact-commit approval record with four verified PR #239 comment links (Entry 300); official run still requires an open registry window.
- Stage 14 v2 check-mode timing at `56e041e` (val-A, 573.2 s for nine conditions; not the session length) and the all-four approval procedure for the official run (Entry 299).
- WebSocket `/api/live` (L1): handshake checks before accept (Origin, session), live protocol core, windows scored one at a time in the analysis pool, every §4.9 error and close code, idle and stream-time limits, `final`, and one `live_session` record per session (schema 0003, rollback in `docs/setup.md`) (Entry 296).
- nginx `location = /api/live` with HTTP/1.1, constant upgrade headers and the forwarded headers still blanked; e2e test of the live socket from the page under the CSP (Entry 296).
- Track V report section `docs/report/track-v.md`: V.0 introduction, V.1 augmentation and set S, V.2 candidates, V.3 training and selection, V.4 risk-v2 and the v2 FoR test, V.5 F5, V.6 discussion (Entry 295).
- Flagged reviews queue at `/reviews`: pending/reviewed synthetic and uncertain results, URL filters and paging, and request-ID details using the existing note editor (Entry 297).
- Part C draft completed: C.5 Stage 11 FoR test run, C.6 Stage 12 F4 freeze and hand-over, C.7 discussion and limitations (Entry 293).
- Overview review answers recorded (deviations, stale banner, time-zone note accepted); manual keyboard/screen-reader pass still open (Entry 292).
- Stage 14 v2 check-mode Colab notebook and read-only stored-score H9 comparison; observed T4 timing and exact-commit approvals remain pending.
- Stage 13 procedure approvals for identical checklist content are recorded on PR #233; the same-revision interpretation and D73 numbering remain unresolved. No session or run is authorized (Entry 306).
- Report folder `docs/report/` (writing rules) and Part C draft `part-c.md`: outline, C.0 introduction, C.1 Stage 7, C.2 Stage 8, C.3 Stage 9, C.4 Stage 10 (Entry 290).
- Track V brief `docs/stages/trackV-model-v2.md` (V1–V5: augmentation, candidates, selection, risk-v2, F5) for the Stage 19 report; index row added (Entry 289).
- S9 Overview on the D67 layout: two `GET /api/stats` periods, stat cards, 14-day activity chart, Needs review linked to filtered History, "Cannot decide" rate against the deferral rate on validation data, verdict distribution, and the open time-zone decision; unit and e2e tests with axe (Entry 287).
- L1 groundwork: `websockets==17.4` pinned, and the seven `live_*` config keys of api_design §9 loaded and validated (min ≤ max, even message cap of at least 2 bytes); no endpoint yet (Entry 283).

### Fixed
- An upload with NaN or infinite samples gets `422 corrupt_audio` at intake instead of reaching the analyzer (Entry 320).
- nginx now serves the four bundled web fonts from `/fonts/` with security headers; missing font paths remain 404 (Entry 313).
- Flagged reviews filters keep keyboard focus on Apply and Clear through URL navigation; 390 px and keyboard review recorded for Overview and Flagged reviews, with spoken screen-reader review still open (Entry 308).
- Stage 14 v2 test modules now use the existing Torch import guard, so local suites without Torch skip those modules while required CI tests fail if Torch is missing (Entry 298).
- The browser-test wrapper starts Playwright through pinned Node on Windows and Unix, preserving the secret scan and nginx sign-in budget (Entry 281).

### Added
- L1 consumer-review follow-up: source-pinned short-Stop, mock-envelope and message-ordering findings for Iheb, with L1/L2 integration checks (Entry 284; owner responses pending).
- D67 Enterprise Analyze, Result and History screens: filename privacy, returned D63 policy/windows, saved-result notes, URL filters and paging with Back restoration (Entry 280).
- History API `note=missing|present` filter (D67), with note-filtered totals/counts and a matching TypeScript query type; no schema migration or new screen controls.

### Changed
- Design docs and `AGENTS.md` name the D67 Enterprise preview and HANDOFF-v3 as the UI build source; the analyst prototype and HANDOFF-v2 are marked as history (Entry 279).

### Changed
- P4 load-test README: part 1 on F5 only (check the header's bundle), export only until a backup and restore is tested (Entry 275).

### Changed
- Stage 14 v1 brief accepted after Donia's D32 teach-back; v1 closed, Stage 14 open for v2 (Entry 274).

### Fixed
- Stage 13 config validation checks path keys in a fixed order, so the placeholder-template test no longer depends on the hash seed (Entry 271).

### Changed
- Execution Plan v3.0 status updated to 5 Dec: Track V and the Stage 14 v1 run done; Stage 13, Stage 14 v2, the `v0.2.0` deploy and P4 part 1 on F5 only are the W5 gates (Entry 270).
- Stage 13 operator review checklist and current-T4-session D58 evidence fields in the run template (Entry 264).
- Stage 14 v1 check-mode timing (595.5 s two-lifecycle estimate) and the all-four approval procedure recorded (Entry 263).
- F5 swap (D66, D69 (6)): the API's bundle analyzer serves `crnn` (F5) next to `cnn` (F4), the configs and the `vsd-real` stack pin F5 (`bundle-v2`, `64d7464e…8ba484`; F4 is the config-only rollback), production mounts the external `vsd-bundle` volume read-only, and CI's image check scores a synthetic `crnn` bundle; `configs/api.yaml` stays `analyzer: mock` (Entry 261).
- Current docs give the pinned Colab runtime (2026.10, Python 3.13.16 on the T4, D58 (1)) instead of 3.13.15, name the renamed F5 test, and note D70 (6) on D69's "staging" (Entry 258).
- Stage 13 status records the merged D48 guard and passing full Linux CI suite (PR #200; Stage 13 Entry 254, clarified in Entry 257).
- Stage 13 brief and config template now reflect the merged D48 guard and required F5 inputs; actual-run gates remain open (Entry 259).

### Added
- Stage 14 v2 guarded claim/score runner draft: exact-commit approval, once-only registry claim, two CPU passes and nine-condition evidence; no official run performed (Entry 288; Entry 287 reserved in Overview PR #228).
- L1 consumer-review draft with answers to API design questions A–C, short-Stop/mock-event clarifications and implementation checks (Entry 273; pending human review).
- Donia's in-person Stage 14 v1 results review is recorded; the D32 teach-back remains the closure gate (Entry 269).
- Stage 14 v2 read-only preflight binds F5 and the completed v2 Stage 11 bundle-seed clean scores before any v2 claim or test-audio access (Entry 267).
- Stage 13 read-only operator preflight checks the pinned checkout and config, frozen inputs, D58 evidence and proposed paths without creating a claim (Entry 268).
- Stage 14 v1 official FoR robustness evidence, draft results and stage brief for team review (Entry 265); both model sets completed once, with small reports and the append-only registry update. Per-clip scores remain on Drive.
- Donia's independent D52 evidence check script and review: accepted as descriptive val-B evidence with limitations (Entry 260).
- P4 load test part 1 tools (Entry 255; D53 (3), D69 (5), Iheb's brief of 30 Nov): `tools/loadtest/` client (`python -m tools.loadtest preflight|u1|u2|u3|u7|summarize|audio`) and host script (`tools/loadtest/host.py config|sample|u5|u7|export-purge`, standard library only), seeded synthetic audio kept whole by D17's filter, api/nginx/edge labels for every refusal, `tests/loadtest/` (38 tests, no network), README; no run, no decision.
- v2 Stage 11 closed (D32, PR #199; Stage 11 Entry 254, clarified in Entry 257): §9 of `docs/stages/stage11-for-test.md` accepted after the teach-back (Khalil, Iheb and Malak, face to face, 2026-12-01; no corrections); `AGENTS.md` roadmap: Track V done; Execution Plan v3.0 V4 done.
- v2 Stage 11 brief, §9 of `docs/stages/stage11-for-test.md` (D32, Entry 253, PR #198): the v2 model set's one FoR test run (D48 (5)–(7), D57 option A, D45, D49), evidence with sources, limitations, 10 teach-back questions and a verification snippet; docs only.
- Stage 13 F5 hand-off verification: Khalil's Drive copy passed both the F5 verifier and `external_run.verify_f5_artifacts` at clean main `b52f292`; D58 and run authorization remain open (Entry 250).
- D63 in the API: the real analyzer scores every complete 2 s window (D17 filter, calibrated once per kept window, file verdict on the unrounded mean); responses and storage carry `spoof_probability`, the policy values and provenance, and the ordered windows (`AnalysisDetail`; History `AnalysisSummary`); no kept window, including any recording shorter than 2 s, is `422 no_speech` with nothing stored; schema 0002 (forward-only, rollback in `docs/setup.md`) (Entry 256).
- F5 (ModelBundle v2, `bundle-v2`, manifest `64d7464e…8ba484`): built with `python -m src.bundle.f5 build` from clean `main` `c022bc8`, Drive copy verified; `docs/audit_evidence/v2_bundle/` (manifest, F5 record, README), D66 (approved, PR #195) and `tests/bundle/test_f5_evidence.py` pinning the real values (Entry 249).
- v2 Stage 11 official run on the FoR test split (run `2f296c29…`, model v2 set crnn seeds 0–2): registry byte copy (4 lines), `docs/audit_evidence/stage11_v2_run/` and `docs/results/stage11_v2_for_test.md` (byte copies of Drive, section 17 hashes); reported whatever the outcome, no hypothesis (Entry 248).
- Production host, repo side (D70 (2), D71 (2), (3), (5)): GHCR publish job in CI (full-SHA tags, after `checks`, `web`, `e2e`), `release.yml` (tag `vX.Y.Z` → Environment `production`, retag only), `docker-compose.prod.yml` (GHCR images, no host port, Tailscale sidecar, named volumes only) and `deploy/tailscale/serve.json`; no SSH deploy yet (Entry 243).
- Track V V4 risk-v2 evidence in `docs/audit_evidence/v2_risk/`: run, policy and diagnostics reports and the export manifest (byte copies of Drive, section 13 hashes); policy of `crnn` seed 1 fitted on val-B, Protocol §6 unchanged (validation only) (Entry 245).
- The D67 Enterprise B1 shell prepares the 232 px rail, breadcrumb, responsive drawer and
  self-hosted Public Sans / IBM Plex Mono in the built web app; screen and visual review gates
  remain open (Entry 246).
- Track V V3 search evidence in `docs/audit_evidence/v2_search/`: search, selection, run and rehearsal reports (byte copies of Drive, section 16 hashes); winner `crnn`, bundle seed 1 (validation only, D49) (Entry 240).
- The `/api/live` WebSocket contract in `docs/api_design.md` §4.9, with companion rows in §3, §6, §7, §9 and review questions in §10; waiting for Khalil's review (Entry 236, PR #181).
- HANDOFF-v3 specifies the D67 Enterprise shell, Phase 1 and Phase 2 screens, current versus
  approved API data, D52 live behavior and implementation review gates (Entry 239).
- Stage 13 approved-Drive pre-run audit records the exact target paths, folder IDs and 259-byte
  probe hash (Entry 235); PR #183 subsequently records Viewer sharing and a fresh CPU-runtime
  read-back, while the separate D58 T4 and run-authorization gates remain open (Entry 236).
- The D67 Enterprise design preview now uses local fonts, request IDs, API-shaped policy fixtures,
  local time labels and the D69 account cut line; the original approved visual remains unchanged
  (Entry 234).
- A work-in-progress D67 copy of the VoiceCheck Enterprise prototype preserves the original layout
  while correcting the decision board and D52 live aggregation (Entry 233).
- D52 descriptive val-B evidence note with preserved hashes, checkpoint results, runtime discrepancy and pending-review status.
- D52 report export command preserves runtime details and prints an exact-byte SHA-256; existing outputs are refused.
- D52 frozen-bundle scoring integration verifies val-B membership and sample hashes,
  applies D17 filtering and one calibration, and retains per-slot provenance.
- D52 descriptive report helper validates call membership and reports reached counts,
  deferrals and checkpoint metrics from supplied calibrated probabilities.
- Stage 13 D52 metadata-only call-plan exporter: verified F2 val-B membership,
  explicit leftovers, provenance and SHA-256 output; existing files are not overwritten.

### Fixed
- Stage 14's read-only preflight now forwards the Stage 11 run report path to its clean-score verifier; a regression test covers the CLI argument path (Entry 262).
- Stage 13's current D48 model-set gate now requires verified F5 even after the cutoff, because F5 froze on time; regression coverage checks both sides of the cutoff (Entry 251).
- `docker-compose.prod.yml` documents the base file's read-only db init folder as the one bind mount of the prod stack (read only on first setup), and a test pins it as the only one (Entry 244).
- Notebooks 09 and 10 section 7 set up PostgreSQL 18 and the pinned AASIST reference in Colab so the full suite runs with 0 skips (D46 (2) unchanged), and the f5 evidence test no longer skips (Entry 241).
- The V1c training-half resource cache writes its oversized packed RIR member with ZIP64, while
  every other deterministic NPZ writer keeps its existing byte format (Entry 211).

### Changed
- Stage 13's run template and operator brief now explicitly require the verified F5 bundle and record, matching the selected D48 model-set guard (Entry 252).
- D71 (proposed) rewritten for Khalil's PC in fixed windows; the 30 Nov Funnel test recorded in ADR 0020 (Entry 242).
- Stage 13 approved-target sharing and fresh CPU Colab read-back passed; the brief distinguishes
  these from the still-open D58 T4 and run-authorization gates (Entry 236, PR #183; Entry 238).
- Execution Plan v3.0 status updated for D69 and D70 (Markdown only; Entry 224).
- D70 approved (PR #171, 26 Nov): staging removed (two environments, dev and production; the professor's staging
  request withdrawn in writing, 25 Nov); docs only (Entry 223).
- D67 and D68 approved (in person, 25 Nov); approval recorded after merge of PR #167 (Entry 220); docs only.
- Stage 14 H6 now uses the forced-binary REAL false-synthetic rate at the frozen F4 threshold;
  three-way synthetic/uncertain rates are descriptive. Official claims require an exact-commit,
  all-four approval record, while notebook 11 check mode extracts only val-A and times one condition
  before the attended official session (Entry 216).
- D64 re-freezes the complete 6,650-row selection recipe on the reviewed Colab 2026.10 Tesla T4
  runtime: exactly the 1,330 reverberation waveform hashes changed, all other row fields are
  identical, and the old/new recipes, reports and row-level comparison are retained (Entry 205).

### Added
- D69 approved (PR #170, 26 Nov; Entry 222; amends D68's cut line and order, D67's usability-test date rule and the P4 card; D51 (c) not built): delivery scope for 23 Dec; docs only.

- Draft Stage 13 brief explaining claim-before-scoring order, frozen inputs, reporting conventions and outstanding execution gates; no external run performed.
- D67 and D68 proposed (Entry 219; D67 amends D65, D68 amends D47): VoiceCheck Enterprise as the D55 design (ADR 0018), and analyst identity, roles and member management (ADR 0019); docs only.
- A standalone VoiceCheck Enterprise UI candidate and comparison with the approved D65 direction,
  for Iheb and team review; no application or API behavior changes (Entry 218).
- The API can serve the frozen F4 bundle (D48 (1), D59, D60): manifest pin checked in every worker at start, CPU torch in the image, read-only mount; mock stays the default and a store never mixes mock and real rows (Track P, PR P1, Entry 217).
- Analyses run in a bounded pool of K spawned worker processes (D53 (2)): a full pool answers `503 analysis_unavailable` with `Retry-After`, a timed-out analysis is killed and its worker replaced, and the api tmpfs follows K (`x-vsd-concurrent-uploads` removed; K and Retry-After are mock, not measured values until the P4 load test; the start timeout is a mock value until P1) (Track P, PR P2b, Entry 214).
- Official Track V V1c build evidence: the D64-pinned five-condition selection set S and the
  training-half resource cache were built and verified on Colab 2026.10 with a Tesla T4; the cache
  contains 465 noise and 30,162 RIR resources with no all-zero entries, while generated NPZ files
  remain on Drive (Entry 215).
- Stage 14 v1 preparation: strict nine-condition robustness config, deterministic degradation core,
  exact completed-Stage-11 clean-score gate, paired D14-group bootstrap endpoints, and separate
  fail-closed claim/score lifecycles for `baseline-v1` and the frozen F4 bundle seed; synthetic tests
  only; notebook 11 defaults to read-only preflight and gates the two official lifecycles behind an
  explicit mode, with team review and official FoR access still pending (Entries 212–213).
- Notebook 09, the v2 Stage 11 run (Track V, PR V6, Entry 210; Execution Plan v3.0 §9 V6; D48 (7), D46, D57, D64): `notebooks/09_stage11_v2_for_test.ipynb` runs the separate v2 `stage11_test` claim through `src.evaluation.stage11_v2_run` and `src.evaluation.stage11_v2_report` in notebook 06's order (dry run by default; official: rehearse → claim → flush/remount → score → report → export → results view), from one exact commit on T4 2026.10 with `require_versions` in a fresh process; winner, input kind and bundle seed from `v2_risk_run.bundle_checkpoint` on the committed search evidence; log-Mel caches for `cnn-aug`/`crnn` only, none and no `--cache-*` for `aasist`; no MFCC, D58 reference or baseline; read-only registry pre-check against the committed registry before the rehearsal; outputs under `processed/metadata/stage11_v2/` (v1's `stage11/run/` untouched). Static test `tests/governance/test_notebook_09_stage11_v2.py`; "Notebook 09" in `docs/stage11_run.md`. No code, config or evidence change; not yet run.
- Notebook 10, the risk-v2 run (Track V, PR V7, Entry 209; Execution Plan v3.0 §9 V4; Protocol §6 unchanged, D45, D49): `notebooks/10_trackV_risk_v2.ipynb` runs `python -m src.tuning.v2_risk_run` once from one fixed commit in notebook 05's order: winner and bundle seed from `v2_risk_run.bundle_checkpoint` on the committed search evidence, T4 runtime 2026.10 (Python 3.13.16, torch 2.11.0+cu130, `require_versions` in a fresh process; scoring on CPU), val-B log-Mel cache for `cnn-aug`/`crnn` only (built twice, equal to the Stage 10 val-B hash), `--cache-dir` or `--root` (`aasist`), exclusive export to `checkpoints/risk/risk-v2/` and `processed/metadata/v2_risk/` with re-hash after remount; static test `tests/governance/test_notebook_10_risk_v2.py`; "Notebook 10" in `docs/v2_training.md`. No code, config or evidence change; not yet run.
- v2 search CLI, T4 rehearsal and notebook 08 (Track V, PR V2b-4, Entry 208; Execution Plan v3.0 §9 V3): `python -m src.tuning.v2_search search|rehearse` (`run_search` unchanged), `load_v2_resources` (V1c resource cache bound to the committed V1b inventories and archive pins), the raw-cache pin to the V2b-3 evidence, `src/tuning/v2_rehearsal.py` (clean check, epoch timing, crnn twice, forced resume, cut line; never a search folder), and `notebooks/08_trackV_v2_search.ipynb`, which builds or verifies every search input (Stage 8 log-Mel, S and the resource cache with the V1c builders) on one fixed commit and runs the rehearsal and the search; Drive layout (Track V) in `docs/v2_training.md`.
- V2b-3 evidence: `docs/audit_evidence/v2b3_raw_train_cache/` (`train_raw.json`, `n_all_zero_clips = 0`; D62 recorded as not used).
- D64 V1c recipe re-freeze tooling: exact requirements-version guards and a fail-closed old/new
  comparison that preserves both recipes and reports every changed waveform hash (Entry 201).
- Track V V1c implementation: pure frozen selection-recipe functions, a hash-verifying selection-set builder, a deterministic training-half MUSAN/RIRS resource cache, exact V1b condition names and once-per-instance successful FFmpeg pin verification; synthetic/full-suite validation is complete, while the real Colab T4 materialization and cache evidence remain pending (Entry 185).
- SRS v4.1 owner-review draft as a synchronized Markdown/PDF pair: carries v4.0 forward, incorporates approved D63 probability/policy/window and no-speech requirements plus D65 Direction D, and leaves v4.0 current until all-four approval.
- F3 waveform val-B source for an `aasist` risk-v2 fit, code only (Track V, PR V4c, Entry 199; Execution Plan v3.0 §9 V4, built ahead of selection by Donia's schedule choice): `src/tuning/v2_val_b_source.py` reads exactly the F2 val-B rows through `stage11_v2_run`'s own in-memory input pass (two passes, equal hashes, never cached); `v2_risk_run` CLI gains `--root` (required for `aasist`, refused for `cnn-aug`/`crnn`) and `--cache-dir` becomes log-Mel only, the winner read from the evidence first. Synthetic tests incl. risk-v2 for an `aasist` fake through to a passing v2 Stage 11 rehearsal. `run`, `stage11_v2_run.py`, `fit_risk_policy`, `ALLOWED` unchanged.
- v2 Stage 11 metrics report, code only (Track V, PR V6a, Entry 197; Protocol §7 addendum, D48 (7), D57): `src/evaluation/stage11_v2_report.py` (`python -m src.evaluation.stage11_v2_report`) computes the v2 model set's metrics from the stored `stage11_v2_run score` files only; D57 applied to the v2 set as written with no hypothesis (Donia, option A: `hypotheses` null with a note pointing to H8/H9); integrity checks bind the run to the v2 search and risk-v2 evidence before any metric; reuses `stage11_report.py`'s model-independent helpers by import; torch-free. Synthetic tests incl. the v2 runner's own `crnn` / `aasist` output. `stage11_report.py`, `stage11_v2_run.py`, `clip_scores.py`, `metrics.py`, `bootstrap.py` unchanged; the real report is notebook 09.
- F5 build and verify tool, code only (Track V, PR V5b, Entry 192; D48 (4), (7), D59 (7)): `src/bundle/f5.py` (`python -m src.bundle.f5 {build,verify}`), the v2 counterpart of `f4.py` reusing its helpers by import; expected values from `docs/audit_evidence/v2_search/`, `v2_risk/`, `stage11_v2_run/run_report.json` and `run_registry.jsonl` (a completed v2 `stage11_test` record is required), checkpoint folder by combined hash and `checkpoint.json` metadata, `load_bundle_model` v2 dispatch checked, `f5_record.json` and manifest copy beside the bundle; synthetic tests from the real writers for `crnn` and `aasist`, incl. the `verify_f5_artifacts` hand-over. No real build; `f4.py`, `bundle.py`, `model_loader.py`, `external_run.py` unchanged.
- D65 approved (Part E, Entry 191 and Entry 193, PR #143; refines D55 (1)): UI direction D (A+B mix), design source docs/design/prototype-d55-direction-d.html (sha256 7cb2e4ae…) and HANDOFF-v2.md; docs only.
- Stage 11 runner for the v2 model set, code only (Track V, PR V4b, Entry 190; D48 (7), Protocol §7 addendum): `src/evaluation/stage11_v2_run.py` (`rehearse` / `claim` / `score`) for the winner's three seeds `<winner>-v2-seed<k>`, reusing the v1 runner's helpers by import; evidence from `docs/audit_evidence/v2_search/` and `docs/audit_evidence/v2_risk/`; log-Mel or F3-waveform reproduction gate; registry rule (exactly the v1 pair before the claim, no v2 record); CPU scoring through `v2_risk_run`; rehearsal with exact M per seed and risk-v2 val-B bytes. `clip_scores.py` gains roles `v2_bundle_seed` / `v2_other_seed` additively; `ALLOWED` in the FoR test guard gains this one file (access-rule change); the guard gains an import rule for the v1 split constant. Synthetic tests; no real run. `stage11_run.py`, `stage11_report.py`, `run_registry.py`, `v2_risk_run.py`, `v2_search.py` unchanged.
- Model v2 risk-policy run, code only (Track V, PR V4a, Entry 188; Protocol §6 unchanged, D45, D49): `src/tuning/v2_risk_run.py` reads the winner and bundle seed from the committed `docs/audit_evidence/v2_search/` reports, verifies the checkpoint hash, architecture, seed and provenance (profile, F2, S), reproduces M exactly on CPU with `train_v2`'s functions, scores clean val-B (Stage 8 log-Mel cache for `cnn-aug`/`crnn`; injected F3 waveform source for `aasist`, refused without one) and fits with `fit_risk_policy`; Stage 10 output files. Synthetic tests; no real run. `risk_run.py`, `src/risk/`, `train_v2.py`, `v2_search.py`, `configs/` unchanged.
- D64 approved (Track V, Entry 189, PR #140): re-freeze the V1b selection-set recipe under the declared environment (SciPy 1.18.1 pin; the frozen recipe was generated with Colab's preinstalled 1.16.3), whole recipe regenerated once on T4 2026.10, only hashes may change, library-pin guard in the builders; docs only; the recipe itself is regenerated in a later PR.
- F5 model loader (Track V, PR V5a, Entry 186; D59 (7), D61 (6)): `load_bundle_model` dispatches on `checkpoint.json` — v1 (no `architecture`) loads exactly as for F4, v2 (`cnn-aug`, `crnn`, `aasist`) through `load_v2_checkpoint` against the manifest anchor, with architecture, CPU/eval and mean/std checks; `BundleModel` gains `architecture` (`"cnn"` for v1), `mean`/`std` `None` for aasist only. Synthetic tests incl. the hand-over to the Stage 13 runner (`verify_f5_artifacts` + scorer for each architecture). `bundle.py`, checkpoints, `f4.py`, `external_run.py`, `configs/` unchanged.
- Per-epoch resume within a model v2 run (Track V, PR V2b-R, Entry 184; Execution Plan v3.0 §9 V3): `train_v2` writes the full state after every epoch to `<run>.partial/resume/` (safetensors + strict JSON, atomic, no pickle) and continues from it; `v2_search` keeps `.partial` on failure, resumes a valid state, removes one without a state and refuses (keeps) an invalid one; W&B re-opens the same run. CPU tests: 3 epochs straight = 2 + crash + resume for all three candidates and `num_workers=2`; a Colab disconnect costs at most the current epoch. No change to training, selection, early stopping, schedule or seeds.
- Track V V1b corpus and tool pins: audited MUSAN/RIRS_NOISES inventories and licences, deterministic 50/50 by-file halves, pinned FFmpeg 6.1.1-3ubuntu5, the 6,650-row val-A selection-set recipe and validation evidence; PR #131 CI compatibility follow-up recorded in Entry 180.
- Stage 12 closed: brief `docs/stages/stage12-bundle-freeze.md` accepted after the D32 teach-back (2026-11-15) and the verified F4 hand-over (Iheb and Khalil: `F4 verify OK`, `edf4a205…`, 2026-11-15) (Entry 174); docs only.
- D49 batch sizes from the Colab T4 benchmark (Track V, PR V2b-2, Entry 173): `configs/v2_candidates.yaml` `cnn-aug` 256, `crnn` 256, `aasist` 32; evidence `docs/audit_evidence/v2b2_benchmark/` (two GPU runs with identical peaks, unpinned CPU throughput for planning, Colab cells, README with hashes); torch-free drift guard `tests/training/test_v2_batch_size_evidence.py`; null-refusal tests use null copies; no code change.
- Model v2 training code (Track V, PR V2b-1, Entry 172): raw FoR train waveform cache, set S format with writer and strict loader (contract for V1b), per-item seed rule and worker-independent dataset, `train_v2` with early stopping on M, v2 W&B allow-list logger, resumable `v2_search` (selection, seeds, reports), D49 batch-size benchmark with CPU throughput; `docs/v2_training.md`; synthetic tests only, no data access, batch sizes still null.
- Stage 11 report Limitations: byte-exact `p` re-derivation reproduces only on the run's platform (69 of 2,658 `p` differ by ≤ 1 ulp on local Windows, no decision change); docs only (Entry 171).
- Model v2 candidates (Track V, PR V2a, Entry 170): `crnn` and `aasist` (ported from `clovaai/aasist` `a04c986`, MIT, credited; `licenses/AASIST-LICENSE`) models, v2 safetensors checkpoint with the D59 layout and hash rule (`cnn_checkpoint` unchanged), `configs/v2_candidates.yaml` with strict loader (batch sizes null until the D49 benchmark), per-step cosine schedule; `docs/v2_candidates.md`; D61 approved (PR #127); no training.
- Track V V1a train-only waveform augmentation (D50/D56): strict configuration, deterministic five-family pipeline, independent RawBoost algorithm 1 with pinned-reference parity, guarded codec backend, corpus audit/split tooling and synthetic tests; MUSAN/RIRS and ffmpeg pins remain for V1b.
- F4 built and verified (Stage 12, Entry 168): `bundle-v1`, manifest SHA-256 `edf4a205…40efc`, from `ea5544a`; evidence `docs/audit_evidence/stage12_bundle/` (manifest, F4 record, README); Drive copy verified; D60 (F4 freeze) approved (PR #125).
- Stage 12 F4 build/verify tool `src/bundle/f4.py` (`python -m src.bundle.f4 {build,verify}`): expected values read from the committed Stage 6/7/8/10 evidence and cross-checked, clean-tree provenance, checkpoint checked per file, `load_bundle_model` verification, `f4_record.json` and manifest copy beside the bundle; runs locally, no scoring; synthetic tests and a torch-free real-evidence test; no real build yet (Entry 167).
- D59 (approved, PR #123): ModelBundle layout for the two-file checkpoint (`checkpoint/` with `checkpoint.json` + `weights.safetensors`, manifest schema 2 with the combined D42 `checkpoint_sha256`); `load_bundle` cross-checks profile and checkpoint, new `load_bundle_model` loads the CNN from the verified bytes, `parse_profile` split out of `load_profile`; synthetic tests only (Entry 166).
- SDD v2.0 Markdown/PDF pair and reference-version index: distinguishes the implemented React/FastAPI mock MVP from the approved target architecture for model inference, live analysis, bounded process-pool capacity, PostgreSQL, environments and extension security; the v1 PDF remains unchanged history.
- SRS v4.0 Markdown/PDF pair and reference-version index: preserves v3 identifiers, incorporates approved D47-D57 for identity, model v2, live analysis, reporting, infrastructure and delivery, and marks unimplemented work honestly; the v3 PDF remains unchanged history.
- Stage 11 closed (D32, Entry 163): brief accepted after the teach-back (Khalil, Iheb and Malak, face to face, 2026-11-10; no corrections); `AGENTS.md` roadmap: Stage 11 done, Stage 12 current.
- Stage 11 brief `docs/stages/stage11-for-test.md` (D32, Entry 162): what the one FoR test run did, the decisions it rests on (D31, D41, D45, D46, D57, D58, D29), the evidence with sources, limitations (in-domain ceiling, asymmetric deferral, untested shortcuts), 10 teach-back questions and a verification snippet; draft, docs only.
- Stage 11 official run evidence (Entry 161): byte copies of the run registry (`docs/audit_evidence/run_registry.jsonl`, 2 lines), the claim, score, environment, rehearsal, dry-run and export files (`docs/audit_evidence/stage11_run/`, with README and `-text` attributes) and the metrics report at `docs/results/stage11_for_test.md` (H1 and H5 not supported); per-clip files stay on Drive; no code change.
- Stage 11 notebook 06 (PR C) `notebooks/06_stage11_for_test.ipynb`: the D46 order on a Colab T4 runtime (CPU scoring) in two modes, `dry_run` (rehearsal on val-A/val-B, export, stop) and `official` (claim, Drive flush and remount with the claim verified on Drive, score, report, export, then the results view); static test `tests/governance/test_notebook_06_stage11.py`; not run, no FoR test access. D58: copies the CPU-runtime MFCC reference from Drive and passes `--mfcc-reference` to `rehearse`, `claim` and `score` (its SHA-256 in the manifests); asserts Colab runtime 2026.10 (Python 3.13.16, torch 2.11.0+cu130).
- D58 (proposed): processor-bound MFCC reproduction gate for Stage 11 (amends D46 (1), (4)); the runner takes `--mfcc-reference` (CPU-runtime rebuild equal to Stage 7), keeps the exact log-Mel gate, checks the T4 val-A MFCC within `rtol=1e-5, atol=1e-6` and, in the rehearsal, identical `baseline-v1` decisions on val-A and val-B; synthetic tests only, no FoR test access.
- D56 approved (PR #116): replace D50 RawBoost algorithm 3 with paper-defined algorithm 1 to preserve H9's unseen additive-Gaussian family, pin its reference parameters and parity source, and clarify uniform sampling over the seven codec options; documentation only, no data or augmentation code.
- Stage 11 metrics report (PR B) `src/evaluation/stage11_report.py`: integrity checks on the stored run files, then D4 metrics per model and subgroup, group-clustered CIs, H1, H5 and seed rows from the stored per-clip files only (JSON + Markdown); D57 (proposed) fixes the reporting conventions before any test result; design note `docs/stage11_report.md`; synthetic tests only, no FoR test access.
- Execution Plan v3.0 (`docs/reference/Execution_Plan_v3.0.md` and `.pdf`): tracks R, V, L and P with owners, dated six-week timeline, critical path to the 4 December cut-off and cut line (D48–D55); AGENTS.md points to it.
- Stage 11 runner (D46 implementation, PR A) `src/evaluation/stage11_run.py`: two-phase official run (`claim` / `score` with a once-only marker), val-A/val-B rehearsal as the D46 dry run, MFCC npz-bytes test, guard `ALLOWED` = the runner; design note `docs/stage11_run.md`; synthetic tests only, no FoR test access.
- D46 approved (PR #67): Stage 11 run procedure; `evaluation_harness.md` "Run registry" now names the live registry on Drive and the committed copy as evidence (D46 (6)).
- D46 (proposed): Stage 11 run procedure: T4 runtime with CPU scoring, environment gate and record, val-A log-Mel/MFCC reproduction gate, durable registry claim on Drive before the first test read, test features in memory only (computed twice), pre-declared rerun rule; no FoR test accessed.
- D48–D55, ADRs 0012–0015 and H8–H9 approved (PR #111); AGENTS.md hard rules 1 and 3 and the roadmap updated; Protocol addendum for model v2, the joint external run and F5 (v1 rules unchanged).
- Proposed decisions D48–D55 with ADRs 0012–0015 and hypotheses H8–H9: model v2 track and one joint external run, v2 candidates and augmentation, live analysis, inference infrastructure, staging/production environments and the interface redesign (docs only; awaiting approval).
- Stage 18: README section "MVP: install and run", tested from a fresh clone: key, start, first account, mock labelling, what is not in the MVP, clean database, tests and troubleshooting.
- Stage 18 PR C: S7 History (MVP cut): one `GET /api/analyses` per entry, the newest 10 records with verdict, risk, mock tag and browser-zone time; loading, empty and failed states with Retry; no filters, pager or row link yet.
- Stage 18 PR B: Analyze recording sends one `POST /api/analyses` as `upload.<ext>`; S4, the result card with every value from the response, S5 for every answer, and the analysis-unavailable warning.
- Stage 18 PR A: upload limits store, S2 and S3 (pre-upload checks, duration read), with `media-src 'self' blob:` added to the CSP; Analyze stays disabled until PR B.
- Stage 18 PR 8b: File draft store and pure pre-upload checks (`web/src/upload/`), memory only; New analysis clears the draft, and on /analyze restarts the page without a new history entry.
- Draft Execution Plan v2.2 in Markdown and PDF, covering approved decisions and Stage 17/18 progress through PR #102.
- Stage 18 PR 7b: S10 System status (`web/src/pages/Status.tsx`, `statusView.ts`, `Status.css`; `web/src/status/checkedAt.ts`) on the status store: summary (Checking… / Ready for analysis / Ready with a notice naming the failing checks / Unavailable), "What is checked" with icon + text, Technical details closed and absent without an answer, "Mock status values" tag; Check now (label kept while busy, spinner, disabled, `aria-busy`, one request, focus back) is the only check on the page, with "Status checked: …" in its own polite region; "Last checked" for the API's time, "Last attempt" for no answer, prototype format in the browser zone; e2e S10 tests and `status-outage.spec.ts` (last project).
- Stage 18 PR 7a: status store (`web/src/status/`: one `GET /api/status` when the shell mounts, shared in-flight request, no polling; ready / degraded → Ready with a notice / unavailable from the service; 500, 503, any other status, a malformed body or no answer → Unavailable with the browser's time; forgotten when the session ends) and the rail status line above the analyst (link to System status, visible "(mock)" from `/status.mock`, name from its content, tokens `--nav-ok/-warn/-err`); e2e status spec (one request across navigations, axe light/dark, 390 px drawer); `checks`, `web` and `e2e` required on `main`.
- Stage 18 PR 6b: rail footer (`web/src/shell/RailFoot.tsx`): the username with "Analyst ID", a native theme `<select>` (Follow the system setting / Light / Dark, through `theme.ts`), Sign out (`DELETE /api/session` via `signOut()`: one shared request, 204 or 401 → S1 at `/signin` without `next`, "Signed out." announced; anything else stays signed in with an alert and focus on Sign out); a `window.scrollTo` spy in the Vitest setup; e2e sign-out, failed sign-out (api stopped) and theme specs, account `e2e-signout`, sign-in POST budget 12 (both segments full).
- Stage 18 PR 6a: app shell around the signed-in pages (`web/src/shell/`): skip link, rail (brand, New analysis → `/analyze`, Analyze / History / Overview / System status with `aria-current`), ≤ 860 px top bar with Menu and a drawer (focus in, page `inert`, Escape and scrim back to Menu, closes on navigation); page-change rules in one place (focus on the h1, polite "<Page> page", `<Page> · Voice Check analyst console` titles, scroll to the top, none on first load, Back to History leaves the scroll to PR 12); Analyze h1 "Analyze a recording"; e2e shell spec (axe at 390 px with the drawer open and closed, no side scroll at 5 widths).
- Stage 18 PR 5b: e2e axe scans (`@axe-core/playwright` 4.14.0, dev; light and dark, WCAG 2.0/2.1/2.2 A and AA) on every S1 state and the stub pages; HTTP/Origin matrix with a session control, security headers read from the nginx include, JSON 404; lockout after a second `restart web` and API outage + Retry in a last project; sign-in POST budget 11 with exactly one 429.
- Stage 18 PR 5a: end-to-end harness on the real stack (`web/e2e/`, `@playwright/test` 1.64.1, dev): `npm run test:e2e` (Chromium, also the new CI `e2e` job) and `test:e2e:firefox` (local) through `e2e/run.ts`; seeded e2e accounts via `docker compose exec -T` and stdin, disabled at the end; no trace/video/screenshot, list + JSON reporters, a secret scan of every output and redacted console; sign-in flows (redirect with `next`, form sign-in with Origin, cookie attributes, HttpOnly, reload, no storage, field errors, invalid, denied); nginx's sign-in POST budget checked in its log.
- Stage 18 PR 4: S1 Sign in (`web/src/pages/SignIn.tsx`): Analyst ID, password with Show/Hide, field errors, "Signing in…", invalid / access denied / locked / sign-in unavailable banners, expired notice, Retry ("Checking…") when the check on load failed, "Forgot your password? Ask your administrator."; `POST /api/session` → `markSignedIn` (the guard lands on `next`); exact status + code mapping, anything else unavailable; password in component state only, cleared after each failed answer; one request at a time; timer, storage and console bans on S1; `@testing-library/user-event` 14.6.8 (dev).
- Stage 18 PR 3c: `react-router` 8.5.1 (data router); the six app routes, checked against `deploy/nginx.conf`; a session guard (checking shows no sign-in flash; no session → `/signin?next=…`; signed in on `/signin` → `next`); `safeNext` (protected app routes only, query kept as is, otherwise `/analyze`); `useSession`; one stub page per route plus not-found; ESLint bans on timers, storage and console in `src/routing`.
- Stage 18 PR 3b: `web/src/session/` session store (`checking` / `signedIn` / `signedOut` none or expired / `unavailable`, `useSyncExternalStore` contract), `checkSession` on load (`GET /api/session`: 200 signed in, 401 signed out, anything else unavailable per A19; one shared request; stale answers dropped), the expired-session handler, `markSignedIn` / `markSignedOut` for PR 4 and PR 6, and an ESLint ban on timers, Web Storage, `document.cookie` and `console` in `src/session`.
- Stage 18 PR 3a: `web/src/api/` API layer: `apiFetch` (relative `/api/` paths only, same-origin credentials, JSON or FormData bodies, no Origin/Cookie/auth header), `ApiError` (§6 code and request ID, never the server message; malformed or unknown → `internal_error`; network errors have no code or ID), the §4/§5/§6 types with contract tests against `api/schemas.py` and `api_design.md` §6, an expired-session hook (not for `/api/session` or `POST /api/analyses`), and an ESLint rule against timers in `src/api`.
- Stage 18 PR 2: `web` image (`deploy/web.Dockerfile`: `npm ci` + build on `node:26.13.0-alpine`, served by the pinned `nginx:1.30.6-alpine`; per-Dockerfile ignore, ~160 kB context); A2 routes (`/` → 302 `/analyze`, six app routes → `index.html` no-cache, `/assets/` immutable, files only); A13 headers (Referrer-Policy, nosniff, CSP) on every answer; nginx's JSON 404 now `application/json` for paths with an extension; nginx.conf no longer bind-mounted.
- Stage 18 PR 1b: `web/src/styles/tokens.css` (HANDOFF §4 values exactly, gaps from the prototype with citations, light/dark matching `theme.ts`, `--rail-w` 232 below 1281 px, 16 px inputs at ≤ 640 px), `base.css` (element styles, reduced motion), IBM Plex Sans 400–700 and Mono 400/500 self-hosted via `@fontsource` 5.3.0, Vitest token-coverage, contrast (4 named non-text exceptions) and no-raw-colour tests.
- Stage 18 PR 1a: `web/` scaffold (Vite 8, React 19, TypeScript 6.0.3 strict, ESLint 10, Vitest + React Testing Library), Node 26.13.0 in `web/.nvmrc`, `web/.npmrc` (exact saves, strict engines), theme storage (`vsd-theme`, `<html data-theme>`), placeholder page, CI `web` job, pytest guards for exact pins, `.nvmrc` and the `node_modules/` ignore.
- Stage 17 Step 8b: nginx `web` service (`deploy/nginx.conf`, `nginx:1.30.6-alpine` by digest, `8001:80`, after a healthy `api`): only `/api/` proxied and a `/` placeholder, API errors passed through unchanged with §6 JSON only for nginx's own 404/413/429/503, `POST /api/session` limited to 10/min burst 5 per IP, no client IP in logs or forwarded headers, request bodies on a tmpfs; `api_design.md` §2/§4.8/§6/§9 updated.
- Stage 17 Step 8a: API image (`deploy/api.Dockerfile`, Python 3.13.15 slim by digest, non-root, `requirements-api.txt`), `.dockerignore` allowlist, `docker-compose.yml` with the `api` service (no published port, key from `.env`, store on a named volume, uploads on a config-sized tmpfs), `configs/api_logging.yaml` (api logger at INFO, no access log).
- Stage 17 sign-in, Step 7b-2: every `/api` route but `POST /session` and `GET /health` needs a session, `Origin` on `POST /analyses` and `PUT …/note` (refused before the body is read); notes record their author (`updated_by`), with a one-transaction migration of existing database files.
- Stage 17 sign-in, Step 7b-1b: `POST`/`GET`/`DELETE /api/session` and `GET /api/health` (§4.8), the `SessionGuard` middleware (Origin then session, `/session` routes only for now), the 4 KiB sign-in body limit, lockout, rehash at sign-in, and a start-up refusal without `VSD_SIGNIN_HMAC_KEY`; `python-dotenv` 1.2.4 pinned for `uvicorn --env-file .env`.
- Stage 17 sign-in, Step 7b-1a: `account`/`session`/`sign_in_failure` tables, argon2id hashing (`argon2-cffi` 25.1.0), `VSD_SIGNIN_HMAC_KEY` loading, `python -m api.admin` (create-account, set-password, disable, enable, unlock; with a NIST context-word check) and the §9 sign-in keys in `configs/api.yaml`.
- D47 / ADR 0011: analyst sign-in decided (open decision 1: username + password, server-side cookie sessions) and the sign-in contract in `api_design.md` §4.8 (session, sign-out, who-am-I and health endpoints; cookie; sessions; admin-created accounts; HMAC-keyed lockout; nginx rate limit; Origin check; S1 error codes), note author (§4.6, §7) and proposed §9 values.
- Stage 17 `GET /api/stats` (§4.7): period figures read in one snapshot (per-verdict counts equal to history for the same days, every day listed with zeros, uncertain share, median processing time, results awaiting a note, today), `monitoring_marker` from `analyzer.info()`, a 366-day cap, mock and real results both counted, and the §4.7 gap text in `api_design.md`.
- Stage 17 `PUT /api/analyses/{request_id}/note` (§4.6): save, replace or remove the analyst note in `analysis_note` (record checked in the same transaction, `analysis_record` never written), trim then count code points against `note_max_chars`, a JSON-only body capped at 12 × `note_max_chars` + 1 KiB (§6 400 from the Content-Length guard and while streaming), note text never echoed or logged, and the §4.6 gap text in `api_design.md`.
- Stage 17 `GET /api/analyses` (history: verdict, day and request-ID filters, paging, verdict counts, newest first) and `GET /api/analyses/{request_id}` (details; the POST `Location` now resolves; unknown or malformed ID → 404), the `analysis_note` table (§7, FK to `analysis_record`, read only for now), a startup guard that `stats_time_zone` is UTC (open decision 6), and the §4.4/§4.5 gap text in `api_design.md`.
- Stage 17 `GET /api/limits` from `configs/api.yaml` (§4.2), plus a real `GET /api/status` `history_and_stats` check: a read-only SQLite probe with a 1 s timeout that never writes or raises. `state` comes from one provisional `derive_state()` (open decision 7): a database failure gives `unavailable`. `api_design.md` §4.1 gains one bullet on what the check means.
- Stage 17 `POST /api/analyses` (Part E): `MockAnalyzer` behind the §8 analyzer seam (deterministic from the file SHA-256), the §4.3 upload checks with three size layers (Content-Length guard, Starlette body limit, counted file bytes; 64 KiB multipart allowance), temp files always deleted, SQLite `analysis_record` storage (`database_path`, `var/` gitignored), 201 + `Location` only after the record is stored, and `GET /api/status` read from `analyzer.info()`; `starlette==1.10.0` pinned.
- Sectioned documentation index with quick navigation for setup, governance, implementation, design, evidence and course deliverables; all file locations and existing entries preserved.
- Group documentation refresh: current README status and React stack, regenerated file tree, complete-test setup, documentation navigation, and clear merged/mock/pending delivery status; folder structure unchanged.
- Midterm initial refactor and optimization audit with Markdown/PDF exports, complete local baseline, source-linked API/UI and ML evidence, reproducible measurement plan, and proposed work awaiting team review.
- Midterm AI ethics and usage reflection grounded in the project's recorded tools, human reviews,
  corrections, data safeguards, bias limitations, licensing and academic-integrity rules.
- Canonical midterm UML package under `docs/uml/`: editable diagram sources and SVG reconstructions of SRS Figure 1 and SDD Figures 1-6, with only the approved D38, API-contract and D41 annotations.
- Midterm prioritized backlog under `docs/midterm/`, mapping the closed SRS requirement set (FR-01–FR-20, NFR-01–NFR-11 and PC-01–PC-09) to existing owners, stages, merged evidence and remaining work without adding scope.
- Stage 17 API skeleton `api/` (FastAPI): `create_app()` with routes under `/api`, `configs/api.yaml` (§9, strict loader, `VSD_API_CONFIG`), the §6 error shape for every error (400 for invalid params, 404/405/500 included, no traceback), `X-Request-ID` on every response, the §5 shapes, and `GET /api/status` with mock values; `fastapi`, `uvicorn`, `python-multipart` and `httpx` pinned; `docs/api_design.md` approved and §6 gains the 405 row.
- Stage 17 API design note `docs/api_design.md` (proposed): `/api` endpoints for status, limits, analyses, notes and stats, one error shape, storage, analyzer seam and config; §11 unchanged.
- D41 implementation (Stage 11 prep): run registry keyed by `(dataset, split, evaluation_purpose, model_set)` with the closed purpose set and a keyword-only purpose; per-clip score files `src/evaluation/clip_scores.py` (CSV + strict JSON sidecar, applicability by model role fixed from D41/D45, exact floats, canonical bytes, exclusive creation; design note `docs/clip_scores.md`); FoR test-split governance guard `tests/governance/test_for_test_access.py` (empty allow-list); synthetic tests only, no FoR test access.
- Stage 10 brief `docs/stages/stage10-risk-policy.md` (D32), draft; teach-back by Iheb, Malak and Khalil pending.
- Stage 10 official risk-policy run (`risk-v1`, commit `11c07fe`, FoR val-B, validation only): evidence under `docs/audit_evidence/stage10_risk/` (policy, run and diagnostics reports, export manifest, byte-preserving `.gitattributes`, verification README) and `docs/results/risk_policy_fit.md` (policy, derived band edges, descriptive diagnostics, Colab CPU-vs-T4 cache finding).
- Stage 10a-2 part 2: Colab notebook 05 for the official risk-policy run (full-SHA clean checkout, Python 3.13 and torch 2.11.0 asserted, no GPU, JUnit skip check, val-A/val-B log-Mel caches built twice and compared, bundle-seed checkpoint copied from Drive, `src.tuning.risk_run` invoked once under the pre-declared rerun rule, no W&B, hashed Drive export re-verified after remount), its static test `tests/governance/test_notebook_05_stage10.py`, and `tests/features/test_logmel_cache_npz_bytes.py` (cache `.npz` bytes do not depend on the code commit).
- Stage 10 risk-policy runner `src/tuning/risk_run.py`: bundle-seed checkpoint bound to the committed Stage 8 hash, provenance checks and exact val-A EER reproduction before val-B, val-B fit (CPU scores and refit checked identical, OS-independent bytes), pre-declared descriptive diagnostics; design note `docs/risk_run.md` and 15 synthetic tests; no real data.
- D45 (approved, PR #57): only the bundle-seed CNN gets a risk policy; seeds 1–2 store raw scores only (calibrated p and prediction not applicable); clarifies Protocol §7 / D41 before any val-B score.
- D43 (approved, PR #53): Stage 16 loudness diagnostic, exploratory in motivation and fully specified before test access (within-class Spearman of score vs RMS on the Stage 11 per-clip scores); implementation only at Stage 16, after the D41 storage implementation.
- Stage 8 PR D: official CNN run evidence (`docs/audit_evidence/stage8_cnn/`: three reports, export manifest, verification README), validation results `docs/results/cnn_selection.md` (4 blocks, lr 1e-3, bundle seed 0) and draft briefs 08–09.
- `docs/design/`: clickable analyst-console prototype (design reference for D38 / Stage 18, mock data only) and its README.
- Synthetic clustered EER/ROC-AUC integration tests with count-based oracles and exact invalid-resample accounting (D4/D11).
- Stage 8 PR C: Colab notebook 04 for the official CNN run (Drive only, full-SHA clean checkout, torch 2.11.0 and Python 3.13 asserted, JUnit skip check, train/val-A log-Mel caches built twice and compared, one D30 search, W&B key loaded last, hashed Drive export re-verified after remount) and its static test `tests/governance/test_notebook_04_stage8.py`.
- Stage 8 PR B2: `configs/cnn.yaml` (exactly D30 + D42) with a strict drift guard, `train_one` with D42 early stopping on val-A, an allow-list W&B logger, and the D30 search orchestrator (4 runs, tie rule, seeds 1–2, bundle seed, checkpoints and provenance reports); design note `docs/cnn_training.md`.
- Stage 8 PR B1: torch dependencies and CI (`requirements-cnn.txt`, CPU torch in CI, torch tests fail instead of skipping), D42 CNN, train-only per-Mel-bin normalization, `set_seed`, and a non-pickle safetensors checkpoint with strict JSON and `checkpoint_sha256`; design note `docs/cnn.md`.
- Stage 8 PR A: verified log-Mel cache (1, 64, 197) for train/val-A/val-B (non-pickle npz + strict JSON, bound to F3 and F2; test split refused), with design note and 44 synthetic tests.
- D42 (approved, PR #44): CNN design and training details; W&B setup documented (D40).
- Stage 7 brief `docs/stages/stage07-baseline.md` (D32), in review; teach-back by Khalil and Iheb pending.
- Stage 7 steps 2B–3: official baseline evidence (cache JSON files, selection/threshold/run/subgroup reports, determinism record) and `docs/results/baseline.md` with validation results (val-A EER 0.149%, val-B EER 0.0), interpretation [hypothesis] and limitations.
- Approved D41 (PR #46): purpose-keyed Stage 11/14 registry with a fixed purpose allowlist, Stage 11 clean per-clip scores, and paired Stage 14 robustness comparisons; no FoR test access until the implementation is reviewed.
- Stage 7 step 2A: baseline run orchestrator (train/val-A/val-B caches → fit, non-pickle artifact, selection/threshold/run/subgroup reports) and Colab notebook 03 with byte-identity checks; design note and 13 synthetic tests.
- Stage 7 step 1: verified MFCC feature cache for train/val-A/val-B (non-pickle npz + strict JSON, bound to F3 and F2; test split refused), with design note and 35 synthetic tests.
- D40 (approved, PR #40): W&B logging from Stage 8; baseline provenance via committed reports.
- H7 pre-registered: silence-fraction shortcut test on REAL clips (Stage 16).
- Stage 4 split, Stage 5 F2, and Stage 6 preprocessing retrospective briefs under `docs/stages/`; D32 teach-back reviews pending.
- Corrected official Stage 6 FoR evidence: byte-identical validation runs, passing D18/shortcut checks, and the no-training Tesla T4 benchmark selecting batch size 256.
- D38 / ADR 0008 (approved, PR #40): React + TypeScript analyst interface replaces Streamlit; Overview page as new scope.
- D39 approved after PR #34 review and merge: Stage 6 preprocessing profile v1, F3 identifiers, shortcut/D18 caveats and no-training benchmark.
- Stage 7 MFCC/SVM baseline: train-only scaler, NumPy scorer, deterministic non-pickle artifact, and D37 fitting (16-point grid on val-A, D29 threshold on val-B) with `configs/baseline.yaml`.
- D35 runner implementation requirement: synthetic integration test of shared frozen preprocessing, with trimming and centred padding per 2 s window.
- Proposed D36 (ADR 0009): the MFCC/SVM baseline is scored with the CNN in the single external run, for RQ2; approval pending.
- Deterministic eight-speaker synthetic integration tests for metric tables, averages, filter counts and clustered accuracy intervals.
- Proposed Stage 13 reporting conventions and exact guarded-run access scope (D33–D35, ADR 0007); approval pending.
- Equal-speaker rate summaries with explicit undefined-value handling and synthetic tests (D19 preparation; report convention pending review).
- Per-source-speaker metric tables reusing the evaluation harness, with synthetic tests and usage documentation (D4, D19; Stage 13 preparation).
- Evidence-backed Lab 6 report sections covering team roles, setup, CI, workflow and data rules, with remaining closeout checks listed.
- Khalil's local setup verification, troubleshooting notes and Codex rule-check answer in the Lab 6 setup report.
- Stage briefs 02 (threat model) and 03 (protocol) (`docs/stages/`, D32).
- Stage briefs 00 (setup) and 01 (dataset audit) (`docs/stages/`, D32).
- Stage briefs structure and template (`docs/stages/`, D32).
- Stage 6 preprocessing profile v1 candidate, shared waveform/log-Mel/MFCC pipeline, FoR shortcut and invariance validation, no-training compute benchmark, tests and Colab runner.
- ModelBundle format and verifying loader (hashes, versions, path safety, immutability, provenance).
- Append-only, hash-chained run registry for D31 (claim before run).
- Stage 10 risk policy: Platt calibration with smoothed targets, val-B EER threshold, uncertain band with ≤ 10% deferral, confidence, risk level, strict JSON policy file.
- Stage 7 evaluation harness (EER/AUC, decision metrics, three-way decisions, cluster bootstrap CIs, seed rules) and the scikit-learn 1.9.1 pin.
- Stage 5 metadata-only F2 freeze generator, pinned config, deterministic manifests, hash ledger and tests.
- Shared AI tooling v1 (D27, ADR 0006): `pr-prep` skill, Context7 in `.mcp.json` (key via env var); GitHub MCP excluded.
- Stage 4 FoR-only leakage-aware split code, frozen split config, automated checks and tests.
- `AGENTS.md` as the single AI context for all tools (D22); `CLAUDE.md` imports it.
- Decision register moved to `docs/decisions/README.md`, with ADRs 0001–0005 (D24).
- `CONTRIBUTING.md`, PR and issue templates aligned with the CS 488 template.
- CI (GitHub Actions): `pytest` on Python 3.13 for PRs and pushes to `main`.
- Governance test: DEEP-VOICE paths only in D20-permitted files.
- `.gitattributes`, `.editorconfig`, `.env.example`, setup / docs-check / structure scripts,
  pre-push docs reminder.
- `docs/architecture.md`, `docs/setup.md`, `docs/README.md`, `docs/setup-report.md` (skeleton).
- MIT `LICENSE` for the code only (D25).
- Khalil Dridi in the team line (`AGENTS.md`, `README.md`), `LICENSE` and `.github/CODEOWNERS`.
- D26 work distribution (Execution Plan v2.1) in the decision register.
- Owner column (D26) in the `AGENTS.md` roadmap.
- `docs/reference/Execution_Plan_v2.1.pdf`.
- `docs/experimental_protocol.md` v0.1: Stage 3 skeleton (owners, reviewers, items to decide).
- `docs/experimental_protocol.md` v1.0 frozen (F1): all sections decided from the team-accepted defaults.

### Changed
- SRS v4.1 adopted as the current requirements pair after all-four approval in PR #151; v4.0 remains unchanged as history (Entry 206).
- PostgreSQL replaces SQLite for the API store (Part E, Track P PR P2a, Entry 207; D53 (4)): psycopg 3.3.9 pool behind the same repositories, schema `api/schema/0001_initial.sql` applied once under an advisory lock, the API connects as the non-superuser role `vsd_app` (`VSD_DB_APP_PASSWORD`; the superuser password `VSD_DB_PASSWORD` reaches only `db`), Compose `db` service `postgres:18.7-trixie` by digest with private log flags, one-time import `python -m api.migrate_sqlite` (counts and hashes verified), API tests on PostgreSQL (`db-test` locally, a service container in CI; skipped with a final WARNING without a server, failed with `REQUIRE_POSTGRES_TESTS=1`); no API or web change.
- D63 approved (PR #146, Entries 194–195). The target API adds calibrated spoof probability, versioned window details and `422 no_speech` for zero kept windows. Uploads with one or two kept windows use the D34 mean. Implementation is pending.
- Refreshed the midterm backlog from merged Stage 17–18 evidence, separating completed mock-MVP
  flows from real-model and final-release work that remains partial.
- Stage 18 PR 8a: shared `Button`, `TextField`, `Banner` and `Spinner` in `web/src/components/`; S1, S10 and the shell's New analysis use them with no change in behaviour or markup; CSS moved out of `SignIn.css` and `Status.css`. S10's Check now gets its quiet small style (a CSS-order bug had made it a 44 px button with no border).
- The six PlantUML figures under `docs/uml/` now follow the SDD's visual grouping more closely:
  layered component views, report-style class/sequence legends and no implementation-status labels;
  canonical UML semantics are unchanged.
- `docs/design/`: analyst-console prototype v4 (proposed final design reference; model output moved to Technical details) and `HANDOFF.md` (developer handoff and verification report).
- `docs/design/`: analyst-console prototype v3 (second UI/UX review, aligned with `risk-v1`); README replaced (the Entry 84 copy was an unrelated file).
- Stage 10 closed: brief accepted after the D32 teach-back (Iheb, Malak, Khalil); Stage 11 current.
- Stages 8–9 closed: briefs 08–09 accepted after the D32 teach-back (Iheb, Malak, Khalil; no corrections); Stage 10 current.
- Stage 7 closed: brief accepted after the D32 teach-back (Khalil, Iheb); Stages 8–9 current.
- Stage 6 closed: briefs 04–06 accepted (PR #37); Stage 7 current. Register statuses D29–D31 and Protocol §14 rows now cite PRs #16 and #30. CONTRIBUTING: check open PRs before claiming IDs. D37 status recorded as approved (PR #30).
- Stage 6 Mel upper frequency is 7.6 kHz, keeping the final band below the 16 kHz Nyquist edge after the first official candidate exposed D18 resampling instability at 8 kHz.
- Stage 6 shortcut validation now measures post-trim zero-padding, screens its class separability and reports padding by class and F2 subgroup.
- Stage 6 Colab runner now supports a manual input/evidence transfer mode when Drive credential propagation is unavailable.
- Docs aligned with D38: `architecture.md`, ADR 0002 (Dashboard row) and the `AGENTS.md` roadmap now name the React web app; ADR 0008 accepted.
- Baseline tuning pre-declared: MFCC standardization on FoR train, RBF-SVM C × gamma grid, val-A EER selection, decision_function score (D37, proposed).
- Refined proposed D33/D35 after Donia's review: existing bootstrap convention, dataset-wide run key and durable registry evidence; approval still pending.
- Stage 5 closed after PR #15 review and merge: D28 approved, F2 effective, Stage 6 current.
- Band rule moved to the core (`src/risk/decisions.py`); the evaluation harness re-exports it.
- Protocol clarifications D29–D31 (baseline threshold, CNN search space with seed and tie rule, Stage 11 run once) and the Protocol §14 row.
- Repo transferred to `kahlanzzi/voice-spoofing-detection` (2026-10-14); repo URLs updated.
- `requirements.txt` pinned to exact versions (Python 3.13 + 3.14).
- Branch naming `<type>/stage<N>-<name>` (D23).
- Decision register header no longer limited to the readiness audit.
- `AGENTS.md`: branch-protection line (required check `checks`, branch up to date); Execution Plan pointer → v2.1.
- `Execution_Plan.md` marked superseded by v2.1 (kept for history).
- Issues tagged by part (A–E) and owner (D26) instead of track (`CONTRIBUTING.md`, feature template).
- `data/README.md`: Drive tree matches the real layout.
- D26 completed with the v2.1 §5 hand-overs; per-folder `CODEOWNERS` (owner + consumer reviewer); project log header updated.

### Fixed
- D64 recipe refreeze now preserves the committed old report byte-for-byte and refuses regeneration when either inventory hash carried into the new report differs from its committed CSV.
- V1c's synthetic reverberation test now checks same-runtime byte repeatability and numerical agreement with direct convolution instead of requiring one cross-platform FFT byte hash; the four non-FFT conditions retain exact frozen hashes, and production augmentation is unchanged.
- Two synthetic Stage 13 tests now use the existing optional Torch guard. They skip when Torch is absent locally and still require it in CI.
- The colour scan in `web/src/styles/colours.test.ts` no longer depends on Vitest's module cache: a type argument on its glob call froze the file list, so new source files could go unscanned; a new test compares the list with the disk.
- Stage 18: 4 non-text tokens raised to WCAG 1.4.11 3:1 on every background they sit on (light `--line-strong` `#7C8FA6`, dark `#52729F`, light `--unc-mark`/`--warn-mark` `#BF7E0B`; hue kept); `tokens.css`, HANDOFF §4 and the contrast test, which now has no exceptions and checks 31 non-text pairs per theme.
- Part 6 report/PDF and index: replace stale publication/CI-pending wording with the verified PR #73/#72 merge and review record; measurements unchanged.
- Part 6 lint cleanup: removed the constant-heading f-string prefix in `src/audit/for2sec_audit.py` and unused `BaselineModel` import in `src/tuning/baseline_fit.py`; scoped Ruff findings 2 to 0, with 937 passing tests and unchanged coverage/complexity; the Part 6 report/PDF now links the cleanup commit and preserved after evidence.
- `docs/risk_policy.md` Why (d): the confidence bound for uncertain cases is `max(threshold + half_width, 1 − (threshold − half_width))`, not "about 0.5 + half_width" (0.997 for `risk-v1`, so an uncertain case can display 1.00); documentation only, no behaviour change.
- D44 (approved, PR #55): Newton-decrement stop (λ²/2 ≤ 1e-12), stall and non-descent guards in the Platt fit; tests T1–T5; reproducible pre-check in `docs/audit_evidence/stage10_d44/`; no val-B accessed.
- `tests/` is now a regular package (`tests/__init__.py`) with an import-root guard (`tests/test_import_roots.py`), so a site-packages `tests` package on Colab can no longer shadow it and break `from tests._torch import ...`.
- Stale `CLAUDE.md` mentions → `AGENTS.md` in `configs/audit.yaml` and the Stage 1 notebook intro.
- Corrected Stage 6 brief and log references after review: D39 batch-size source, padding scopes, approval entry, duplicate Entry 59 disclosure, Entry 38 spacing, and current branch/status.

## 2026-10-06 — Stages 0–2

### Added
- Repo scaffold (Stage 0), dataset audit tools and evidence (Stage 1), threat model v1.0 (Stage 2).
