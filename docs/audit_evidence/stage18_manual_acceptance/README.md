# Local Live Check acceptance follow-up — 16 December 2026

Status: evidence prepared for human review; Stage 18 acceptance remains open.

## Scope and provenance

Manual checks used the isolated loopback stack on source `15ad3689cb32164671a452246537471863cbb4df`, not production. F5 verification printed `architecture: crnn`, manifest `64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484` and `Frozen bundle load OK`. Functional microphone results are not model-accuracy evidence.

Raw screenshots, browser logs and the original personal screen recording remain outside Git in `C:\Users\dridi\Documents\Codex\live-manual-acceptance-20261215`. [Evidence hashes](evidence-index.json) identify selected records. No audio, credentials or personal recording is committed.

## Manual observations

- Permission denial screenshot: actionable microphone-denied message, no windows or verdict.
- Completion screenshot: server completion and nine processed windows. Sampled video frames show the browser capture indicator while listening and its absence after completion; exact release latency was not measured. Video audio was not reviewed.
- Chrome menu screenshot confirms 200% zoom; captured controls and wrapped text remain readable. This is limited to the pictured regions.
- Khalil reported keyboard controls worked, Narrator read controls when pressing Tab, and capture stopped after navigating away. These are user-reported observations, not automated physical-device assertions.
- Follow-up on 16 Dec: Khalil confirmed Narrator read results automatically while he was silent, without navigation. The initial "nothing" reply is retained in the raw log; this clarification supersedes treating it as an application failure. Exact spoken wording and automatic phase announcements were not independently captured.
- After the guided microphone unplug check, Khalil reported it stopped. The screenshot shows Complete, one No speech window and no verdict because more speech was needed. After reconnecting and starting another check, the next screenshot shows Complete, five windows and the final server-result notice. These are user-reported hardware actions supported by screenshots, not instrumented track or latency measurements.
- [Follow-up hashes](followup-20261216-index.json) identify the newer observation-log snapshot and screenshots retained outside Git. The original evidence index records the earlier snapshot; it is not a hash of the subsequently appended log.
- Production/Funnel behavior and team acceptance remain unverified. No complete accessibility-conformance claim is made.

## Narrow-panel correction

The manual Narrator screenshot exposed partially clipped timeline scores. The old fixed column minimum exceeded a narrow results panel even at a desktop viewport. A container query now places time above the verdict while keeping the index and score visible. DOM order, server values, capture and decision policy are unchanged.

The fix is based on main `57280c6`. Twelve actual-CSS browser geometry tests pass across light/dark themes and 220–600px panel widths (`12 passed (3.3s)`). Before the fix, 220/260px panels overflowed to 293px. A separate local app-shell check passed 20 theme/viewport combinations (390–1440px), using deterministic timeline rows and a test-browser CSS response override. This verifies layout, not a deployed build or another microphone run.

## Production-built frontend layout follow-up

The unchanged Vite production build was served on a temporary loopback HTTP server. Twenty light/dark viewport checks at 390, 720, 900, 901, 930, 944, 960, 1024, 1280 and 1440px passed without a CSS response override. No timeline score clipping or document horizontal overflow was detected. [Results](built-results.json), [build/evidence hashes](built-verification-index.json), [dark narrow desktop](built-dark-930.png) and [light narrow desktop](built-light-930.png) are preserved.

API responses and timeline rows were explicit synthetic fixtures. This verifies the emitted frontend layout, not microphone behavior on a rebuilt API stack, actual API status or production deployment. The temporary server and browser were closed; the existing Docker stack was not changed. Its old-layout screenshots are not evidence that this fix was deployed there.

## Checks and limits

- TypeScript forced build, ESLint and production Vite build passed.
- Vitest: `Test Files 61 passed (61)`; `Tests 1720 passed (1720)`.
- Governance: `204 passed in 2.86s`.
- Full Python/API/Torch/PostgreSQL suite was not repeated for this CSS-only behavior change; required CI must pass before merge.
- Docker CLI access remained blocked from the agent sandbox despite the user reporting the engine running. Loopback health returned HTTP 200. No existing service was stopped.
- Failed diagnostic attempts are preserved outside Git and excluded from passing evidence. The unauthenticated status response was 401, not a successful status check.

AI assistance: Codex implemented the CSS/test, organized evidence and drafted this record. Human review remains required. No external dataset, incident scores or production data was accessed.
