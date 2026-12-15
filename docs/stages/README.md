# Stage briefs

## Purpose

Execution Plan v2.1 §12: "Everyone should be able to explain the full pipeline end to end, not only
the part they built." A stage brief is a short (2–4 page) explanation of one stage, written by its
owner when the stage closes, so that every member, and the professor, can understand, explain and
re-run any stage without asking its author. Briefs link to the existing documents instead of
copying them. The rule is decision D32 (`docs/decisions/README.md`); the format is
[`TEMPLATE.md`](TEMPLATE.md).

## How briefs differ from the other documents

| Document | Answers | Audience |
|---|---|---|
| Stage brief (`docs/stages/`) | What does this stage do, why, how, what can we claim, how to check it? | Every member, the professor, the Stage 19 report |
| Project log (`docs/project_log.md`) | What happened, when, by whom, with which evidence? (append-only history) | The team and reviewers, following the work over time |
| Decision register (`docs/decisions/README.md`) | Which rule was decided, and is it approved? (D-IDs, hypotheses, ADRs) | Anyone checking whether a choice is allowed |
| Design notes (e.g. `docs/evaluation_harness.md`, `docs/model_bundle.md`) | How exactly is this component built: formats, methods, tests? | Developers who change or use the code |

## Process

1. **Write:** when a stage closes, its owner (D26) writes `docs/stages/stageNN-short-name.md` from
   the template. The brief is part of the stage's definition of done: it is in the closing PR or
   the next one.
2. **Teach-back review:** the reviewer (D26: the consumer reviews the producer) must be able to
   answer the brief's section 7 questions without asking the author. A question they cannot answer
   means the brief is not clear yet: the author revises it before approval.
3. **Weekly sync:** a member who did not write the stage explains it back in 5 minutes; the owner
   only corrects. If they cannot, the brief is revised.
4. **Stage 19:** the final report is assembled largely from the briefs.

## Pipeline overview

The four D26 hand-overs are the labelled arrows.

```mermaid
flowchart LR
  subgraph A["Part A: Foundation (Donia)"]
    S0["0 Setup"] --> S1["1 Dataset audit"] --> S2["2 Threat model"] --> S3["3 Protocol v1.0 (F1)"]
  end
  subgraph B["Part B: Data and preprocessing (Malak)"]
    S4["4 Leakage-aware split"] --> S5["5 Dataset freeze (F2)"] --> S6["6 Preprocessing profile (F3)"]
  end
  subgraph C["Part C: Models (Donia)"]
    S7["7 Harness + baseline"] --> S8["8 CNN training"] --> S9["9 Model selection"] --> S10["10 Risk policy"] --> S11["11 FoR test"] --> S12["12 Bundle freeze (F4)"]
  end
  subgraph D["Part D: Evaluation (Khalil, Malak)"]
    S13["13 External run (once)"]
    S14["14 Robustness"]
    S15["15 Calibration analysis"]
    S16["16 Error analysis"]
  end
  subgraph E["Part E: Delivery (Iheb)"]
    S17["17 API"] --> S18["18 Dashboard"] --> S19["19 Tests, docs, delivery"]
  end
  S3 --> S4
  S6 -- "B→C: manifests + preprocessing I/O" --> S7
  S12 -- "C→D: bundle + score(audio)" --> S13
  S12 -- "C→E: API response + bundle loading" --> S17
  S6 -- "B→Stage 14: degradations via the same profile" --> S14
  S12 --> S14
  S13 --> S15
  S13 --> S16
```

## Briefs

| Stage | Owner (D26) | Brief file | Status |
|---|---|---|---|
| 0 Repository + environment | Donia | `stage00-setup.md` | accepted (PR #25) |
| 1 Dataset audit | Donia | `stage01-dataset-audit.md` | accepted (PR #25) |
| 2 Threat model | Donia | `stage02-threat-model.md` | accepted (PR #40; D32 teach-back: Khalil for Stage 2; Iheb, Malak and Khalil for Stage 3) |
| 3 Experimental Protocol v1.0 | Donia (lead) | `stage03-protocol.md` | accepted (PR #40; D32 teach-back: Khalil for Stage 2; Iheb, Malak and Khalil for Stage 3) |
| 4 Leakage-aware split | Malak | `stage04-split.md` | accepted (PR #37; D32 teach-back by Donia with AI assistance) |
| 5 Dataset freeze (F2) | Malak | `stage05-dataset-freeze.md` | accepted (PR #37; D32 teach-back by Donia with AI assistance) |
| 6 Preprocessing profile v1 | Malak | `stage06-preprocessing.md` | accepted (PR #37; D32 teach-back by Donia with AI assistance) |
| 7 Evaluation harness + baseline | Donia | `stage07-baseline.md` | accepted (D32 teach-back: Khalil and Iheb, face to face, reported 2026-10-24; confirmed by approval of the docs/stage7-closeout PR) |
| 8 CNN training | Donia | `stage08-cnn-training.md` | accepted (D32 teach-back: Iheb, Malak and Khalil, face to face, 2026-10-26; Donia attended as author, correcting only; no corrections to the brief; confirmed by approval of the docs/stage8-9-closeout PR) |
| 9 Model selection | Donia | `stage09-model-selection.md` | accepted (D32 teach-back: Iheb, Malak and Khalil, face to face, 2026-10-26; Donia attended as author, correcting only; no corrections to the brief; confirmed by approval of the docs/stage8-9-closeout PR) |
| 10 Risk policy + calibration | Donia | `stage10-risk-policy.md` | accepted (D32 teach-back: Iheb, Malak and Khalil, face to face, 2026-10-28; Donia attended as author, correcting only; no corrections to the brief; confirmed by approval of PR #61) |
| 11 FoR internal test | Donia | [`stage11-for-test.md`](stage11-for-test.md) | accepted (D32 teach-back: Khalil, Iheb and Malak, face to face, 2026-11-10; Donia attended as author, correcting only; no corrections to the brief; confirmed by approval of the docs/stage11-closeout PR); v2 run (§9): accepted (D32 teach-back: Khalil, Iheb and Malak, face to face, 2026-12-01; no corrections; confirmed by approval of the docs/stageV4-stage11-v2-closeout PR) |
| 12 ModelBundle freeze (F4) | Donia | [`stage12-bundle-freeze.md`](stage12-bundle-freeze.md) | accepted (D32 teach-back: Iheb, Khalil and Malak, face to face, 2026-11-15; Donia attended as author, correcting only; no corrections to the brief; confirmed by approval of the docs/stage12-brief PR) |
| Track V Model v2 (V1–V5) | Donia (lead); V1 Malak | [`trackV-model-v2.md`](trackV-model-v2.md) | draft (in review, Entry 289); the v2 FoR test run is §9 of the Stage 11 brief (accepted) |
| 13 DEEP-VOICE external run | Khalil | [`stage13-external-run.md`](stage13-external-run.md) | D74 approved: invalid run, no accepted external result; three conditional brief reviews recorded, corrections prepared; independent D32 and administrative closure pending |
| 14 Robustness | Malak | v1: [`stage14-v1-robustness.md`](stage14-v1-robustness.md); v2: [`stage14-v2-robustness.md`](stage14-v2-robustness.md) | v1 accepted (D32 teach-back: Donia, 2026-12-05; Entry 274); v2 H9 result reviewed and brief accepted after Donia's independent [D32 teach-back](https://github.com/kahlanzzi/voice-spoofing-detection/pull/285#issuecomment-7736592901), 2026-12-15; FoR-only limits apply |
| 15 Calibration analysis | Khalil | [stage15-calibration.md](stage15-calibration.md) | FoR analysis reviewed; Donia's independent D32 teach-back recorded 15 Dec; revised-head acceptance and merge pending; external analysis unavailable under D74 |
| 16 Error analysis | Khalil | [stage16-error-analysis.md](stage16-error-analysis.md) | FoR/H7/D43 computed; Donia review and independent D32 recorded; accepted base integration and revised-head approval/merge pending |
| 17 API | Iheb | `stage17-api.md` | after the stage closes |
| 18 Dashboard | Iheb | `stage18-dashboard.md` | after the stage closes |
| 19 Tests, docs, delivery | Iheb + all | `stage19-delivery.md` | after the stage closes |
