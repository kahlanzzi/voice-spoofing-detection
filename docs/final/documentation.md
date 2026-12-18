# Documentation index

**Snapshot:** 2026-12-18 · Full index of every document: [`../README.md`](../README.md)

This page lists the documents a reader needs, grouped by who they are for. AI tools drafted parts of most
documents; a named team member reviewed and corrected every one before merge
([AI usage reflection](../ai-usage-reflection.md)).

## For everyone

| Document | Content |
|---|---|
| [README](../../README.md) | What the system does and does not do, a system diagram, how to run it locally, how accounts and secrets are created (no credentials are stored in the repository), tests, production, repository layout |
| [User guide](../user-guide.md) | How an analyst uses the web app: sign in, analyse a recording, read the result, history and notes, flagged reviews, live check, what the result does not prove |
| [Report](../report/README.md) | The final report, one part per owner: data (B), models (C, Track V), stages 13–16, product (E), load test (P4) |

## API documentation

| Document | Content |
|---|---|
| [API design](../api_design.md) | The contract: principles, every endpoint, request and response shapes, the error codes, storage, the analyzer interface and configuration |
| [OpenAPI description](openapi.json) | OpenAPI 3 file generated from the FastAPI app (8 HTTP paths). The live WebSocket `GET /api/live` is not expressible in OpenAPI; it is specified in API design §4.9. FastAPI's own `/docs` page is not served in production (API design §2). |
| [Live contract review](../live_contract_review.md) | The consumer review of `/api/live` and its open findings |

To regenerate `openapi.json` from the code (Python environment of the README):

```bash
VSD_SIGNIN_HMAC_KEY=$(openssl rand -hex 32) python -c "import json; from api.main import app; print(json.dumps(app.openapi(), indent=2, ensure_ascii=False))" > docs/final/openapi.json
```

## For developers

| Document | Content |
|---|---|
| [AGENTS.md](../../AGENTS.md) | Project brief and hard rules, read first by people and AI tools |
| [CONTRIBUTING.md](../../CONTRIBUTING.md) | Branches, commits, pull requests, reviews, AI use, code style |
| [Setup guide](../setup.md) | Local, Docker, real-model stack, database, nginx, Colab, W&B, datasets, tests and CI |
| [Architecture](../architecture.md) | Components, data flow and the main diagram |
| [Decisions](../decisions/README.md) | Decision register (D1–D75) and the ADRs |
| [Stage briefs](../stages/README.md) | One brief per stage: what it did, why, what can be claimed, how to verify it |
| [Implementation guides](../README.md#implementation-guides) | Caches, baseline, CNN and v2 training, risk policy, evaluation harness, bundle, score files |
| [Releases](../releases.md) | Every production release: tag, commit, image digests, deploy window, checks, rollback |
| [Project log](../project_log.md) | Append-only history, open items and current status |
| [Changelog](../CHANGELOG.md) | What changed, by category |
| [UML package](../uml/README.md) | Use-case, class, sequence, component and deployment diagrams with sources |

## Ethics and AI usage

| Document | Content |
|---|---|
| [AI ethics and usage reflection](../ai-usage-reflection.md) | Where AI was used, human review, recorded corrections, privacy and data rules, bias and harm, licensing, academic integrity |
| [Threat model](../threat_model.md) | Deployment scenario, attack classes, maximum claims, threats to the system, the oracle residual risk |

## Course deliverables

The requirement map for this submission is [README.md](README.md) in this folder; the midterm
deliverables are in [`../midterm/`](../midterm/).
