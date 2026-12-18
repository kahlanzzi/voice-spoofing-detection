# Documentation

Use this index to find setup instructions, project rules, component guides, evidence and
course deliverables. Sections below group the existing documents; file locations are unchanged.
Project rules live in [AGENTS.md](../AGENTS.md).

## Quick navigation

- [Start here](#start-here)
- [Requirements, decisions and project history](#requirements-decisions-and-project-history)
- [Implementation guides](#implementation-guides)
- [API, interface design and UML](#api-interface-design-and-uml)
- [Results and audit evidence](#results-and-audit-evidence)
- [Course deliverables (final and midterm)](#course-deliverables-final-and-midterm)
- [Current status](#current-status)

## Start here

| File | What goes here | Update when… |
|---|---|---|
| [user-guide.md](user-guide.md) | How analysts use the web app: sign in, analyse, read a result, notes, History, Flagged reviews, Live check | a screen or its wording changes |
| [setup.md](setup.md) | Full steps to run the project locally and in Colab | the setup steps change |
| [releases.md](releases.md) | Production releases: tag, commit, images, deploy window and checks | a release is tagged or deployed |
| [architecture.md](architecture.md) | Summary of the SDD: components, data flow, diagram | the structure changes |
| [stages/](stages/) | Stage briefs (D32): one short explanation per closed stage, from `stages/TEMPLATE.md` | a stage closes |
| [report/](report/) | Final report sections (Stage 19), one file per owner's part, written from the stage briefs; writing rules in `report/README.md` | an owner drafts or revises a section |

## Requirements, decisions and project history

| File | What goes here | Update when… |
|---|---|---|
| [reference/](reference/) | Version index plus current and historical SRS, SDD, Execution Plan and Proposal | a versioned document pair is added |
| [decisions/](decisions/) | Decision register (`README.md`, D-IDs, hypotheses) + ADRs for major decisions | a decision is made |
| [experimental_protocol.md](experimental_protocol.md) | Stage 3 Experimental Protocol (v1.0, frozen (F1)) | only by a new decision (§12 change control) |
| [threat_model.md](threat_model.md) | Stage 2 threat model (v1.0 reviewed) | threats or claims change |
| [project_log.md](project_log.md) | Living log: one entry per stage/session, Open items, Current status | a stage or session ends (append-only) |
| [CHANGELOG.md](CHANGELOG.md) | Human-readable history of what changed | behavior changes |

## Implementation guides

| File | What goes here | Update when… |
|---|---|---|
| [feature_cache.md](feature_cache.md) / [logmel_cache.md](logmel_cache.md) | Verified MFCC and log-Mel cache formats, provenance and deterministic output rules | cache implementation changes |
| [baseline.md](baseline.md) | MFCC/SVM baseline (Stage 7, evaluation only): scaler, NumPy scorer, non-pickle artifact | a baseline step is added |
| [baseline_run.md](baseline_run.md) / [risk_run.md](risk_run.md) | Existing research-run orchestration and reproduction instructions | an approved runner changes |
| [cnn.md](cnn.md) | D42 CNN (Stage 8): model, train-only normalization, seeding, safetensors checkpoint | a CNN step is added |
| [cnn_training.md](cnn_training.md) | CNN training (Stage 8): configs/cnn.yaml drift guard, D42 early stopping, W&B allow-list, D30 search and selection | the training loop, search or W&B logging changes |
| [risk_policy.md](risk_policy.md) | Risk policy (Stage 10): band rule in the core, Platt calibration, ... | a risk-policy step is added |
| [evaluation_harness.md](evaluation_harness.md) | Shared metrics module (EER, ROC-AUC, ...): conventions, methods, tests | a harness step is added |
| [clip_scores.md](clip_scores.md) | Per-clip score files (Stage 11, D41/D45): CSV + sidecar format, applicability per model role, FoR test-split access guard | the score format or the guard changes |
| [stage11_run.md](stage11_run.md) | Stage 11 runner (D46): the one FoR test run in two phases (claim: checks, registry claim, evidence; score: features and scores twice, per-clip files) and its val-A/val-B dry run | the Stage 11 run procedure changes |
| [stage11_report.md](stage11_report.md) | Stage 11 metrics report (D57): integrity checks on the stored run files, D4 metrics per model and subgroup, clustered CIs, H1, H5 and seed rows, JSON + Markdown | the Stage 11 reporting conventions change |
| [stage15_calibration.md](stage15_calibration.md) | Offline Stage 15 calibration from accepted FoR saved scores: ten-bin ECE, reliability diagrams, frozen-band summaries and provenance; no external analysis (D74) | reporting conventions change |
| [stage16_error_analysis.md](stage16_error_analysis.md) | Stage 16 saved FoR score diagnostics: subgroups, confidence and deferral; H7/D43 cue metadata and analysis pending | reporting conventions or remaining evidence change |
| [speaker_analysis.md](speaker_analysis.md) / [speaker_average.md](speaker_average.md) | Per-speaker metrics and speaker-average conventions | reporting implementation changes |
| [synthetic_reporting.md](synthetic_reporting.md) | Synthetic integration and discrimination checks; not real model evaluation | synthetic checks change |
| [model_bundle.md](model_bundle.md) | ModelBundle (Stage 12): format, verifying loader, tests | the bundle format changes |
| [v2_candidates.md](v2_candidates.md) | Model v2 candidates (Track V, D49, D61): cnn-aug, crnn, credited AASIST port, v2 checkpoint, configs/v2_candidates.yaml | a v2 candidate, the v2 checkpoint or its config changes |
| [v2_training.md](v2_training.md) | Model v2 training (Track V, D49, D50, D61): raw train cache, set S format, item-seed rule, training loop and early stopping on M, resumable search, batch-size benchmark | the v2 training data path, S, the search or the benchmark changes |

## API, interface design and UML

| File | What goes here | Update when… |
|---|---|---|
| [api_design.md](api_design.md) | API contract between the backend (`api/`) and the web app (`web/`), Stage 17 (approved in PR #65; implementation partial) | an endpoint, error code or stored field changes |
| [live_contract_review.md](live_contract_review.md) | Khalil's L1 consumer review: PR #218 recommendations plus the 6 Dec source-pinned findings and L1/L2 integration cases | Iheb and the decision owners answer L1-R1/R2/R3; implementation acceptance remains separate |
| [design/](design/) | D67 Enterprise design and [HANDOFF-v3](design/HANDOFF-v3.md), with historical prototypes; not a production React app | approved design or integration decisions change |
| [uml/](uml/) | Canonical midterm UML package: the SRS use-case model and SDD component, class and sequence figures, with editable sources and SVG exports | an approved requirement, decision or source-report figure changes |

## Results and audit evidence

| File | What goes here | Update when… |
|---|---|---|
| [dataset_audit.md](dataset_audit.md) | Stage 1 dataset audit (FoR-2sec full, DEEP-VOICE metadata only) | signed off; changes need a decision |
| [results/](results/) | Recorded baseline/CNN validation and risk-policy results, linked to immutable evidence | new approved results are recorded |
| [audit_evidence/](audit_evidence/) | Machine-generated evidence behind every audit number | the audit is re-run |
| [results/stage14_v1.md](results/stage14_v1.md) | Stage 14 v1 FoR robustness results (H6), accepted after Donia's D32 teach-back (Entry 274) | underlying evidence or interpretation changes |
| [results/stage14_v2.md](results/stage14_v2.md) | Accepted Stage 14 v2 H9 observation on FoR test; results review and D32 teach-back recorded on #285 | underlying evidence or interpretation changes |
| [stages/stage14-v1-robustness.md](stages/stage14-v1-robustness.md) | Accepted Stage 14 v1 hand-off and verification guide | stage procedure or evidence changes |
| [stages/stage14-v2-robustness.md](stages/stage14-v2-robustness.md) | Accepted Stage 14 v2 hand-off and verification guide | stage procedure or evidence changes |

## Course deliverables (final and midterm)

| File | What goes here | Update when… |
|---|---|---|
| [final/](final/README.md) | Final submission: each course requirement (A–F) mapped to its evidence; final backlog, methodology, UML index, implementation and coverage, refactoring, documentation index, OpenAPI file | the submission evidence changes |
| [midterm/backlog.md](midterm/backlog.md) | Team midterm requirement priorities, owners, implemented and pending work | merged implementation evidence changes |
| [refactor-optimization-report.md](refactor-optimization-report.md) / [PDF](refactor-optimization-report.pdf) | Khalil’s Part 6 measured lint cleanup, before/after evidence, merged PRs and review status | evidence or approved refactoring changes |
| [ai-usage-reflection.md](ai-usage-reflection.md) | AI ethics and usage reflection (midterm, updated for the final in §8): tools, human review, corrections, privacy, bias, licensing and academic integrity | AI practices, evidence or course requirements change |
| [setup-report.md](setup-report.md) | Lab 6 setup report with recorded local results and remaining TODOs | the Lab 6 report is written |

## Current status

- **Snapshot (2026-12-18, feature freeze):** production runs `v0.3.1` with the v2 model F5
  ([releases](releases.md)). Stages 0–16 and Track V are accepted or closed; Stage 13's external run is
  invalid with no accepted result (D74). The report is in [report/](report/README.md); open items before
  submission are listed in the project log's [current status](project_log.md).
- The application runs the real model in production and in the local `vsd-real` stack; the default local
  Compose stack and CI use the mock analyzer, labelled as mock everywhere.

## The one rule

> If a change would surprise a teammate who only reads the docs, update the docs in the **same**
> pull request.
