# L2 Live Check — local real-bundle browser verification

Owner: Khalil. Computed local verification; **team/hardware acceptance remains open**.
The current project uses D67/HANDOFF-v3 and L1's existing contract, not a prototype
backend. Branch started at main `fdd4f0a` (includes #251); clean verification source
`ec0376f8736d6e2fc5408cb08d1a8861ddd983d3`.

## What was actually checked

- Verified F5: `architecture: crnn`, manifest
  `64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484`,
  `F5 verify OK` against the committed F5 record before starting the analyzer.
- Isolated Compose project `vsd-live-acceptance-1b837e8a`, loopback port 8127,
  separate database/volumes and private generated credentials. Existing
  `vsd-test-web-1` on port 8001 and its API were not stopped or changed.
- Pinned Node 26.13.0, locked Playwright 1.64.1, Chromium 156.0.8078.4;
  Python 3.13.15 / CPU Torch API image. Bundle mounted read-only outside Git.
- `npm run test:live-real` used a generated continuous tone through Chromium's
  fake microphone. No physical microphone, person or dataset recording was used.
  The generated WAV was temporary and removed after each reusable-tool run.
- Consent alone requested neither microphone nor socket; native-rate PCM passed
  through nginx and the real F5 worker. The first two windows had no verdict;
  five kept windows produced ordered server updates, trend and matching final.
- Stop released every capture track. A separate Stop after one kept window
  returned no verdict. Restart required fresh consent. Keyboard Start followed
  by History navigation released capture; an interrupted socket showed a
  no-final-result error and released capture. No CSP failure was observed.
- Light and dark at 1440/1024/390 CSS px: no horizontal document overflow,
  zero axe WCAG 2.0/2.1/2.2 A/AA violations using the existing approved tag list.
  High-density desktop reflow was separately asserted at 720 CSS px / DPR 2
  (a 1440-physical-pixel desktop at 200%-equivalent layout). This is not a manual
  browser-zoom or text-only-resize claim.
- Isolated database last four records: stopped 5/5 with server verdict;
  stopped 1/1 with null verdict; two disconnected 0/0 with null verdict.
  All were `model-v2`, `is_mock=false`. No auth/session cookie or PCM was exported.

The run summary preserves source/dirty state, UTC times, versions and checks.
Screenshots show only the authenticated disposable Live Check account, never a
password page. Full-size light/dark screenshots and earlier diagnostic attempts
remain outside Git at `C:/Users/dridi/Documents/Codex/live-acceptance-check/`.
`SHA256SUMS.txt` binds the selected clean-run evidence byte for byte. Earlier
font-override runs remain outside Git as superseded diagnostics: setting the
root font to 200% did not enlarge pixel-sized text, so it is not counted as a
text-resize pass. The final check asserts the actual viewport and DPR instead.

## Confirmed correction

Live Check's original badges used bare Authentic/Synthetic/Uncertain text and
omitted verdict icons. The follow-up reuses the shared qualified verdict wording
(Likely authentic / Likely synthetic / Cannot decide), with D67 icons in the
running-result badge and timeline. Server probabilities, labels, risk policy,
limits and lifecycle logic are unchanged. Three display tests and five capture
lifecycle regressions were added.

## Checks and honest limitations

- Full web unit suite: **61 files / 1,720 tests passed**, 40.44 s.
- Focused Live Check suite: **4 files / 23 tests passed**, 2.32 s.
- Production typecheck, lint and build passed; E2E TypeScript compilation and
  the new smoke-tool lint passed. Required remote CI is still a merge gate.
- Initial diagnostic invocations from the repository root missed the web test
  environment; the correctly scoped pinned run passed. These were invocation
  errors, not product regressions. File-backed fake capture also needed both
  Chromium fake-device and fake-UI flags. Built-in intermittent fake audio
  correctly produced no kept speech; it was not reported as a successful verdict.
- Full Python/API/Torch suite was not rerun for this frontend-only change.
- No physical-microphone/browser permission-dialog acceptance, spoken screen-reader
  pass, manually operated browser zoom, production/Funnel `wss:` verification,
  P4 load/capacity result or usability acceptance is asserted. Those remain separate.
- No external audio, scores, registry or incident artifacts were accessed; no
  research evaluation or model-accuracy claim comes from this generated signal.

AI assistance: Codex reviewed the client, fixed the D67 badge discrepancy, added
regression/smoke coverage, operated the isolated stack and drafted this evidence.
Human review and any remaining D67/L2 acceptance checks are required.


## End of verification

The disposable account was disabled: `Account live-smoke disabled; 8 session(s)
ended.` Only `vsd-live-acceptance-1b837e8a` web/API/database containers were
stopped. Its volume was kept for review; the original web/API containers on
port 8001 remained running. No production host was operated.
Governance checks: `202 passed in 2.52s`.

## PR #279 clean-build correction (2026-12-14)

The first remote web job failed at TypeScript TS2416: the base test mock's
`addModule` inferred `Promise<undefined>`, incompatible with the delayed
`Promise<void>` override. A local forced build reproduced the error; the earlier
incremental typecheck did not establish a clean-build pass. The base mock now
explicitly returns `Promise<void>`. No application or evidence artifact changed.

After the fix: `tsc -b --force`, full ESLint and the production build passed;
Vitest printed `61 passed (61)` files and `1720 passed (1720)` tests in 25.85 s.
Remote CI must run again after the correction is pushed. The preserved real-stack
record and its hashes remain unchanged; no stack or scientific run was repeated.
