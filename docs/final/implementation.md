# Implementation: code style, tests, coverage and CI

**Snapshot:** 2026-12-18 · **Sources:** [CONTRIBUTING.md](../../CONTRIBUTING.md),
[`../setup.md`](../setup.md) "Tests and CI", `.github/workflows/ci.yml`, `pytest.ini`, `web/package.json`

## Code style

| Area | Rules | Enforced by |
|---|---|---|
| Python (`src/`, `api/`, `tools/`, `tests/`) | PEP 8 naming and layout; type hints on public functions; module docstrings that cite the decision or contract they implement; exact dependency pins (`requirements*.txt`); Python 3.13 (D15); no dataset, audio or secret in the repository (`AGENTS.md` hard rules) | [`ruff.toml`](../../ruff.toml): Ruff with the midterm rules (E4/E7/E9/F), lint only, run locally (`ruff check src api tools tests`); 25 findings remain, all style, 24 of them in tests ([refactoring.md](refactoring.md)). No formatter runs, and Ruff is not a CI gate: making it one would have meant reformatting most files during the delivery weeks. |
| TypeScript and React (`web/`) | TypeScript `strict` mode in every `tsconfig`; ESLint (`web/eslint.config.js`, with its own test); React 19; exact Node version in `web/.nvmrc` | `npm run typecheck`, `npm run lint` in the `web` CI job |
| Infrastructure (`deploy/`, `docker-compose*.yml`, workflows) | Images and base images pinned by digest; every nginx location carries the security headers | `tests/deploy/` (configuration tested as code) |
| Text | Plain English, short sentences; evidence labels `[verified]`, `[doc]`, `[hypothesis]`, `[inference]` | Review; `scripts/check-docs.sh` reminder |
| Commits and branches | Conventional Commits; branches `<type>/stage<N>-<name>` (D23) | Review |

## Tests

| Layer | What it covers | Where | Recorded size |
|---|---|---|---|
| Unit (Python) | Preprocessing, features, models, training, tuning, risk policy, bundle, evaluation metrics, augmentation, load-test tools | `tests/<package>/` | Full Python suite at `23c84d2`: 3,337 passed, 3 failed (test-only issues, fixed afterwards), on Linux with PostgreSQL 18.7 and CPU PyTorch (Entry 344) |
| Integration (Python) | The API against a real PostgreSQL (sessions, analyses, notes, stats, live), the spawned worker pool, the real-bundle analyzer on synthetic audio | `tests/api/`, `tests/bundle/` | included above |
| Governance | Forbidden data access: an AST guard rejects new FoR test-set scoring paths, and DEEP-VOICE access is refused outside the guarded runner; notebook rules for the official runs | `tests/governance/` | 204 passed (this branch) |
| Configuration | nginx, Compose, CI and image pins | `tests/deploy/` | included above |
| Web unit | Components, routing, stores, parsers, accessibility helpers | `web/src/**/*.test.ts(x)` (Vitest) | 61 files, 1,712 tests (Entry 328) |
| End-to-end | Sign-in, analyse, result, history, live check, enterprise UI and layout, HTTP and security headers, against the running Compose stack | `web/e2e/` (Playwright, 21 spec files) | run in the `e2e` CI job |

All tests use synthetic audio and fixtures; none downloads a dataset or needs a token (`AGENTS.md` hard
rule 1, D20). How to run them: [`../setup.md`](../setup.md) "Tests and CI" and the root
[README](../../README.md).

## Coverage

Line coverage of `src/`, `api/` and `tools/` is measured on every CI run of the `checks` job with
`pytest-cov` (`PYTEST_ADDOPTS` in `.github/workflows/ci.yml`; `tests/deploy/test_deploy_ci.py` keeps it on).
The figure is printed at the end of the job's log.

| Measurement | Environment | Line coverage |
|---|---|---|
| CI, PR #300 (run 50378795358, 18 Dec) | Linux, Python 3.13.18, PostgreSQL 18.7, CPU PyTorch: the full suite, 3,417 passed, 3 skipped | **88%** of 17,254 statements (2,140 missed): `api/` 96.9%, `src/` 86.8%, `tools/` 74.6% |
| Local check, 18 Dec, `main` `d151a71` + the #300 branch | Linux, Python 3.13, PostgreSQL 16, **no PyTorch**: 2,631 passed, 57 skipped; three Stage 14 test files not collected because they import PyTorch without a skip guard (open item) | **61%** of 17,254 statements (`api/` 94.1%, `tools/` 74.6%, `src/` 53.2%) |

The CI row is the project figure. The local figure is a lower bound: without PyTorch, the CNN, CRNN, training and bundle-scoring tests are
skipped. Code that runs only inside the spawned analysis workers is not traced by the default coverage
settings, so the API figure under-counts the analysis path.

## Continuous integration

| Job | Runs | Required for merge |
|---|---|---|
| `checks` | Python install with exact pins and CPU PyTorch; the full pytest suite against a PostgreSQL service; coverage; docs reminder | Yes |
| `web` | `npm ci`, type check, ESLint, Vitest, production build | Yes |
| `e2e` | Builds the Compose stack with per-run secrets and runs the Playwright suite against it | Yes |
| `publish` | After the checks on `main`: pushes `vsd-api` and `vsd-web` to GHCR tagged with the full commit SHA | — |
| `release` (`release.yml`) | On a `vX.Y.Z` tag: checks the tag is on `main` and both images exist, waits for the `production` reviewer, adds the release tag; nothing is rebuilt | — |

Branch protection on `main` requires one non-author approval, the three required checks and an
up-to-date branch.

## AI-assisted implementation

- Team members used Claude Code and Codex in their editors and terminals for implementation, tests and
  documentation, and Claude (chat) to review diffs line by line and draft patches.
- One rulebook for every tool: `AGENTS.md` (D22, ADR 0003).
- A claim counts only with real output: test logs, hashes, command results. Official research runs and
  data transfers were done by a human.
- Changes written in chat were delivered as patches with a SHA-256 and an expected Git tree hash; the
  author verified both before pushing. AI never pushed, approved or merged.
- AI assistance is recorded in every PR and log entry; corrections of AI output are listed in the
  [AI usage reflection](../ai-usage-reflection.md).
