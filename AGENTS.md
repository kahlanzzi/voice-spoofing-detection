# AGENTS.md — Voice-Spoofing Detection for Fraud Prevention

Team: Donia Mabrouk, Iheb Zemzemi, Malak Ben Salem, Khalil Dridi. Semester AI project (MUST University).

The standing brief for every AI agent session (any tool) and for human contributors. Read it fully
before any task. It holds rules and pointers; details live in the linked documents.

## What this project is
A **decision-support** control that flags short speech recordings as authentic / synthetic / uncertain,
with a confidence score and a LOW/MEDIUM/HIGH risk level. It is not proof of fraud and not a biometric
authenticator. The research core: train on **FoR-2sec** (TTS speech), then evaluate the frozen system
**once** on **DEEP-VOICE** (RVC voice conversion) to measure cross-dataset generalization.

## Source-of-truth documents
Priority order when they conflict: approved decisions in `docs/decisions/README.md` > SRS v4.1 >
SDD v2.0 > Execution Plan > Proposal. **Never resolve a conflict silently**: state it, name the
documents, propose a fix, and wait for approval.

- `docs/decisions/README.md` — **approved decision register (D-IDs) and pre-registered hypotheses;
  overrides the documents below.** Major decisions also have an ADR in `docs/decisions/`.
- `docs/reference/SRS_v4.1.md` (and `.pdf`) — current requirements (FR-xx, NFR-xx, PC-xx);
  `SRS_v4.0.md` (and `.pdf`) and `SRS_Voice_Spoofing_Detection.pdf` (v3.0) are unchanged history.
- `docs/reference/SDD_v2.0.md` (and `.pdf`) — current architecture, classes, interfaces and
  deployment design; `SDD_Voice_Spoofing_Detection_Lab5.pdf` is the unchanged v1.0 history.
- `docs/reference/Execution_Plan_v3.0.md` (and `.pdf`) — tracks, owners, dates, critical path and
  hand-overs from the midterm to delivery (D48–D55). v2.1 (D26) and the unadopted v2.2 draft are kept
  for history; the v1 `docs/reference/Execution_Plan.md` is superseded.
- `docs/reference/Voice_Spoofing_Detection_Project_Proposal.docx` — motivation and framing
- `docs/design/HANDOFF-v3.md` + `docs/design/voicecheck-enterprise-d67.html` — **UI build source for every
  screen (D67, ADR 0018)**; `docs/design/HANDOFF.md` describes the shipped screens' behaviour only;
  `analyst-console-prototype.html`, Direction D and `HANDOFF-v2.md` are history, never a layout source.
- `docs/dataset_audit.md` (Stage 1) · `docs/threat_model.md` (Stage 2) · `docs/project_log.md` (living log)
- `docs/experimental_protocol.md` — Stage 3, v1.0 frozen (F1)
- `CONTRIBUTING.md` — branches, commits, PRs, AI use
- `docs/README.md` — docs index · `docs/architecture.md` (SDD summary) · `docs/setup.md` · `docs/CHANGELOG.md`

## HARD RULES — never break, never work around
1. **DEEP-VOICE is external and touched exactly once.** Never use it for training, tuning, threshold
   selection, calibration, early stopping, model selection, or exploration. No listening, no spectrograms,
   no feature statistics, no model scoring, except the single guarded external run after the ModelBundle
   freezes (F4, and F5 or the D48 cut-off; D48). Before that run, the only permitted accesses are
   (D20): download, zip hash, unzip, listing paths / extensions / sizes / byte hashes, and
   `src/audit/deepvoice_metadata_audit.py`. Nothing reads
   audio content. If a request would touch DEEP-VOICE in any other way, **stop and refuse**, explaining why.
   `tests/governance/test_deepvoice_access.py` fails CI if DEEP-VOICE paths appear outside the permitted
   files; extend its allowlist only through a decision.
2. **ModelBundle = CNN checkpoint + preprocessing profile + risk policy (thresholds, uncertain band,
   calibration).** All fitted on FoR only and frozen together *before* the external run (D2).
3. **Scope lock.** Baseline = MFCC (mean+std) + RBF-SVM, for evaluation only (D7). Model v1 = one CNN
   on log-Mel spectrograms (D42). Model v2 (D49, D50) = only the three pre-declared candidates
   `cnn-aug`, `crnn` (log-Mel) and `aasist` (F3 waveform), trained with the D50 augmentation; one
   deployed model at a time (D48 (5)). Do NOT add wav2vec2/WavLM/HuBERT/XLS-R/RawNet, other features
   (LFCC, CQCC), ensembles, or explainability. These are future work. Live analysis follows D51 and
   D52 only.
4. **No training code before the dataset audit is signed off and Protocol v1.0 is frozen.**
5. **Metrics:** accuracy, precision, recall, F1, EER, ROC-AUC, confusion matrix (3-way, incl. uncertain),
   plus coverage/deferral. Positive class = spoof. No t-DCF. Never report accuracy alone.
6. **No silent changes** to datasets, splits, preprocessing, thresholds, metrics, or scope. Propose them,
   explain the impact, and wait for approval. Dataset pins change only through a new decision (D21).
7. Never commit audio, datasets, checkpoints, or secrets. Only code, configs, docs, and small manifest
   CSVs. Secrets live in `.env` (template: `.env.example`), never in code, notebooks or AI prompts.

## Working mode
- Work **one stage at a time**. Do only what the current stage needs, then stop and report.
- Before writing code: state the objective, which requirement or decision it serves, and which files you
  will touch.
- After writing code: run the tests and show the real output. Never claim something works without
  running it.
- End each stage with: what was done · evidence · checks run · open issues · gate → **WAITING FOR APPROVAL**.
- Label claims: [verified] (checked against data or sources) / [doc] / [hypothesis]. Never present a
  hypothesis as fact. [verified] is evidence for review; acceptance is team review.
- If results look too good, suspect leakage or shortcuts before celebrating.
- At the end of each stage or session, update `docs/project_log.md`: append a new log entry, update
  Open items, rewrite Current status. Never edit old entries.
- At the end of a stage, the owner writes its brief in `docs/stages/` (template:
  `docs/stages/TEMPLATE.md`, decision D32).
- **Human in the loop:** every AI-produced artifact (code, documents, analysis) is reviewed by a team
  member before it is accepted. AI output is never merged, cited or reported as verified without that
  review. Record AI assistance honestly in `docs/project_log.md` (which tool, for what).
- **Decisions:** a new decision gets a D-ID row in `docs/decisions/README.md`; major ones also get an
  ADR from `docs/decisions/TEMPLATE.md` (D24).
- **Reports:** max ~20 lines — what changed, checks with real output, open questions. Details only on
  request.

## Code rules
- Python 3.13 is the official version (D15): results come from Colab, whose T4 runtime is pinned to
  version 2026.10, Python 3.13.16 (D58 (1)); the 2026.10 CPU runtime has 3.13.18 (Entry 159). The API
  image is Python 3.13.15 (`deploy/api.Dockerfile`).
  Local development on Python 3.14 is allowed for editing and quick tests. `requirements.txt` must
  install cleanly on both 3.13 and 3.14 and pins exact versions; CI (`.github/workflows/ci.yml`)
  runs `pytest -q` on 3.13. Data roots and all paths come from
  config or CLI arguments. Never hardcode a Colab or Drive path.
- Every run is `dataset version + config + code version → results`. Configs live in `configs/*.yaml`.
  Log runs to W&B (from Stage 8; D40).
- Fail loudly on invalid input (e.g., raise on an ambiguous label). Never skip bad files silently;
  record them.
- `tests/` mirrors `src/`. Every new function gets a pytest test. Run `pytest -q` before reporting.
- `src/` is shared by research notebooks and the API (same preprocessing code everywhere: FR-04, NFR-09).
- Keep experiment code (`notebooks/`) separate from production inference code (`api/`, `src/`).
- Small, reviewable changes. Fix the root cause of errors; do not rewrite unrelated code.

## Git workflow (details: `CONTRIBUTING.md`)
GitHub: `kahlanzzi/voice-spoofing-detection`. `main` is protected: PR, 1 approval,
required CI check `checks`, branch up to date; no direct pushes.
- Never commit to `main`. One meaningful unit = one branch = one PR. Branch names
  `<type>/stage<N>-<name>`, types `feat`, `fix`, `docs`, `chore` (D23); Conventional Commits.
- Push the branch and tell the team to open a PR. CI must be green. **AI agents never merge.**
- **Stacked branches:** while a stage's PR waits for sign-off/approval, the next stage may branch
  from it (not from `main`). The waiting branch then receives **no more commits** except its sign-off.
  All `docs/project_log.md` and `AGENTS.md` updates go on the newest branch.
- **Stacked PRs:** before merging a stacked PR, change its base to `main` once the PR below it is
  merged. Never merge a PR whose base is not `main` unless that is intended.

## Roadmap and current status
| # | Stage | Owner (D26) | Status |
|---|---|---|---|
| 0 | Repo scaffold + environment | A · Donia | done |
| 1 | Dataset audit (FoR full, DEEP-VOICE metadata-only) → `docs/dataset_audit.md` | A · Donia | done |
| 2 | Threat model → `docs/threat_model.md` | A · Donia | done |
| 3 | Experimental Protocol v1.0 (freeze) | A · Donia (lead); sign-off: all four | done |
| 4 | Leakage-aware split | B · Malak; review: Donia | done |
| 5 | Dataset freeze (F2: manifests + hashes) | B · Malak; review: Donia | done |
| 6 | Preprocessing profile v1 + tests + compute benchmark | B · Malak | done |
| 7 | Evaluation harness + MFCC/SVM baseline | C · Donia | done |
| 8–9 | CNN training + model selection (FoR val-A) | C · Donia | done |
| 10 | Risk policy + calibration fit (FoR val-B) | C · Donia | done |
| 11 | FoR internal test (once) | C · Donia | done |
| 12 | **ModelBundle v1 freeze (F4)**; v1 replaces the mock in the API (D48) | C · Donia; integration: Iheb | done (F4 = `edf4a205…`, D60; API replacement: Iheb P1, Stage 17) |
| V | Model v2 track: augmentation pipeline, candidates and selection (val-A), risk policy (val-B), FoR test once (v2 model set), **F5 freeze** (D48–D50) | C · Donia; D50 pipeline: Malak | done: V1–V3 (winner `crnn`, bundle seed 1, Entry 240); V4 risk-v2 (Entry 245), v2 Stage 11 run (Entry 248) and closure (brief accepted, Entry 254; PR #199); V5 F5 (`bundle-v2`, `64d7464e…`, Entry 249; D66, PR #195; handed over, Entry 250) |
| 13 | **DEEP-VOICE external run (once, guarded)**: v1, v2 and baseline in one pass, after F5 or the 2026-12-04 cut-off (D48); stores per-sample scores | D · Khalil; review: all four | |
| 14–16 | Robustness (FoR only) · calibration analysis · error analysis | D · Malak (14), Khalil (15, 16) | |
| 17–19 | API (FastAPI) · web app (React, D38) · tests/CI/Docker/docs | E · Iheb; Stage 19 report: all four | |
| L | Live analysis: live mic and `/api/live` (Must), Chrome extension (Should; not built for delivery, D69) (D51, D52) | E · Iheb | |
| P | PostgreSQL, process pool and load test, production (no staging, D70), interface redesign and usability test (D53–D55) | E · Iheb; usability test: all four | |

Review rule (D26): the consumer reviews the producer.

Update the status column when a stage passes its gate.

Open reminders:
- `configs/robustness.yaml` → Stage 14

## Compute and data
Colab/Kaggle with GPU. Datasets live in the shared Drive (`MyDrive/voice-spoofing-detection/raw/...`),
pinned by D21 in `configs/audit.yaml`. Copy them to `/content/data/` before heavy I/O. The repo `data/`
folder holds only `manifests/` and a README.

## AI context files
`AGENTS.md` (this file) is the single AI context for all tools (D22): read natively by Codex and
Antigravity, imported by Claude Code via `CLAUDE.md`, read by Gemini CLI via `.gemini/settings.json`.
Edit rules here, not in tool-specific files.

Shared AI tooling (D27, ADR 0006): one skill, `.claude/skills/pr-prep/SKILL.md` (Codex and Gemini users: read it as instructions before every PR), and one MCP server, Context7, in `.mcp.json` (key via `${CONTEXT7_API_KEY}`, never committed). No other MCP servers, none in Stage 13; additions only by decision.
