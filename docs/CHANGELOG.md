# Changelog

All notable changes to this project. Newest at the top. Keep entries short and human: one line per
change. Based on [Keep a Changelog](https://keepachangelog.com). Detailed history with evidence is
in `project_log.md`.

Categories: **Added**, **Changed**, **Fixed**, **Removed**.

## [Unreleased]

### Added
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
- Proposed Stage 13 session-review rule and separate procedure/session approval records; all-four approval and decision numbering remain open, with no execution authorization (Entry 294).
- Report folder `docs/report/` (writing rules) and Part C draft `part-c.md`: outline, C.0 introduction, C.1 Stage 7, C.2 Stage 8, C.3 Stage 9, C.4 Stage 10 (Entry 290).
- Track V brief `docs/stages/trackV-model-v2.md` (V1–V5: augmentation, candidates, selection, risk-v2, F5) for the Stage 19 report; index row added (Entry 289).
- S9 Overview on the D67 layout: two `GET /api/stats` periods, stat cards, 14-day activity chart, Needs review linked to filtered History, "Cannot decide" rate against the deferral rate on validation data, verdict distribution, and the open time-zone decision; unit and e2e tests with axe (Entry 287).
- L1 groundwork: `websockets==17.4` pinned, and the seven `live_*` config keys of api_design §9 loaded and validated (min ≤ max, even message cap of at least 2 bytes); no endpoint yet (Entry 283).

### Fixed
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

