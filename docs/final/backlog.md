# Final requirement backlog

**Snapshot:** 2026-12-18, at the feature freeze · **Requirements source:** SRS v4.1
([`../reference/SRS_v4.1.md`](../reference/SRS_v4.1.md)) as amended by the decision register
([`../decisions/README.md`](../decisions/README.md); register > SRS > SDD, `AGENTS.md`) · **Midterm
version:** [`../midterm/backlog.md`](../midterm/backlog.md) (SRS v3.0, 7 Nov)

This backlog gives every SRS v4.1 requirement its user story, acceptance criterion, MoSCoW priority and
status at delivery, with the evidence for that status. It adds no requirement. Priorities are copied from
the SRS. Where a later decision changed a requirement, the decision is named.

## Status legend

| Status | Meaning |
|---|---|
| **Done** | The acceptance criterion is supported by merged evidence. |
| **Done, with limitation** | Met, with a recorded limitation named in the row. |
| **Partial** | Part of the criterion is met; the row says which part is not. |
| **Not met** | Attempted; the criterion was not achieved; the row gives the reason. |
| **Not built (decision)** | Removed from delivery by an approved decision. |
| **Superseded (decision)** | Replaced by a later approved decision; the row names what was built instead. |
| **Respected** | A Won't-have item that was not built. |

## How the requirements were elicited and validated

The requirements grew through four SRS versions (v3.0 at the midterm, v4.0 and v4.1 after it), each
reviewed by the team in a pull request, and changed afterwards only by numbered decisions. The main
inputs were the project proposal, the professor's feedback (for example, the 25 Nov message that made
staging optional, D70), the dataset audit and the threat model.

AI assistants (Claude, Claude Code, Codex) drafted and cross-checked requirement text, user stories and
traceability tables; a named team member reviewed every draft before it was merged
([AI usage reflection](../ai-usage-reflection.md) §1–§2). The repository does not keep the individual
prompts used for the SRS. This final backlog was compiled with Claude (chat) from SRS v4.1 and the
repository, with this instruction:

> For every requirement in SRS v4.1 (FR, NFR, PC, WH), give a one-line user story, the short acceptance
> criterion, the SRS priority, and the status at delivery, using only merged evidence (decisions, log
> entries, PRs, result files). Name the decision when a requirement was changed or cut. Do not mark a
> requirement Done without evidence.

Donia reviewed each row against the repository before merge.

## Summary

| Group | Items | Done (incl. with limitation) | Partial | Not met | Not built / superseded |
|---|---:|---:|---:|---:|---:|
| Functional (FR-01–FR-32) | 32 | 25 | 2 | 2 | 3 (FR-26 not built; FR-08, FR-30 superseded by D67) |
| Non-functional (NFR-01–NFR-20) | 20 | 18 | 2 | 0 | 0 |
| Project constraints (PC-01–PC-19) | 19 | 19 | 0 | 0 | 0 |
| Won't have (WH-01–WH-07) | 7 | 7 respected | | | |

The two **Not met** items are the external evaluation (FR-15, FR-16): the single DEEP-VOICE run was
declared invalid (D74). The **Partial** items name the missing part.

## Functional requirements

| ID | Pri. | User story | Acceptance criterion (short) | Status at delivery | Evidence |
|---|---|---|---|---|---|
| FR-01 | Must | As an analyst, I submit one recording from the web app. | One request and one visible result per valid upload; invalid files rejected with a reason. | Done | Checklist A1–A9 (Entry 359); report §E.2.3 |
| FR-02 | Must | As an API client, I submit audio to `POST /api/analyses`. | The approved structured contract is returned; web and API share one server path. | Done | [`api_design.md`](../api_design.md) §4.3; API tests |
| FR-03 | Must | As a submitter, I get a structured reason for bad input. | Unreadable, unsupported, oversize, over-long or malformed input is refused before inference. | Done | §4.3 steps 1–5c; Entry 320; checklist A4–A8 |
| FR-04 | Must | As the system, I prepare all audio with the frozen F3 profile. | Training, evaluation, upload and live use the profile bound in the bundle; a mismatch refuses. | Done | D39, D52 (1); [`model_bundle.md`](../model_bundle.md) |
| FR-05 | Must | As an analyst, I receive exactly one verdict. | `authentic`, `synthetic` or `uncertain` under the frozen rule. | Done | D63; API tests |
| FR-06 | Must | As an analyst, I see the calibrated synthetic score. | `spoof_probability` = unrounded mean of kept-window `p`. | Done | D63, Entry 256; checklist R4 |
| FR-07 | Should | As an analyst, I see a LOW/MEDIUM/HIGH risk level. | From the frozen, versioned risk policy. | Done | Risk policy `risk-v2`; checklist R1 |
| FR-08 | Must | As an analyst, the result shows verdict, score, risk, policy context and notice together. | Direction D result screen (HANDOFF-v2). | Superseded (decision): built as the D67 Enterprise result | D67, ADR 0018; checklist R1–R6 |
| FR-09 | Must | As the system, I store one metadata record per analysis, never audio. | No raw audio or file name; windows stored. | Done | §7; checklist A2 |
| FR-10 | Should | As an analyst, I review history with filters and pages. | Newest first, filters, paging, empty/loading/error states. | Done, with limitation: `/history/<invalid>` showed a JSON 404 on `v0.3.1` (fix on `main`) | Checklist H1–H6; Entry 359 |
| FR-11 | Could | As an analyst, I save, edit or remove a note beside a result. | The note is stored beside the immutable result with its saver. | Done | Checklist R8–R10 |
| FR-12 | Must | As a researcher, one harness evaluates baseline, v1 and v2. | Same units and stored-score columns. | Done | [`evaluation_harness.md`](../evaluation_harness.md); Stage 11 |
| FR-13 | Must | As a reviewer, reports give the full metric set. | EER, ROC-AUC, accuracy, precision, recall, F1, three-way confusion, coverage, CIs. | Done | [`results/`](../results/); D57 |
| FR-14 | Must | As a reviewer, every result names its data, model, commit and seed. | Provenance on every result. | Done | Stage 11/14 reports; run registry |
| FR-15 | Must | As a researcher, frozen models are scored on DEEP-VOICE exactly once. | One joint run; a second refused. | **Not met**: the one run was declared invalid (approval and command not preserved); no rerun allowed | D74, ADR 0021; Entries 354, 357 |
| FR-16 | Must | As a reviewer, the external report shows in-domain vs external gaps. | Gaps, paired comparisons, limits. | **Not met**: no accepted external result; the disposition is reported instead | [`../report/stage13.md`](../report/stage13.md) |
| FR-17 | Must | As a researcher, Stage 14 runs the degradation grid once per model set. | Pre-declared grid, clean scores reused. | Done | Stage 14 v1 and v2 (Entry 349) |
| FR-18 | Must | As a reviewer, Stage 15 reports calibration from stored scores. | ECE and diagrams, no retuning. | Done, with limitation: FoR only (no external scores, D74) | Entry 344 |
| FR-19 | Should | As a reader, a missing result is said to be missing. | "Not yet available", no invented result. | Done | Stage 13 report and brief |
| FR-20 | Should | As an operator, I review service state without sensitive content. | Status and log summaries. | Partial: System status page built; no log-summary view | `/status`; checklist Y1 |
| FR-21 | Must | As an administrator, I manage analyst accounts. | Admin-created accounts, sign-in, who-am-I, sign-out, expiry, disable/enable, unlock, password reset. | Done | `python -m api.admin` (create-account, set-password, disable, enable, unlock); D47; checklist S1–S7, N11–N12 |
| FR-22 | Must | As an analyst, I start and stop live microphone analysis. | Explicit Start/Stop, listening state, permission errors, consent text. | Done | Entry 351; checklist L1–L10 |
| FR-23 | Must | As the system, `/api/live` returns one update per window. | Authenticated PCM stream, D63 window envelope. | Done | Entry 296, §4.9 |
| FR-24 | Must | As the system, live analysis applies the D52 rule. | Remainder dropped, no-speech windows shown, warm-up of 3 windows. | Done | D52; checklist L3–L4 |
| FR-25 | Must | As the system, each live session leaves one record without audio. | Start/end, counts, verdict, versions, latency. | Done | Schema 0003 `live_session` |
| FR-26 | Should | As an analyst, a Chrome extension captures tab audio. | Tab capture after a user action. | Not built (decision) | D69 (1) |
| FR-27 | Must | As a researcher, v2 trains with train-only augmentation. | D50/D56 families, equal for REAL/FAKE. | Done | [`augmentation.md`](../augmentation.md); Track V |
| FR-28 | Must | As a researcher, v2 is selected from three candidates by D49. | Mean val-A EER over S, no test data. | Done | [`v2_training.md`](../v2_training.md); Entry 240 |
| FR-29 | Must | As the system, F4 and F5 are verified before they replace the previous model. | Bundle loader verification; test results never choose. | Done | D60, D66; Entry 261 |
| FR-30 | Must | As an analyst, the UI shows the decision board, Why panel and per-window cells. | Direction D UI. | Superseded (decision): built as D67 Enterprise; R5 silent-window marker not verified on production | D67; checklist R1–R6 |
| FR-31 | Should | As an analyst, I see service status and aggregate statistics. | Status and stats views with mock/real provenance. | Done, with limitation: Overview has fixed periods, no period switch (Entry 287 (1)) | Checklist O1–O5, Y1 |
| FR-32 | Must | As the team, CI/CD builds once and promotes a reviewed tag. | Build once, staging, reviewed release, smoke test, rollback. | Partial: build once, reviewed release tag and digest checks done; staging removed (D70); deploy and smoke checks by hand; the SSH deploy job (D71 (4)) not built | [`releases.md`](../releases.md); D70 |

## Non-functional requirements

| ID | Pri. | Requirement (short) | Status at delivery | Evidence |
|---|---|---|---|---|
| NFR-01 | Should | A documented load test establishes `L_MAX`. | Done, with limitation: run on the production host (D70); `L_MAX` 1.5 s set by judgement after the results | D75; [`p4.md`](../report/p4.md) P4.9–P4.11 |
| NFR-02 | Must | No secrets, session IDs, weights, private paths or stack traces in responses or logs. | Done | §6 error shape; API tests |
| NFR-03 | Must | Upload audio only for its temporary lifecycle; live audio in memory. | Done | §4.3 temp file; D51 |
| NFR-04 | Must | Logs and records hold no audio, password, token, note text or caller PII. | Done | §1, §7; handshake log filter (Entry 296) |
| NFR-05 | Must | Every result states it is decision support, not proof. | Done | Notice field; checklist R3 |
| NFR-06 | Must | Failures are structured; no fabricated or stale verdict. | Done | §6; checklist A6, A8, X4 note |
| NFR-07 | Must | Every result is traceable by ID, time, versions and bundle hash. | Done | §4.3 response; checklist Y1 |
| NFR-08 | Should | Web and API share one input policy; upload and live share one calibration. | Done | §4.3; D52 (1) |
| NFR-09 | Should | Model, profile, calibration and policy verified as one bundle. | Done | [`model_bundle.md`](../model_bundle.md); D66 |
| NFR-10 | Must | A new user runs the app from the README without code changes. | Done | Root README; fresh-clone check (Entry 148) |
| NFR-11 | Must | Required CI runs Python, web, e2e and governance tests before merge. | Done | `.github/workflows/ci.yml`; branch protection |
| NFR-12 | Must | Argon2id, hashed server-side sessions, secure cookies, Origin checks, lockout. | Done | D47, ADR 0011; report §E.5 |
| NFR-13 | Must | Live capture only after user action, with consent guidance, no audio kept. | Done | Checklist L1–L2, L5 |
| NFR-14 | Must | Inference in a bounded process pool; full capacity refused with retry guidance. | Done, with limitation: the full-pool path was not observed in production | D53 (2), Entry 214; P4.11 |
| NFR-15 | Must | One torch thread per worker; K, L, timeouts, `L_MAX` from a load test. | Done (on the production host, D70) | D75 |
| NFR-16 | Must | PostgreSQL behind the repository interface, with migrations and CI tests. | Done | D53 (4), Entry 207 |
| NFR-17 | Must | Separate secrets per environment, immutable images, HTTPS, health and smoke checks. | Partial: dev and production only (D70); HTTPS through Funnel; smoke checks by hand | D70, D71; Entry 342 |
| NFR-18 | Must | axe and 390 px checks pass; moderated usability test with SUS. | Partial: axe and 390 px checks passed; usability evidence not obtained (D55 (4) not met) | Entry 246; report §E.3 |
| NFR-19 | Must | No extension before its security design is approved. | Done (no extension built) | D69 (1) |
| NFR-20 | Must | Only synthetic or demo audio and test accounts (production, D70 (4)). | Done, with limitation: two real-voice uploads during checks, recorded and decided | Entries 343, 359 |

## Project constraints

| ID | Pri. | Constraint (short) | Status | Evidence |
|---|---|---|---|---|
| PC-01 | Must | Dataset audit and licence evidence before use. | Done | [`dataset_audit.md`](../dataset_audit.md) |
| PC-02 | Must | Group-aware FoR split; F2 never silently changed. | Done | Stage 4–5; report Part B |
| PC-03 | Must | Training, selection and calibration on permitted FoR train/validation data only. | Done | Stages 8–10; Track V |
| PC-04 | Must | A complete bundle freezes before any test or external claim. | Done | F4 (D60), F5 (D66) |
| PC-05 | Must | DEEP-VOICE scored in exactly one run; no rerun or tuning. | Done (one run; declared invalid; no rerun) | D74 |
| PC-06 | Must | D4/D57 metric conventions; no t-DCF. | Done | D57 |
| PC-07 | Must | Every result reproducible from pinned data, config, commit, seed and hashes. | Done | Evidence folders under [`../audit_evidence/`](../audit_evidence/) |
| PC-08 | Should | One deployed model at a time; baseline evaluation-only. | Done | D48 (5) |
| PC-09 | Should | No extension beyond approved D48–D55 scope. | Done | D69 |
| PC-10 | Must | v2 candidates exactly `cnn-aug`, `crnn`, `aasist`. | Done | D49 |
| PC-11 | Must | Train-only augmentation; S fixed with seed 2026; white noise unseen. | Done | D50, H9 (Entry 349) |
| PC-12 | Must | Selection blind to FoR test and DEEP-VOICE. | Done | Entry 240 |
| PC-13 | Must | Stage 13 scores all eligible frozen sets in one pass. | Done (one pass; invalid under D74) | D74 |
| PC-14 | Must | Closed registry purposes; one claim per purpose and model set. | Done | `docs/audit_evidence/run_registry.jsonl` |
| PC-15 | Must | Test results never choose the deployed model. | Done | D48 (5) |
| PC-16 | Must | Live rule uses only frozen parameters; no live threshold fitted. | Done | D52 (8) |
| PC-17 | Must | Augmentation corpora, tools and parameters pinned before v2 training. | Done | Track V V1b–V1c |
| PC-18 | Must | No new speech corpus for v2. | Done | D50 |
| PC-19 | Must | Post-approval changes logged, reviewed, labelled exploratory after test results. | Done | Decision register; project log |

## Won't have (this semester)

| ID | Item | Status |
|---|---|---|
| WH-01 | Native or in-app mobile call capture | Respected |
| WH-02 | Adversarial-evasion or replay-attack defence | Respected (listed as a residual risk) |
| WH-03 | Biometric-authenticator or automatic fraud/blocking claim | Respected (NFR-05 notice) |
| WH-04 | A second external dataset or extra training speech | Respected |
| WH-05 | Native mobile application | Respected |
| WH-06 | Second API host, broker or GPU-by-default | Respected (D53 (5)) |
| WH-07 | Unapproved model families, ensembles, explainability | Respected |
