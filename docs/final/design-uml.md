# Design: UML diagrams

**Snapshot:** 2026-12-18 · **Package:** [`../uml/`](../uml/) (rules, consistency checks and render
commands in [`../uml/README.md`](../uml/README.md)) · **Architecture summary:**
[`../architecture.md`](../architecture.md)

Every diagram has its editable source (PlantUML `.puml` or draw.io `.drawio`) and a matching SVG export
committed beside it. The diagrams reproduce the figures approved in the SRS and SDD, updated only by the
decisions listed in the UML README ("Controlled post-report updates").

## Required diagrams

| Required type | Diagram | What it shows | Source | Image |
|---|---|---|---|---|
| Use-case | SRS v4 use-case model | Analyst, API client, administrator and researcher use cases, including the v4 live-analysis cases | [`use-case-v4.drawio`](../uml/use-case-v4.drawio) | [`use-case-v4.svg`](../uml/use-case-v4.svg) |
| Class | Analysis domain | Detector interface and its CNN, CRNN and baseline realisations, the ModelBundle, preprocessing profile and risk policy | [`class-analysis.puml`](../uml/class-analysis.puml) | [`class-analysis.svg`](../uml/class-analysis.svg) |
| Class | Evaluation and governance | Evaluation harness, run registry, External Test Guard, experiment tracking | [`class-evaluation.puml`](../uml/class-evaluation.puml) | [`class-evaluation.svg`](../uml/class-evaluation.svg) |
| Class | Operational data | Accounts and sessions, immutable analysis records, notes, live-session metadata (no audio) | [`class-operational-data.puml`](../uml/class-operational-data.puml) | [`class-operational-data.svg`](../uml/class-operational-data.svg) |
| Sequence (1) | UC-01 Analyse audio | Upload → `POST /api/analyses` → validation → detector → risk policy → stored record → `201` | [`sequence-uc01-analysis.puml`](../uml/sequence-uc01-analysis.puml) | [`sequence-uc01-analysis.svg`](../uml/sequence-uc01-analysis.svg) |
| Sequence (2) | Live analysis | `/api/live` handshake checks, `start`/`ready`, ordered window updates, `final` after Stop, one metadata record | [`sequence-live-analysis.puml`](../uml/sequence-live-analysis.puml) | [`sequence-live-analysis.svg`](../uml/sequence-live-analysis.svg) |
| Sequence (3) | UC-08 External generalisation test | The guarded one-time external run through the External Test Guard and run registry | [`sequence-uc08-external-test.puml`](../uml/sequence-uc08-external-test.puml) | [`sequence-uc08-external-test.svg`](../uml/sequence-uc08-external-test.svg) |
| Component | Online component view | Web app, nginx, API gateway, analysis service, store; the web app reaches detector logic only through the API | [`component-online.puml`](../uml/component-online.puml) | [`component-online.svg`](../uml/component-online.svg) |
| Component | Research component view | Dataset manager, training, evaluation, External Test Guard, shared core | [`component-research.puml`](../uml/component-research.puml) | [`component-research.svg`](../uml/component-research.svg) |
| Deployment | Runtime deployment | Dev and production (no staging, D70), the reviewed release gate, one production Compose project behind Tailscale Funnel | [`deployment-runtime.puml`](../uml/deployment-runtime.puml) | [`deployment-runtime.svg`](../uml/deployment-runtime.svg) |

Two further files are kept for history or future work and are **not** part of the delivered design:
the SRS v3.0 use-case model ([`use-case.drawio`](../uml/use-case.drawio)) and the Chrome-extension relay
sequence ([`sequence-extension-relay.puml`](../uml/sequence-extension-relay.puml)), cut by D69 (1).

## How the diagrams were made

The diagrams were reconstructed from the approved SRS and SDD figures as text sources, so that each change
is reviewable in a pull request. A first AI-drafted set showed an implementation view instead of the
approved figures; it was replaced with source-faithful diagrams and visually rechecked before PR #70
([AI usage reflection](../ai-usage-reflection.md) §3). Later decisions were applied only as the controlled
updates listed in the UML README.

To render and check the PlantUML sources, see "Render and validate" in
[`../uml/README.md`](../uml/README.md).
