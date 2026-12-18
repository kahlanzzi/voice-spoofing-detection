# Voice-Spoofing Detection for Fraud Prevention

> A **decision-support** control that flags short speech recordings as authentic / synthetic /
> uncertain, with a confidence score and a LOW/MEDIUM/HIGH risk level.

**Team:** Donia Mabrouk, Iheb Zemzemi, Malak Ben Salem, Khalil Dridi ·
**Course:** Semester AI project (MUST University); repository structure from the CS 488 template ·
**Status (18 Dec 2026):** delivered for the final submission (23 Dec 2026). Production runs `v0.3.1`
with the v2 model (F5); the feature freeze was on 18 Dec (D69 (4)). Current status:
[project log](docs/project_log.md#current-status--at-the-feature-freeze-2026-12-18-through-entry-359) ·
course deliverables: [`docs/final/`](docs/final/README.md) · analysts: [user guide](docs/user-guide.md).

---

## What it does

Fraud analysts receive voice recordings that may be synthetic. Voice Check analyses a recording, either
uploaded or live from the microphone, in 2-second windows and returns **authentic**, **synthetic** or
**uncertain** ("Cannot decide"), a calibrated synthetic score, a LOW/MEDIUM/HIGH risk level and a
per-window timeline. An analyst then decides whether a high-risk request needs extra verification.

**This is not proof of fraud and not a biometric authenticator.** Every output is a signal for a human
analyst, never an automated accept/reject decision.

**What the results show, and what they do not.** The models were trained and validated on the FoR
dataset (text-to-speech). On its held-out test split, a CNN (v1, frozen as F4) and a CRNN trained with
augmentation (v2, frozen as F5, deployed) both reached an equal error rate near 0.1%, as did a simple
MFCC + SVM baseline: the dataset is easy to separate. The one planned external test (DEEP-VOICE) was
declared invalid (D74), so **no result shows that the system detects voices from other generators**, and
it must not be presented as detecting AI voices in general (report Part E §E.6). v2 is more robust than
v1 to unseen white noise (H9 supported). Details: [report](docs/report/README.md).

## How it fits together

```mermaid
flowchart LR
  subgraph research["Research (notebooks, Colab)"]
    data["FoR audit, split F2"] --> train["Training and selection"] --> policy["Risk policy fit"] --> freeze["Frozen bundle F4 / F5 (hashed)"]
  end
  subgraph online["Online (Docker Compose)"]
    web["React web app"] --> nginx["nginx"] --> api["FastAPI"] --> pool["Analysis process pool"]
    api --> db[("PostgreSQL: results, notes, sessions — no audio")]
  end
  freeze -- "loaded only if its hash verifies" --> pool
  funnel["Tailscale Funnel (production)"] --> nginx
```

The research side and the service import the same `src/` code (preprocessing, detector, risk policy);
the service only loads a bundle the research side has frozen. More: [architecture](docs/architecture.md),
[UML](docs/uml/README.md).

## Tech stack

Python 3.13 (D15) · librosa, soundfile, NumPy, pandas · PyTorch (CNN and CRNN on log-Mel spectrograms;
MFCC + RBF-SVM baseline for evaluation only) · FastAPI with a bounded process pool · PostgreSQL 18 ·
React 19 + TypeScript (Vite) · nginx · Docker Compose · GitHub Actions and GHCR · Tailscale Funnel for
production · Colab and Kaggle GPUs for training · Weights & Biases · pytest, Vitest, Playwright. Choices
and reasons: [ADR 0002](docs/decisions/0002-tech-stack.md), [ADR 0008](docs/decisions/0008-web-frontend-react.md),
[ADR 0015](docs/decisions/0015-inference-infrastructure-and-environments.md),
[ADR 0020](docs/decisions/0020-hosting-production-host.md).

## Run it locally

The default stack runs in Docker at http://localhost:8001: sign in → upload a recording → read the
verdict → find it in History. **By default it uses a mock analyzer, so its verdicts are not model
results** (see [Mock results](#mock-results)); to run the real model, use the `vsd-real` stack in
[the setup guide](docs/setup.md#real-model-stack-vsd-real). To work on the code instead, see
[Getting started](#getting-started).

### Prerequisites

| Needed for | Tool | Tested version |
|---|---|---|
| Running the app | Docker, with Compose v2 | Docker 28.5.2, Compose 2.40.3 |
| Running the app | Git and `openssl` | any recent version |
| Tests only | Node, exact version (`web/.nvmrc`) | 26.13.0 |
| Tests only | Python and a virtual environment | 3.13 (official, D15); 3.14 is allowed locally |

Node and Python are not needed to run the app. These steps were tested on Linux only.
On Windows, run the commands in Git Bash, not PowerShell.

```bash
docker --version
docker compose version
git --version
openssl version
```

### 1. Get the code

```bash
git clone https://github.com/kahlanzzi/voice-spoofing-detection.git
cd voice-spoofing-detection
```

> **Warning: the folder name decides whose data you are using.** Docker Compose names a project
> after its folder. Two clones in folders with the same name, even in different places, count as
> one project and share one database. `docker compose down -v` in either one deletes that database.
> If you already have a clone, give the new one a different folder name:
> `git clone https://github.com/kahlanzzi/voice-spoofing-detection.git vsd-second`

### 2. Create the secrets

The stack refuses to start without three random hex values of at least 32 bytes each:

| Variable | Used by | What it is |
|---|---|---|
| `VSD_SIGNIN_HMAC_KEY` | api | the key for failed sign-in counts |
| `VSD_DB_PASSWORD` | db only, at its first start | the PostgreSQL superuser; the api never gets it |
| `VSD_DB_APP_PASSWORD` | db (first start) and api | the API's own database role, `vsd_app`, not a superuser |

They live in `.env`, which git ignores; never commit them or paste them anywhere. The commands fill
only empty values, so running them again never changes a password the database already uses.

```bash
cp .env.example .env     # skip this line if you already have a .env: it would overwrite it
grep -q '^VSD_DB_PASSWORD=' .env || printf 'VSD_DB_PASSWORD=\nVSD_DB_APP_PASSWORD=\n' >> .env   # a .env from before PostgreSQL
for name in VSD_SIGNIN_HMAC_KEY VSD_DB_PASSWORD VSD_DB_APP_PASSWORD; do
  sed -i.bak "s/^$name=$/$name=$(openssl rand -hex 32)/" .env && rm .env.bak   # GNU sed (Linux, Git Bash) and BSD sed (macOS)
done
grep -cE '^(VSD_SIGNIN_HMAC_KEY|VSD_DB_PASSWORD|VSD_DB_APP_PASSWORD)=.' .env    # prints 3, without showing them
```

Every `docker compose` command needs this `.env`, `down` included. `docker compose config` prints
the values, so do not share its output. The two database passwords are read once, when the database
volume is created; to change them later, see
[Database](docs/setup.md#database-postgresql-d53).

### 3. Start

```bash
docker compose up -d --build --wait      # the first build takes a few minutes
docker compose ps                        # db and api: Up (healthy); web: Up
curl -s http://localhost:8001/api/health # {"ok":true}
```

Open http://localhost:8001. Use `localhost`, not an IP address: the session cookie needs it.

### 4. Create the first account

Accounts exist only through the admin command; there is no sign-up page. This creates the demo
account `analyst01`:

```bash
docker compose exec api python -m api.admin create-account analyst01
```

It asks for a new password twice, at a hidden prompt, then prints `Account analyst01 created.`
Whoever runs it chooses the password. It needs at least 15 characters and must not contain the
username, `vsd`, `voice` or `spoof`. Never put it in a command, a file or the repository.

### 5. Use the app

1. **Sign in** with Analyst ID `analyst01` and the password you chose.
2. **Upload:** on "Analyze a recording", choose a file. The page checks it against the limits below.
3. **Read the verdict:** select **Analyze recording**. The result shows authentic, synthetic or
   uncertain, a LOW/MEDIUM/HIGH risk level, a request ID and the service's notice; the model's output
   confidence is under **Technical details**. A real D63 response also supplies the calibrated
   synthetic score, decision board and per-window timeline; these are unavailable for mock records.
4. **Open History:** filter by verdict, date, request ID or note presence, then page through the
   matching results. Open a request ID to reload its saved result and save or remove an analyst note.

| Limit (from `GET /api/limits`, which needs a session) | Value |
|---|---|
| Accepted formats | wav, flac, mp3 |
| Maximum size | 20 MB |
| Maximum duration | 60 s |
| Audio | Deleted when processing finishes |

The values come from [configs/api.yaml](configs/api.yaml); production uses the same upload limits and the
capacity values measured by the load test (D75: two analysis workers, three live sessions; see
[P4](docs/report/p4.md)). Only results are stored: no audio and no original filenames. When all analysis
workers are busy, a further upload gets "Analysis service unavailable" and can be retried. The full
analyst workflow is in the [user guide](docs/user-guide.md).

The repository holds no audio. Use a recording of your own, or make a 1-second test tone outside the
repository while the stack is running:

```bash
docker compose exec -T api python -c "import io,sys,numpy as n,soundfile as s;b=io.BytesIO();t=n.arange(16000)/16000;s.write(b,0.2*n.sin(2*n.pi*440*t),16000,format='WAV',subtype='PCM_16');sys.stdout.buffer.write(b.getvalue())" > /tmp/vsd-sample.wav
```

Do not use the FoR test split or the external dataset to try the app.

### Mock results

The analyzer is the `MockAnalyzer`: no model runs. The hash of the file's bytes picks the verdict, so
the same file always gives the same mock result. It says nothing about whether the speech is real.
Every such result carries a **Mock result** tag, on the result page and in History.

The mock is the default for development and CI. The real model (F5) runs in production and in the local
`vsd-real` stack ([setup guide](docs/setup.md#real-model-stack-vsd-real)), which needs the bundle files
from the team Drive.

### Not built in this delivery

- The Chrome extension for tab audio (D69 (1)).
- Email sign-in, analyst roles and member management (D68: designed, not shipped, D69 (2)); accounts are
  created with the admin command.
- A staging environment (D70: dev and production only).
- Firefox e2e is not run for each PR; Chromium is.

### Clean database for a demo

The `vsd-pg` volume holds the PostgreSQL database with all accounts, sessions, sign-in lockout
counts, analyses and notes. History is shared by all analysts, so rows from tests appear for
everyone. To start from an empty History:

> **Warning: this deletes everything in `vsd-pg`: every account, session, analysis and note. It
> cannot be undone.** It keeps `vsd-var` (the SQLite store of the API before PostgreSQL), your `.env`
> and the Docker images. Check the folder warning in [step 1](#1-get-the-code) first. Run any e2e
> tests before this, never between this and the demo.

Remove only the PostgreSQL volume, as in
[Empty the database (keep `vsd-var`)](docs/setup.md#empty-the-database-keep-vsd-var):

```bash
docker compose down                                # stop the stack; both volumes are kept
docker volume ls --filter "label=com.docker.compose.project=$(basename "$PWD")" --format '{{.Name}}' | grep '_vsd-pg$'   # the volume's real name: <project>_vsd-pg
docker volume rm voice-spoofing-detection_vsd-pg   # the name printed above
docker compose up -d --build --wait
docker compose exec api python -m api.admin create-account analyst01
```

The last command reseeds `analyst01`; choose its password again. Signed-in browsers must sign in
again, and History then shows "No analyses yet".

### Stop and reset

> **Warning: `down -v` is a full reset. It deletes `vsd-pg` (every account, session, analysis and
> note) and also `vsd-var`, the SQLite store of the API before PostgreSQL; import it first if you
> still need it ([Database](docs/setup.md#database-postgresql-d53)). It cannot be undone.** First check
> that you are in the right folder and project (the folder warning in [step 1](#1-get-the-code)).

```bash
docker compose down      # stops and removes the containers; keeps vsd-pg, so accounts and results stay
pwd && docker compose ls # the folder and the Compose project that down -v would empty
docker compose down -v   # full reset: deletes vsd-pg and vsd-var
```

### Tests

Tests are not needed to run the app.

- **Python:** steps 4 to 7 of [Getting started](#getting-started). The API tests need the test
  database (step 6); without it they are skipped and the run ends with a `WARNING` line.
- **Web, from `web/`:**

  ```bash
  npm ci
  npm run typecheck
  npm run lint
  npm test -- --run
  npm run build
  ```

- **End-to-end, against the running stack on :8001, from `web/`:**

  ```bash
  npm ci
  npx playwright install chromium    # once
  npm run test:e2e
  ```

  You seed nothing by hand: the run creates its own `e2e-*` accounts and never touches `analyst01`.
  It restarts `web`, stops `api` three times, and each green run adds 9 rows to History. Details are
  in [End-to-end tests](docs/setup.md#end-to-end-tests-stage-18).

### Troubleshooting

- **Compose stops with `set VSD_SIGNIN_HMAC_KEY in .env`, `set VSD_DB_PASSWORD in .env` or
  `set VSD_DB_APP_PASSWORD in .env`:** run [step 2](#2-create-the-secrets) in this folder.
- **`api` never becomes healthy after an update, and its log says the database is not reachable:**
  your `vsd-pg` volume may be older than the `vsd_app` role, or `.env` holds different database
  passwords than when the volume was made. See
  [Database troubleshooting](docs/setup.md#database-troubleshooting).
- **Port 8001 is in use:** find what holds it with `docker ps --filter publish=8001`. Often it is
  another clone's stack: run `docker compose down` there, without `-v`.
- **"Sign-in is temporarily unavailable" after several attempts:** nginx allows 10 sign-ins per
  minute per address, with a burst of 5, then answers 429. Wait a minute, or run
  `docker compose restart web`.
- **"This account is temporarily locked":** 5 failed sign-ins lock a username for 15 minutes. To
  clear it now: `docker compose exec api python -m api.admin unlock analyst01`.
- **A change does not show up:** the app and the nginx config are inside the image, so rebuild with
  `docker compose up -d --build --wait`.
- **Requests fail after the `api` container was recreated:** run `docker compose restart web`.
- **"Duration could not be read in the browser":** this does not block the analysis; the service
  checks the file itself. If it happens for every file, the web image is probably old. The output of
  `curl -sI http://localhost:8001/signin` must contain `media-src 'self' blob:`; if not, rebuild.

More detail: [Running with Docker Compose](docs/setup.md#running-with-docker-compose-stage-17),
[nginx](docs/setup.md#nginx-the-web-service), [API accounts](docs/setup.md#api-accounts-stage-17-d47)
and the [API design](docs/api_design.md).

## Production (D70, D71)

The production host runs the CI-built images, never a local build (D70 (2)), and is reached only through a
Tailscale Funnel sidecar, with no published host port (D71 (2), (3)):

```bash
docker compose -p vsd -f docker-compose.yml -f docker-compose.prod.yml up -d --wait
```

- **Images:** each green `main` commit is pushed to GHCR as `vsd-api` and `vsd-web`, tagged with its full commit
  SHA (`publish` job in `.github/workflows/ci.yml`). A tag `vX.Y.Z` on `main` runs
  `.github/workflows/release.yml`, which waits for the reviewer of GitHub Environment `production` and then adds the
  release tag to the same images; nothing is rebuilt. Create that environment before the first tag, with required
  reviewers, self-review prevented, no admin bypass and the tag rule `v*.*.*`: GitHub creates a missing environment
  unprotected.
- **Host `.env`:** the three secrets above plus `VSD_IMAGE_PREFIX`, `VSD_IMAGE_TAG` and `VSD_TS_HOSTNAME`
  (`.env.example`). The Tailscale auth key is never stored in a file.
- **Config:** the production `api.yaml` and `deploy/tailscale/serve.json` live in named volumes, not in the repo
  folder, so the stack comes back after a reboot. The one exception is the db init folder from the base file,
  read-only and read only on first setup (see the header of `docker-compose.prod.yml`).
- **Deploy:** by hand on the host until the CI-to-host SSH path is checked (D71 (4)).

Details, risks and open checks: [ADR 0020](docs/decisions/0020-hosting-production-host.md).

## Getting started

Commands below use Bash (Git Bash on Windows). See [the setup guide](docs/setup.md) for
PowerShell activation and environment details.

```bash
# 1. Clone and enter the repo
git clone https://github.com/kahlanzzi/voice-spoofing-detection.git
cd voice-spoofing-detection

# 2. One-time setup (installs git hooks; Windows: run in Git Bash)
./scripts/setup.sh

# 3. Copy environment placeholders and fill the three secrets, as in step 2 of "Run it locally"
#    (never commit .env; the dataset tokens are not needed for tests)
cp .env.example .env
for name in VSD_SIGNIN_HMAC_KEY VSD_DB_PASSWORD VSD_DB_APP_PASSWORD; do
  sed -i.bak "s/^$name=$/$name=$(openssl rand -hex 32)/" .env && rm .env.bak
done

# 4. Install dependencies
python -m venv .venv
source .venv/bin/activate        # Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt

# 5. Install CNN test dependencies (same CPU approach as CI)
python -m pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-cnn.txt

# 6. Start the test database (PostgreSQL in memory, on 127.0.0.1:55432; needs the .env of step 2 above)
docker compose --profile test up -d db-test

# 7. Run the full suite; do not silently skip missing torch or database tests
REQUIRE_TORCH_TESTS=1 REQUIRE_POSTGRES_TESTS=1 VSD_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:55432/postgres python -m pytest -q
```

Datasets are not stored in this repo. They live on the team's shared Google Drive, pinned by D21;
see [docs/setup.md](docs/setup.md) and [data/README.md](data/README.md).

## What is in this repository

| Part | Where | Notes |
|---|---|---|
| Research core | `src/`, `notebooks/`, `configs/` | Preprocessing, baseline, CNN and CRNN models, training, augmentation, risk policy, evaluation, ModelBundle. Results in [`docs/results/`](docs/results/) and [`docs/audit_evidence/`](docs/audit_evidence/) |
| API | `api/` | FastAPI service: sign-in and sessions, uploads, results, history, notes, stats, `/api/live`. Contract: [API design](docs/api_design.md); [OpenAPI](docs/final/openapi.json) |
| Web app | `web/` | React analyst console: Overview, Analyze, Result, History, Flagged reviews, Live check, System status |
| Deployment | `deploy/`, `docker-compose*.yml`, `.github/workflows/` | nginx, images, Compose files, CI and release workflows. Releases: [`docs/releases.md`](docs/releases.md) |
| Load test | `tools/loadtest/` | The P4 upload and live load-test tools ([README](tools/loadtest/README.md)) |
| Tests | `tests/`, `web/src/**/*.test.*`, `web/e2e/` | Python unit, integration, governance and configuration tests; web unit and end-to-end tests |
| Documentation | `docs/` | [Docs index](docs/README.md) |

`dashboard/` is a legacy empty placeholder. Tests use synthetic fixtures and do not need dataset downloads
or tokens. Dataset-backed notebooks are research workflows with their own one-run gates: do not run the
FoR test split or the external dataset to try the app.

## Course deliverables

- **Final submission:** [`docs/final/`](docs/final/README.md) maps each course requirement (requirements,
  methodology, UML, implementation and coverage, refactoring, documentation) to its evidence.
- **Midterm:** the [prioritized backlog](docs/midterm/backlog.md), the [UML package](docs/uml/), the
  [AI ethics reflection](docs/ai-usage-reflection.md) and Khalil's
  [refactor and optimization report](docs/refactor-optimization-report.md) ([PDF](docs/refactor-optimization-report.pdf)).

## Project structure

<!-- STRUCTURE:START (auto-generated by scripts/update-structure.sh — do not edit by hand) -->
```
.claude/
    skills/
.dockerignore
.editorconfig
.env.example
.gemini/
    settings.json
.gitattributes
.githooks/
    pre-push
.github/
    CODEOWNERS
    ISSUE_TEMPLATE/
    pull_request_template.md
    workflows/
.gitignore
.mcp.json
.vscode/
    extensions.json
AGENTS.md
AI_CONTEXT.md
CLAUDE.md
CONTRIBUTING.md
LICENSE
README.md
api/
    __init__.py
    admin.py
    analyzer.py
    auth.py
    bundle_analyzer.py
    config.py
    db.py
    errors.py
    intake.py
    live_protocol.py
    logging_filters.py
    main.py
    middleware.py
    migrate_sqlite.py
    pool.py
    repository.py
    routers/
    schema/
    schemas.py
    session_guard.py
    windows_schema.py
configs/
    api.bundle.yaml
    api.yaml
    api_logging.yaml
    audit.yaml
    augmentation.yaml
    baseline.yaml
    cnn.yaml
    external_run.yaml
    freeze.yaml
    preprocessing.yaml
    robustness.yaml
    split.yaml
    v2_candidates.yaml
dashboard/
    .gitkeep
data/
    README.md
    manifests/
deploy/
    api.Dockerfile
    image_check.py
    nginx.conf
    nginx_security_headers.conf
    postgres-init/
    tailscale/
    web.Dockerfile
    web.Dockerfile.dockerignore
docker-compose.bundle.yml
docker-compose.prod.yml
docker-compose.yml
docs/
    CHANGELOG.md
    README.md
    ai-usage-reflection.md
    api_design.md
    architecture.md
    audit_evidence/
    augmentation.md
    baseline.md
    baseline_run.md
    clip_scores.md
    cnn.md
    cnn_training.md
    dataset_audit.md
    decisions/
    design/
    evaluation_harness.md
    experimental_protocol.md
    feature_cache.md
    final/
    live_contract_review.md
    logmel_cache.md
    midterm/
    model_bundle.md
    project_log.md
    refactor-optimization-report.md
    refactor-optimization-report.pdf
    reference/
    releases.md
    report/
    results/
    risk_policy.md
    risk_run.md
    setup-report.md
    setup.md
    speaker_analysis.md
    speaker_average.md
    stage11_report.md
    stage11_run.md
    stage14_robustness.md
    stage14_v2_preflight.md
    stage15_calibration.md
    stage16_error_analysis.md
    stages/
    synthetic_reporting.md
    threat_model.md
    uml/
    user-guide.md
    v2_candidates.md
    v2_training.md
licenses/
    AASIST-LICENSE
notebooks/
    01_stage1_dataset_audit.ipynb
    02_stage6_preprocessing_profile.ipynb
    03_stage7_baseline.ipynb
    04_stage8_cnn.ipynb
    05_stage10_risk_policy.ipynb
    06_stage11_for_test.ipynb
    07_trackV_v1b_corpus_pins.ipynb
    08_trackV_v2_search.ipynb
    09_stage11_v2_for_test.ipynb
    10_trackV_risk_v2.ipynb
    11_stage14_v1_for_test.ipynb
    12_stage14_v2_for_test.ipynb
pytest.ini
requirements-api.txt
requirements-cnn.txt
requirements-stage15.txt
requirements.txt
ruff.toml
scripts/
    check-docs.sh
    setup.sh
    update-structure.sh
src/
    __init__.py
    audit/
    augmentation/
    bundle/
    evaluation/
    features/
    freezing/
    models/
    preprocessing/
    risk/
    splitting/
    training/
    tuning/
tests/
    __init__.py
    _torch.py
    _v2_fakes.py
    api/
    audit/
    augmentation/
    bundle/
    deploy/
    evaluation/
    features/
    freezing/
    governance/
    loadtest/
    models/
    preprocessing/
    risk/
    splitting/
    test_import_roots.py
    test_torch_guard.py
    training/
    tuning/
    web/
tools/
    __init__.py
    loadtest/
web/
    .npmrc
    .nvmrc
    e2e/
    eslint.config.js
    eslint.config.test.ts
    index.html
    package-lock.json
    package.json
    playwright.config.test.ts
    playwright.config.ts
    public/
    src/
    tsconfig.app.json
    tsconfig.e2e.json
    tsconfig.json
    tsconfig.node.json
    vite.config.ts
```
<!-- STRUCTURE:END -->

## Documentation

- [Project brief and hard rules](AGENTS.md): read first (humans and AI tools)
- [Architecture](docs/architecture.md): how the system is put together
- [Setup details](docs/setup.md): full environment setup (local, Colab, Drive)
- [Decisions](docs/decisions/README.md): register (D-IDs) and ADRs
- [Project log](docs/project_log.md): what was done, open items, current status
- [Changelog](docs/CHANGELOG.md): what changed, when
- [Contributing / team workflow](CONTRIBUTING.md): branches, commits, PRs, AI use
- [Docs index](docs/README.md): component guides, evidence, design and submission documents
- [User guide](docs/user-guide.md): how analysts use the web app
- [Report](docs/report/README.md): the final report, by part
- [Releases](docs/releases.md): production releases and rollback
- [Final course deliverables](docs/final/README.md)

## Team workflow (short version)

1. Never push to `main`. Create a branch: `git checkout -b <type>/stage<N>-<name>` (D23).
2. Commit small, with Conventional Commits messages.
3. Open a Pull Request; at least one teammate reviews before merge. AI agents never merge.
4. CI must be green before merging.

Full details in [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Code: [MIT](LICENSE) (D25). Datasets are **not** part of this repository and are never
redistributed; FoR-2sec and DEEP-VOICE remain under their own terms (see
[docs/dataset_audit.md](docs/dataset_audit.md) §1).
