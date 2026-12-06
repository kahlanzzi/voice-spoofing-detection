# L1 consumer review — Live Check

Date: 2026-12-05. Prepared for Khalil Dridi, the Live Check consumer; API owner: Iheb Zemzemi.
Base: `84754dc66fd1a98af5cf36f38bd969a12ec24261` (PR #216).
Updated onto `009d3b9` after PR #217, preserving its deterministic Stage 13 config validation.
AI assistance: Codex read the contract and decision records and drafted this review.
Status: recommendations for human review, not team approval or proof of implementation.

## Follow-up findings — 6 December 2026

[verified: source inspection] Re-reviewed against clean `main`
`0430625742b5db4b48e670dd74c73de2bd2899c4`. The first review merged in
[PR #218](https://github.com/kahlanzzi/voice-spoofing-detection/pull/218); its merge
record does not answer the contract questions below. Only PR #225 was open when
this follow-up checked for overlapping work; its scope excludes Live check.
This is a consumer review for Iheb, not an amendment of the API or decisions.

### Findings requiring an owner response

Line references below are to `docs/api_design.md` at the source commit above.

| ID | Evidence and integration risk | Requested response |
|---|---|---|
| L1-R1 · short Stop | §4.9 lines 606–612 returns a null running/final result below three kept windows; §10 B explicitly records the tension with D52 (5)'s Stop/upload equality. Uploads with one or two kept windows have a result under D63. A consumer must not turn a short live session into an upload verdict. | Iheb and the D52 decision owners: confirm the existing null-final interpretation for 0/1/2 kept windows and qualify the equality statement through the decision process. Keep the three-kept-window rule meanwhile. This is the same unresolved issue raised in PR #218. |
| L1-R2 · mock wire shape | §4.9 line 585 permits `ready.is_mock: true`, but §5 lines 747–760 requires real policy identity/provenance and a scored kept-window probability in every live update. No mock live envelope is defined. A fixture must not invent calibrated evidence. | Iheb: specify whether mock live Start is refused, or supply an explicitly agreed mock schema. Keep any UI-only fixture clearly separate from the server contract. Do not silently relax D63's real-result schema. |
| L1-R3 · Stop/message ordering | §4.9 lines 574–588 specifies one Start, audio after Ready, one Stop, then a draining Final. The invalid-request list at lines 634–637 does not explicitly settle Stop before Ready, a duplicate Stop, or audio received after Stop while work drains. L1 and L2 could otherwise implement incompatible transitions. | Iheb: state the accepted transitions, rejection/close behavior and whether terminal paths emit Final or Error. Include the case where processing a queued window fails during Stop; do not report successful completion after an error. Preserve the existing normal drain and disconnect rules. |

### Consumer conclusions already supported by the contract

- **A:** recommend the existing bounded worker wait, explicit timeout/overload and no
  silently dropped complete window. This is not evidence that a concurrency setting is safe.
- **C:** use `last5_mean_p: null` through four kept windows, then the server's exact last-five
  mean. No-speech windows remain visible and do not advance either warm-up or trend counts.
- §5 returns the policy band without clamping it to `[0, 1]`. L2 must distinguish a
  probability from finite band endpoints; an out-of-range endpoint alone is not malformed.
- The upload persistence limit of 30 windows is not a live timeline limit. A live session
  uses its stream indexes and the limits returned by Ready; per-window values stay in memory.

### Response and completion record

The consumer inspection is recorded here. Iheb's implementation and the open decisions are
not accepted by this document. Please answer on this follow-up PR with `L1-R1`, `L1-R2`
and `L1-R3`, the chosen wording, and the contract/decision commit that records each answer.
Do not mark an item resolved merely because the review PR merges. The lower sections
retain the earlier recommendations and their exact verification provenance.

### L1/L2 integration cases for the implementation PR

These are expected checks, **not executed WebSocket tests**. Use synthetic PCM and
controlled probabilities; there is no dataset or microphone capture in this review.

| Case | Required observation / question binding |
|---|---|
| Handshake and capture | Missing/foreign Origin and invalid cookie fail before accept. Start uses the actual mono capture rate; no binary data is sent before Ready. L2 consumes Ready's limits and mock marker. |
| Interleaved no speech | Feed kept/no-speech/kept/kept windows: updates have indexes 0/1/2/3; index 1 has null p, the running result remains null through index 2, and index 3 enables it. Trend is still null. |
| Trend after warm-up | At the fifth kept window the trend is that window plus the previous four kept values. A later no-speech window changes neither the mean's membership nor the kept count. The client does not calculate a trend or verdict. |
| Precision and bounds | Values exactly at lower and upper band edges use the server labels (lower inclusive uncertain, upper inclusive synthetic). Preserve unrounded p and finite unclamped band endpoints; confidence cannot substitute for p. |
| Long session | Index 30 and later remain valid live windows, with stream-time offsets. Do not reuse the upload array-length cap or persist the live timeline. |
| Short Stop | Cover zero, one and two kept windows, and a trailing partial window. Display the agreed L1-R1 final state, not a fabricated score or upload result. |
| Stop and overload races | Cover L1-R3 transitions, queued complete windows, worker failure during drain and unexpected transport close. One terminal outcome; never treat a close without Final as confirmed successful completion. A stale callback from a previous socket must not update a new session. |
| Capture cleanup | Permission refusal, Stop, sign-out, page exit and terminal failure release microphone tracks and AudioWorklet/AudioContext resources. Confirm the listening indicator ends and no audio or window p enters storage/logs. |
| Real proxy | Check the same-origin worklet asset, nginx upgrade and CSP/WSS path in the deployment target. Localhost is suitable for the local usability setup; mock fixtures do not establish F5 behavior or P4 latency/capacity. |

Iheb's L1 PR should supply server/proxy tests; Khalil's L2 PR supplies browser lifecycle
tests. R1 needs the decision owners' interpretation, R2/R3 need Iheb's explicit wire
behavior, and P4 part 2 separately measures capacity. This review does not select a new
timeout, backlog, sample-rate range, policy threshold or warm-up count.

## Scope and evidence

[doc] Reviewed [API design §4.9, §5 and §10](api_design.md),
[D51–D53 and D63](decisions/README.md), [ADR 0014](decisions/0014-live-analysis.md),
and the W5 actions in [Execution Plan v3.0 §14](reference/Execution_Plan_v3.0.md).
The decision register takes precedence. This review changes no contract, policy or run config.

[doc] The D52 warm-up review (project-log Entry 260, PR #206) accepts descriptive val-B
evidence only: CPU runtime, policy-fit split, stitched clips, no rejected no-speech windows,
and four ancillary files covered only by SHA256SUMS.txt. It cannot establish live latency,
external/v2 accuracy or a better warm-up count. The frozen three-window rule stays unchanged.

## Answers to the three open questions

| Question in API design §10 | Recommendation | Reason and remaining approval |
|---|---|---|
| A: busy worker pool | Keep the bounded wait per window, then an explicit error and close; never silently drop a complete window. | A missing kept window changes the D34 mean. Do not reject merely because all workers happen to be busy at Start. Iheb must confirm the timeout/backlog implementation; P4 part 2 determines safe concurrency. No capacity or latency pass is claimed. |
| B: Stop after one or two kept windows | Keep `final.running_result: null` and explain that more speech is needed. Send the window timeline normally. | D52 (6) explicitly requires three kept windows; D63 uploads may return a result with one or two. D52 (5)'s unconditional Stop/upload equality is ambiguous below warm-up. Ask the decision owners to confirm that equality applies after warm-up, and record that clarification before claiming the question is resolved. This review does not amend D52. |
| C: trend before five kept windows | Keep `last5_mean_p: null` until five kept windows; then use exactly the last five kept values. | Matches D52 (7)'s five-window definition without inventing a shorter-window trend. No-speech windows stay visible and do not advance the kept-window count. The trend has no verdict label. |

## Contract clarification needed from the API owner

[doc] `ready.is_mock` explicitly supports MockAnalyzer, but §5's `LiveWindowUpdate`
requires numeric threshold/band and non-null provenance. The same section says mock
and older analysis results have null D63 fields. It does not specify a mock live event.
Before L2 fixtures or a mock server become an integration contract, Iheb should choose
and document its exact shape: either a clearly separate UI-only fixture, or an agreed
mock live envelope. Do not fabricate a calibrated probability or bundle provenance.
This is an open contract question, not a request to alter the real-model schema.

## Handoff and acceptance boundary

### Checks required when L1/L2 are implemented

These are review criteria, not executed tests or new product requirements.

| Area | Cases to demonstrate |
|---|---|
| Session and Origin | Foreign/missing Origin and missing/expired session refused before upgrade; expiration during capture ends the session. UI distinguishes a failed session check from an unavailable service. |
| Capture and order | Mono native-rate PCM; one Start; binary only after Ready; even byte count and message cap enforced; complete windows emitted once in index order; partial tail dropped at Stop. |
| Warm-up | Zero, one and two kept windows leave the running and final result null; the third enables the running result. Interspersed no-speech windows remain visible, with null p, and never advance the kept count. |
| Decision boundary | Server applies the frozen band to the unrounded mean of kept calibrated p, without a second calibration. Test lower and upper edges, rounded-confidence disagreement, and F5 identity/provenance. UI never reconstructs labels. |
| Trend | Null through four kept windows, exact last-five mean at the fifth and later; no-speech updates do not change the last-five membership; no trend label. |
| Congestion and Stop | Timeout/backlog errors contain no verdict or probability; no silent window loss. Normal Stop drains complete windows before one Final and close 1000. Disconnect discards pending work and records its end reason. |
| Privacy and deployment | Only allowed session metadata persists. No audio or per-window values in disk/log/database writes. Verify nginx upgrade headers, same-origin WSS under CSP, microphone permission/cancellation and localhost/HTTPS capture. |

Use synthetic PCM and controlled scorer fixtures for edge cases. The descriptive D52
report did not exercise the no-speech path, so it cannot substitute for these checks.
Measure concurrency and latency in P4 part 2; do not treat a mock UI as performance evidence.

Iheb reviews A and the mock-event question; the D52 decision owners confirm B's
wording and C. Record their responses on the PR before marking these questions closed.
Khalil can then implement Live Check against the agreed envelope. A consumer review
does not certify an unbuilt WebSocket endpoint, the production proxy, P4, or Stage 13.
The exact-session D58, read-only preflight and all-four Stage 13 run approval remain open.

## Verification record

[verified] Khalil ran the external Linux/PostgreSQL harness against pre-rebase commit
`c155a0457b246ef66e85bddbaf803bcb3bb55b14`: API smoke `14 passed in 1.01s`;
full suite `2993 passed, 1 skipped, 6 warnings in 957.62s (0:15:57)`; exit code 0;
PostgreSQL 18.7. The one skip is AASIST reference parity because `AASIST_REF_DIR` is unset.
The six warnings concern multiprocessing fork in the training tests.
The harness used the external telemetry constraints from the earlier operator-preflight retry;
these are verification-environment constraints, not repository dependency changes.

The local result directory is `live-contract-check-566f4f44f4` under the external
`live-contract-check-20261205` harness. Codex read its transcript and JUnit XML:
2,994 collected, zero failures/errors, one skip. SHA-256 of `pytest.xml`:
`476f3b00f72e6f77ba4a2b30b0b90572072f65c78cc887a226a8776591837dde`.

[verified] After rebasing onto PR #217 and resolving only the log-entry collision,
`tests/evaluation/test_external_run.py` plus `tests/governance` passed locally:
`243 passed in 33.44s` (`REQUIRE_TORCH_TESTS=1`). The upstream runner fix is unchanged.
`git diff --check` is clean. The full Linux result above belongs to its exact tested
commit; it is not a full-suite claim for the rebased branch. PR CI must check the final head.

### Follow-up verification — 6 December 2026

[verified] Khalil's isolated Linux/Python 3.13/PostgreSQL 18.7 harness passed at
`da0203faf85a6e9f312a314c05f2282b09c0d45c`: `3005 passed, 1 skipped, 6 warnings in
944.87s (0:15:44)`. Required Torch and PostgreSQL tests were enabled; `pip check`
reported no broken requirements. The skip is the optional external AASIST reference
parity test; warnings concern multiprocessing/fork in training tests.

Codex independently inspected the saved XML: 3,006 tests, zero failures, zero errors,
one skip. XML SHA-256: `7b3e9611c0c3ea91f939d5895e91238bc46384e51475a45915c1fa6ff9bc4406`.
Evidence remains outside the repository in
`live-contract-followup-check/vsd-live-review-ba7858d86f/`.

PR #225 merged while verification ran. The branch subsequently merged `main`
`ec64271`, preserving its Entries 280–282 before Entry 283 and keeping both changelog
updates. The only new changes beyond that main are the five review documents.
The full result belongs to the exact commit above; final-head CI is still required.
No WebSocket implementation, live microphone or production acceptance was tested here.
