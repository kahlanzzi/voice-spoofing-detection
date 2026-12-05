# L1 consumer review — Live Check

Date: 2026-12-05. Prepared for Khalil Dridi, the Live Check consumer; API owner: Iheb Zemzemi.
Base: `84754dc66fd1a98af5cf36f38bd969a12ec24261` (PR #216).
Updated onto `009d3b9` after PR #217, preserving its deterministic Stage 13 config validation.
AI assistance: Codex read the contract and decision records and drafted this review.
Status: recommendations for human review, not team approval or proof of implementation.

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
