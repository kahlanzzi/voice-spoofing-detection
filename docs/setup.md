# Full Setup Guide

Everything a new teammate (or a reviewer) needs to run the project from scratch.

## Prerequisites

- Git. **Windows:** use **Git Bash** (installed with Git for Windows) to run the `scripts/*.sh`
  files; PowerShell and cmd cannot run them.
- Python **3.13** (official, D15; Colab runtime 2026.10: 3.13.16 on the T4, D58 (1); CI). Python
  3.14 is allowed locally for editing and quick tests.
- A Google account with access to the team's shared Drive folder `voice-spoofing-detection/`.
- Optional: VS Code (recommended extensions in `.vscode/extensions.json`).

## Local steps

```bash
# 1. Clone
git clone https://github.com/kahlanzzi/voice-spoofing-detection.git
cd voice-spoofing-detection

# 2. One-time project setup (git hooks: docs reminder before push)
./scripts/setup.sh                 # Windows: run in Git Bash

# 3. Environment variables (placeholders only; never commit .env)
cp .env.example .env
for name in VSD_SIGNIN_HMAC_KEY VSD_DB_PASSWORD VSD_DB_APP_PASSWORD; do   # the stack's three secrets
  sed -i.bak "s/^$name=$/$name=$(openssl rand -hex 32)/" .env && rm .env.bak
done
# then edit .env: KAGGLE_API_TOKEN, HF_TOKEN, WANDB_API_KEY (datasets and W&B only)

# 4. Virtual environment + dependencies (exact pins in requirements.txt)
python -m venv .venv
source .venv/bin/activate          # Git Bash on Windows: source .venv/Scripts/activate
                                   # PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 5. Start the test database, then run the tests (synthetic data only; no dataset needed)
docker compose --profile test up -d db-test
REQUIRE_POSTGRES_TESTS=1 VSD_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:55432/postgres .venv/bin/python -m pytest -q
```

Without the test database the API tests are skipped and the run ends with
`WARNING: <n> database tests skipped: no PostgreSQL server (set REQUIRE_POSTGRES_TESTS=1 to fail instead)`;
see [Tests and CI](#tests-and-ci).

## CNN dependencies (Stage 8)

The CNN code (D42) needs PyTorch, safetensors and wandb. Locally, after `requirements.txt`:

```bash
python -m pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-cnn.txt
```

- `torch==2.11.0` is not in any requirements file. Colab uses its preinstalled CUDA build (the
  notebook asserts 2.11.0); CI and local development install the CPU build from the command above.
- CI sets `REQUIRE_TORCH_TESTS=1`, so a torch test fails instead of skipping if torch is missing.
  Locally without torch, those tests are skipped.

## API accounts (Stage 17, D47)

Analyst accounts exist only through the admin command (`docs/api_design.md` §4.8). It uses the
database and password limits of `configs/api.yaml` (or `$VSD_API_CONFIG`) and connects as the API's
role with `VSD_DB_APP_PASSWORD`. Passwords are typed twice at a hidden prompt, never on the command
line. Run it in the `api` container, which has the config, the key and the database password:

```bash
docker compose exec api python -m api.admin create-account analyst01   # also: set-password, disable, enable, unlock
```

`set-password` and `disable` end all of the account's sessions. `unlock` also needs the sign-in key
`VSD_SIGNIN_HMAC_KEY`, which the container has. Outside Compose, load `.env` into the shell first
(`set -a; . ./.env; set +a`) and point `VSD_API_CONFIG` at a reachable database, as in the next section.

## Running the API (Stage 17)

The API refuses to start without `VSD_SIGNIN_HMAC_KEY`, `VSD_DB_APP_PASSWORD` and a reachable
PostgreSQL database. Compose (next section) is the normal way. To run it on the host instead, use the
test database with a role and database of its own (data in memory, gone when `db-test` stops) and a
config copy that points at it:

```bash
docker compose --profile test up -d db-test
docker compose exec -T db-test psql -U postgres -c "CREATE ROLE vsd_app LOGIN" -c "CREATE DATABASE vsd OWNER vsd_app"   # once per db-test start; the first fails harmlessly if the tests made the role
sed -e 's/^database_host: .*/database_host: 127.0.0.1/' -e 's/^database_port: .*/database_port: 55432/' configs/api.yaml > /tmp/vsd-api-local.yaml
VSD_API_CONFIG=/tmp/vsd-api-local.yaml python -m uvicorn api.main:app --port 8001 --env-file .env --no-access-log --log-config configs/api_logging.yaml
```

`--no-access-log` keeps client IPs out of the log (§1, §7); `configs/api_logging.yaml` shows the
`api` logger's INFO sign-in lines. `GET /api/health` needs nothing. Sign in with `POST /api/session`
and an `Origin` header from `allowed_origins` (`http://localhost:8001` in `configs/api.yaml`); see
`docs/api_design.md` §4.8.

## Running with Docker Compose (Stage 17)

`docker-compose.yml` builds the API image from `deploy/api.Dockerfile` (Python 3.13.15 slim, pinned by
digest; non-root; CPU torch by CI's command, then `requirements-api.txt`, whose pins must equal
`requirements.txt` or `requirements-cnn.txt`; from `src/` only the scoring modules). The `api`
service publishes **no port**; nginx (the `web` service) is the only way in, on http://localhost:8001.
Never expose the API without nginx (§4.8 rate limit). Needs Docker Compose v2 (BuildKit).

The `web` image is built from `deploy/web.Dockerfile`: `npm ci` and `npm run build` of `web/` on
`node:26.13.0-alpine`, then the `dist/` output and `deploy/nginx.conf` copied into `nginx:1.30.6-alpine`
(both pinned by digest; no Node or source in the final image). Its build context is limited by
`deploy/web.Dockerfile.dockerignore` (about 160 kB: no `node_modules`, `dist`, `.env` or data). The first
build downloads the npm packages (a few minutes). **After editing `deploy/nginx.conf` or `web/`, run
`docker compose build web && docker compose up -d web`**: the config is in the image, not mounted.

```bash
docker compose build                  # both images
docker compose up -d
docker compose ps                     # db: (healthy); api: (healthy), from GET /api/health; web starts after it
docker compose exec web nginx -t      # config syntax check
curl -s http://localhost:8001/api/health   # {"ok":true}, through nginx
docker compose logs api               # INFO lines of the api logger; no request lines, no IPs
docker compose logs web               # time, method, path, status, bytes, duration; no IPs
docker compose exec api python -m api.admin create-account analyst01   # also unlock, disable, ...
docker compose down                   # keeps the store; to empty it, see "Empty the database" below
```

- **Secrets:** Compose reads `VSD_SIGNIN_HMAC_KEY` and `VSD_DB_APP_PASSWORD` from `.env` and passes only
  those to the `api` container, and `VSD_DB_PASSWORD` and `VSD_DB_APP_PASSWORD` only to `db` (not
  `env_file`: `.env` also holds the Kaggle, HF and W&B tokens). Empty or unset, Compose refuses to start,
  for every command, `--profile test` included. `docker compose config` prints them: do not paste its
  output anywhere.
- **Store:** PostgreSQL, the `db` service, on the named volume `vsd-pg`; it survives `down`/`up`. See
  [Database](#database-postgresql-d53).
- **Uploads:** `temp_dir: null`, so they go to `/tmp`, a tmpfs: in memory, never on disk, gone at
  restart. The API takes one of its K analysis workers (`analysis_workers` in `configs/api.yaml`)
  before it reads an upload, so at most K uploads are in `/tmp` at once, each twice (Starlette's spooled
  part, then the API's temp copy). The size is 2 x (`max_size_bytes` + 64 KiB) x K, rounded up to a
  multiple of 32 MiB: 96 MiB for K = 2. The deploy tests fail if K or `max_size_bytes` grows past it. A
  further upload while all K are busy gets `503 analysis_unavailable` with `Retry-After`.
- **Analysis workers:** the API starts K worker processes (spawn) at start-up; each builds its analyzer
  once (`analyzer` in `configs/api.yaml`: the mock by default; the real model:
  [Real model stack](#real-model-stack-vsd-real)). If one cannot, the API does not start. A worker whose analysis passes
  `analysis_timeout_s` is killed and replaced. Linux and macOS only: on Windows the API refuses to
  start (the pool needs a selector event loop) and the tests that start an app are skipped; use Docker
  or WSL2.
- **Admin:** `docker compose exec` gives a TTY, so the hidden password prompt works; it uses the same
  config, key and volume as the API. Scripts use `docker compose exec -T` and pipe the password twice on
  stdin (getpass falls back to stdin without a TTY and does not echo it); never put it in an argument.
- The root filesystem is read-only, all capabilities are dropped, and FastAPI's `/docs` is reachable
  only inside the container.

## Real model stack (vsd-real)

`docker compose up` serves the **mock** analyzer. The frozen F5 bundle (`crnn`, D66) runs in a Compose project of
its own, `vsd-real`, with its own volumes (`vsd-real_vsd-pg`, `vsd-real_vsd-var`), because a store holds
mock results or real ones, never both: at every start the API refuses a store that holds the other kind
(`MixedStoreError`). To go back to the mock, go back to the normal stack; never empty a store for it.

1. **Get F5 and verify it.** Download `checkpoints/bundle/bundle-v2/` from the team's Drive
   (`MyDrive/voice-spoofing-detection/checkpoints/bundle/bundle-v2/`,
   [audit_evidence/v2_bundle](audit_evidence/v2_bundle/README.md)) to a folder **outside the repo**: five files,
   `bundle_manifest.json`, `policy.json` and `preprocessing.yaml` at the top, `checkpoint.json` and
   `weights.safetensors` under `checkpoint/`. Never commit them (AGENTS.md rule 7). In a venv with the
   [CNN dependencies](#cnn-dependencies-stage-8):

   ```bash
   export VSD_BUNDLE_DIR="$HOME/vsd-bundles/bundle-v2"     # an absolute path
   python -m src.bundle.f5 verify --bundle "$VSD_BUNDLE_DIR" --record docs/audit_evidence/v2_bundle/f5_record.json
   ```

   It must print `architecture: crnn`,
   `manifest_sha256: 64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484` (the pin in
   `configs/api.yaml`) and `F5 verify OK`. Every worker checks the bundle and the pin again at start.
2. **One stack at a time.** Both use http://localhost:8001, so stop the normal one (volumes kept), then start
   `vsd-real` with both Compose files. `.env` is the same; its database passwords enter `vsd-real_vsd-pg` at
   that volume's first start.

   ```bash
   export VSD_BUNDLE_DIR="$HOME/vsd-bundles/bundle-v2"
   docker compose stop web api db
   dcr() { docker compose -p vsd-real -f docker-compose.yml -f docker-compose.bundle.yml "$@"; }
   dcr up -d --build --wait --wait-timeout 240
   dcr exec api python -m api.admin create-account analyst01     # first time only: this store starts empty
   ```

   `vsd-real_vsd-pg` takes the role passwords from `.env` at its first start only. After rotating
   `VSD_DB_APP_PASSWORD` ([Database](#database-postgresql-d53), below), run the same stdin `ALTER ROLE` step
   against this stack: `dcr exec -T db psql …` instead of `docker compose exec -T db psql …`.

   Do not run `python -m api.migrate_sqlite` here: the old results are mock, and it refuses with the bundle
   config. Do not run the e2e tests against this stack.
3. **Check.** Status page → Technical details: the manifest hash above, and no mock tag.
4. **Back to the normal stack.** Sign in again in the browser after each switch.

   ```bash
   dcr down                          # never -v: it deletes this stack's results
   docker compose up -d --wait
   ```

The bundle is bind-mounted read-only at `/app/bundle/bundle-v2`; a missing folder is an error, never created.
`docker-compose.bundle.yml` selects `configs/api.bundle.yaml`, which differs from `configs/api.yaml` only in
`analyzer: bundle`. Going back to F4 is a config change only: set `bundle_dir` to `/app/bundle/bundle-v1` and
`bundle_manifest_sha256` to F4's `edf4a205e12fc948a68575ebaa929145481aaa535d34e3353ef9535f92840efc`, and mount a
copy verified with `python -m src.bundle.f4 verify` there; no code change, because the API serves both `cnn` (F4)
and `crnn` (F5) and the pinned manifest SHA-256 decides which. numba needs a writable cache folder (`/var/cache/numba`, a tmpfs): without it the warm-up
fails and the API does not start. `docker compose config` prints secrets: do not paste its output.

**Image check** (also a CI step): the image holds the scoring modules and no research code, and one analysis
of a synthetic bundle works. Against the running normal stack:

```bash
docker compose exec -T -e VSD_CHECK_PROFILE="$(cat configs/preprocessing.yaml)" api python - < deploy/image_check.py
```

### Production bundle (`vsd-bundle`)

The production stack (`docker-compose.prod.yml`, project `vsd`) reads no bind mount (D71;
`tests/deploy/test_deploy_prod.py`). It mounts the named volume `vsd-bundle` read-only at
`/app/bundle/bundle-v2`, the `bundle_dir` of `configs/api.yaml`. The volume is `external`: Compose never
creates it (the stack does not start without it) and `down -v` never deletes it. Fill it once on the host,
before the first start of the release that carries the F5 swap:

1. **Check the copy first.** On the host, in the verified F5 folder (step 1 above):

   ```bash
   cd "$HOME/vsd-bundles/bundle-v2"
   sha256sum bundle_manifest.json policy.json preprocessing.yaml checkpoint/checkpoint.json checkpoint/weights.safetensors
   ```

   `bundle_manifest.json` must equal the pin,
   `64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484`. The other four must equal the values
   in that manifest: `components.policy.sha256`, `components.profile.sha256`, and
   `components.checkpoint.files` for `checkpoint.json` and `weights.safetensors`. Any difference: do not use
   the copy.
2. **Create the volume:** `docker volume create vsd-bundle`.
3. **Fill it once, with the API image, as root** (`VSD_IMAGE_PREFIX` and `VSD_IMAGE_TAG` as in `.env`):

   ```bash
   docker run --rm --user 0 -v vsd-bundle:/dst -v "$HOME/vsd-bundles/bundle-v2:/src:ro" "$VSD_IMAGE_PREFIX/vsd-api:$VSD_IMAGE_TAG" sh -c 'cp -R /src/. /dst/ && chmod -R a+rX /dst && ls -lR /dst'
   ```

   The bind mount serves only this one copy; the running stack reads none (the rule above). `chmod -R a+rX`
   lets the API's non-root user read the files. At start every worker checks each file against the manifest
   and the manifest against the pin, so a wrong or partial copy stops the start (`PoolStartError`); it is
   never served.
4. **Production config.** The production `api.yaml` on `vsd-prod-config` is `configs/api.yaml` at the
   release tag, with `allowed_origins` set to the sidecar's https origin (as before, D71 (2)) and
   `analyzer: bundle`.
5. **No mock results in the store.** The API refuses to start on a store that holds results of the other
   kind (`MixedStoreError`, [Real model stack](#real-model-stack-vsd-real)). After the backup taken before
   the deploy (D71 (6), proposed; Backups below), count the mock results, over the `db` container's local
   socket as in [Rolling back schema 0002](#rolling-back-schema-0002):

   ```bash
   docker compose -p vsd -f docker-compose.yml -f docker-compose.prod.yml exec -T db psql -U postgres -d vsd -v ON_ERROR_STOP=1 -tAc "SELECT count(*) FROM analysis_record WHERE is_mock"
   ```

   If the count is above 0, empty the store as in
   [Empty the database](#empty-the-database-keep-vsd-var), with the production project and files
   (`docker compose -p vsd -f docker-compose.yml -f docker-compose.prod.yml down`, then remove the
   `_vsd-pg` volume `docker volume ls` lists for project `vsd`), start the stack, and create the accounts
   again with `python -m api.admin create-account`. Never `down -v`: it also deletes `vsd-var`.

## Database (PostgreSQL, D53)

The API stores accounts, sessions, sign-in lockout counts, analyses and notes in PostgreSQL 18
(D53 (4)), behind the same repository classes as before (`api/repository.py`); the API contract did
not change.

- **Service:** `db`, image `postgres:18.7-trixie` pinned by digest (the same pin as CI's service
  container), data on the named volume `vsd-pg`. It publishes no port: only the `api` container reaches
  it. The `api` starts after `db` is healthy. Read-only root filesystem, capabilities dropped but the
  five the image's entrypoint needs to set up its data folder.
- **Two passwords, two roles:** `VSD_DB_PASSWORD` is the superuser `postgres`; only the image's first
  start uses it, and the `api` container never receives it. On that first start
  `deploy/postgres-init/10-app-role.sh` creates `vsd_app` with `VSD_DB_APP_PASSWORD`: it can log in and
  owns the `vsd` database, but is not a superuser and cannot create databases or roles. The API and
  `api.admin` connect only as `vsd_app` (`database_user` in `configs/api.yaml`).
- **Only `VSD_DB_APP_PASSWORD` matters to the API.** Both passwords are read only when `vsd-pg` is
  created. Changing `VSD_DB_APP_PASSWORD` in `.env` afterwards locks the API out until the database role
  has the same value (procedure below). Changing `VSD_DB_PASSWORD` afterwards does not affect the API:
  the superuser keeps its old password, so `.env` no longer matches it for a password login over TCP.
  The `psql` commands on this page run inside the `db` container over its local socket, which the image
  trusts without a password, so they work either way. To change one, change it in the database first,
  then in `.env`, then recreate the containers:

  ```bash
  set -a; . ./.env; set +a                                 # the current values
  NEW=$(openssl rand -hex 32)
  printf "ALTER ROLE vsd_app PASSWORD :'pw';\n" | docker compose exec -T db psql -U postgres -d vsd -v ON_ERROR_STOP=1 -v pw="$NEW"   # on stdin: psql fills in :'pw' there, not in -c
  sed -i.bak "s/^VSD_DB_APP_PASSWORD=.*/VSD_DB_APP_PASSWORD=$NEW/" .env && rm .env.bak
  docker compose up -d --wait                              # the api restarts with the new value
  ```

  For the superuser, use `ALTER ROLE postgres` and `VSD_DB_PASSWORD` with the same stdin form.
- **Tables:** `api/schema/0001_initial.sql` and `0002_d63_policy_and_windows.sql` (D63), applied by the
  API at every start (and by every `api.admin` command) and recorded in `schema_migration`; each file is
  applied once, in one transaction. A schema change is a new numbered file, never an edit of a merged one.
  An API older than the database's newest file refuses to start; see
  [Rolling back schema 0002](#rolling-back-schema-0002).
- **Collation C:** the database is created with `--locale=C`, so text order is byte order; the stored
  UTC times rely on it. The tests check it.
- **Privacy in the database log:** the `db` command sets `log_statement=none`,
  `log_min_error_statement=panic`, `log_error_verbosity=terse`, no parameters, no connection lines and
  no client address. A refused write logs one `ERROR` line naming the constraint, never the row: no
  note text, password hash or session hash. The API itself logs only the error's class name.
- **Backups:** none yet; the production backup routine is an open item (P3, D54). The proposed rule: `pg_dump`, encrypted, to the team shared Drive at the end of each window and before each deploy (ADR 0020 point 6, D71, proposed).

### Import the SQLite store (once)

Before PostgreSQL, the API kept everything in one SQLite file on the `vsd-var` volume. That volume is
still mounted, read-only, at `/app/var` in the `api` container, so its data can be imported once into
an **empty** PostgreSQL store:

```bash
docker compose up -d --wait
docker compose exec api python -m api.migrate_sqlite /app/var/api.sqlite
```

It copies the five tables in one transaction, keeps account IDs and the History order, then checks
every table on both sides (row count and SHA-256) before committing; it prints only counts and hashes.
It refuses a store that already has rows (the e2e tests add some, so import first) and never writes the
SQLite file. For a demo, a clean start is usually better: the old data is mock results
([Clean database for a demo](../README.md#clean-database-for-a-demo)). `vsd-var` stays mounted
read-only until the rollback window ends (SDD v2.0 §5.4; Open items).

### Empty the database (keep `vsd-var`)

To start PostgreSQL empty (dev data; the real ModelBundle has
[a store of its own](#real-model-stack-vsd-real) instead), stop the stack and remove only the PostgreSQL volume. Do not use `docker compose down -v` for this: it also
deletes `vsd-var`, the read-only SQLite store kept until the rollback window ends.

```bash
docker compose down                                # stop the stack; both volumes are kept
docker volume ls --filter "label=com.docker.compose.project=$(basename "$PWD")" --format '{{.Name}}' | grep '_vsd-pg$'   # the volume's real name: <project>_vsd-pg
docker volume rm voice-spoofing-detection_vsd-pg   # the name printed above
docker compose up -d --wait                        # a new vsd-pg, with the passwords now in .env
docker compose exec api python -m api.admin create-account analyst01
```

The `docker volume ls` command: run it from the repo folder; it lists only this Compose project's volumes
(Compose labels each volume with its project), never `vsd-real_vsd-pg`.

`docker compose config --volumes` lists the volume only as `vsd-pg`; Docker puts the Compose project
name in front, which is the folder name by default (README, step 1). Instead of removing it, you can
also point the stack at a new `vsd-pg` (another folder name, or `docker compose -p <name>`).

### Rolling back schema 0002

`api/schema/0002_d63_policy_and_windows.sql` (D63) is version 2 in `schema_migration`
(`schema_files()` in `api/repository.py` numbers each file by its four-digit prefix). It is forward-only:
an API image without it refuses to start on a database that has it (`SchemaError`, "the database has
schema versions [2] that this API does not know"). To go back to such an image:

1. **Stop the API:** `docker compose stop api` (with the same `-f` files and project as the running stack).
2. **Preferred: restore the `pg_dump` taken before the deploy** (D71 (6), ADR 0020 point 6, proposed: a backup before each deploy). It
   is the only way to keep the data exactly as it was.
3. **Otherwise run the SQL below.** It deletes every D63 value stored since the deploy (calibrated
   probability, policy values, windows); rows, their eleven schema-1 values, notes, accounts and sessions
   stay. One transaction: an error leaves the database as it was.
   If schema 0003 is applied, run "Rolling back schema 0003" first: every image without 0002 also lacks 0003.

   ```sql
   BEGIN;
   ALTER TABLE analysis_record
       DROP CONSTRAINT analysis_record_d63_all_or_none,
       DROP COLUMN spoof_probability, DROP COLUMN threshold, DROP COLUMN half_width,
       DROP COLUMN target_deferral, DROP COLUMN deferral_on_fit, DROP COLUMN n_spoof_fit,
       DROP COLUMN n_bonafide_fit, DROP COLUMN bundle_manifest_sha256,
       DROP COLUMN windows_json, DROP COLUMN windows_schema_version;
   DELETE FROM schema_migration WHERE version = 2;
   COMMIT;
   ```

   Save it as `rollback_0002.sql` and run it in the `db` container, over its local socket as in the rest of
   this section. On the production host:
   `docker compose -p vsd -f docker-compose.yml -f docker-compose.prod.yml exec -T db psql -U postgres -d vsd -v ON_ERROR_STOP=1 < rollback_0002.sql`;
   the dev stack uses plain `docker compose` (`docker compose exec -T db psql -U postgres -d vsd -v ON_ERROR_STOP=1 < rollback_0002.sql`).
   `tests/api/test_api_rollback_0002.py` runs this exact block (read from this page) on the test database.
4. **Start the previous image tag** (`VSD_IMAGE_TAG`, `docker-compose.prod.yml`).

Starting a D63 image again later re-applies 0002; the D63 values deleted in step 3 do not come back.

### Rolling back schema 0003

`api/schema/0003_live_session.sql` (L1, FR-25) is version 3 in `schema_migration`. It is forward-only: an API
image without it, v0.2.0 included, refuses to start on a database that has it (`SchemaError`, "the database has
schema versions [3] that this API does not know"). To go back to such an image:

1. **Stop the API:** `docker compose stop api` (with the same `-f` files and project as the running stack).
2. **Preferred: restore the `pg_dump` taken before the deploy** (D71 (6), ADR 0020 point 6, proposed: a backup before each deploy). It
   is the only way to keep the data exactly as it was.
3. **Otherwise run the SQL below.** It deletes every live-session metadata record; analysis rows, notes,
   accounts, sessions and sign-in failures stay. One transaction: an error leaves the database as it was.

   ```sql
   BEGIN;
   DROP TABLE live_session;
   DELETE FROM schema_migration WHERE version = 3;
   COMMIT;
   ```

   Save it as `rollback_0003.sql` and run it in the `db` container, over its local socket as in the rest of
   this section. On the production host:
   `docker compose -p vsd -f docker-compose.yml -f docker-compose.prod.yml exec -T db psql -U postgres -d vsd -v ON_ERROR_STOP=1 < rollback_0003.sql`;
   the dev stack uses plain `docker compose` (`docker compose exec -T db psql -U postgres -d vsd -v ON_ERROR_STOP=1 < rollback_0003.sql`).
   `tests/api/test_api_rollback_0003.py` runs this exact block (read from this page) on the test database.
4. **Start the previous image tag** (`VSD_IMAGE_TAG`, `docker-compose.prod.yml`).

Starting an L1 image again later re-applies 0003 with an empty table; the records deleted in step 3 do not come
back.

### Database troubleshooting

- **Compose stops with `set VSD_DB_PASSWORD in .env` or `set VSD_DB_APP_PASSWORD in .env`:** run step 2
  of the README's install. A `.env` from before PostgreSQL lacks both lines; that step adds them.
- **`api` never becomes healthy; `docker compose logs api` says the database is not reachable
  (`StoreError` or `OperationalError`):** `.env` holds a different `VSD_DB_APP_PASSWORD` than when
  `vsd-pg` was created (`VSD_DB_PASSWORD` does not affect the API). Put the old value back, or change it
  as above. For dev data,
  [empty the database](#empty-the-database-keep-vsd-var) instead: the new `vsd-pg` takes the values in
  `.env`.
- **A `vsd-pg` volume created before the `vsd_app` role existed** (an early build of this branch, or
  a volume made by hand): the init script never ran, so there is no `vsd_app` and the tables belong to
  `postgres`. With dev data, [empty the database](#empty-the-database-keep-vsd-var). To keep the data,
  run this once, then `docker compose up -d --wait`:

  ```bash
  set -a; . ./.env; set +a
  docker compose up -d db
  docker compose exec -T db psql -U postgres -d vsd -v ON_ERROR_STOP=1 -v app_pw="$VSD_DB_APP_PASSWORD" <<'SQL'
  CREATE ROLE vsd_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'app_pw';
  ALTER DATABASE vsd OWNER TO vsd_app;
  DO $$
  DECLARE t record;
  BEGIN
    FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
      EXECUTE format('ALTER TABLE public.%I OWNER TO vsd_app', t.tablename);
    END LOOP;
  END $$;
  SQL
  ```

- **`db` exits with "database files are incompatible with server":** the volume was made by another
  PostgreSQL major version. Dump it with the old image (`pg_dump`) and restore it into a new volume, or
  [empty the database](#empty-the-database-keep-vsd-var) for dev data.
- **The API tests are all skipped:** the test database is not running or not at
  `VSD_TEST_DATABASE_URL`; see [Tests and CI](#tests-and-ci).

### nginx (the `web` service)

- **Routes (A2):** `/api/` is proxied to `api:8000`; `/` redirects to `/analyze`; `/signin`,
  `/analyze`, `/history`, `/history/req_<32 hex>`, `/overview` and `/status` serve the app's
  `index.html` with `Cache-Control: no-cache` (a new build is picked up at the next load); `/assets/`
  serves the hashed build files with `immutable`, and a missing one is a 404, never the app. Every other
  path, including `/index.html`, `/history/foo`, `/docs`, `/redoc` and `/openapi.json`, gets a JSON
  `404 not_found`.
- **Headers (A13):** every answer, nginx's own errors and the API's included, carries `Referrer-Policy:
  strict-origin-when-cross-origin`, `X-Content-Type-Options: nosniff` and `Content-Security-Policy:
  default-src 'self'; media-src 'self' blob:; base-uri 'self'; form-action 'self'; frame-ancestors 'none'; object-src 'none'`.
  They live in `deploy/nginx_security_headers.conf`, included in every location (a location with its
  own `add_header` would drop inherited ones). An inline script, a `data:` image or another origin
  would need a CSP change by decision.
- **Errors:** API answers pass through unchanged (`proxy_intercept_errors` off). nginx answers itself
  only with `413 file_too_large` (body above `client_max_body_size 22m`, which sits above the API's own
  limit), `503 analysis_unavailable` (API stopped or silent for 60 s, or 4 uploads already in progress),
  `429 too_many_requests` and
  `404 not_found`, all in the §6 shape with `request_id: null`. An API answer carries `X-Request-ID`,
  an nginx one does not.
- **Rate limit:** `POST /api/session` 10 per minute per client IP, burst 5, `nodelay` (§4.8), plus a global
  30 per minute, burst 10, for every address together. `GET` and `DELETE /api/session` are not limited. In
  production the client IP comes from `X-Forwarded-For`, trusted only from the Funnel sidecar's fixed address
  (`docker-compose.prod.yml`); locally it is the TCP peer.
- **No client IP:** the access log has no address, header or query string; the error log is at `crit`
  (its lines carry a `client:` field); `X-Forwarded-For`, `X-Real-IP` and `Forwarded` are cleared towards
  the API. The IP is used only as the rate-limit key, in nginx memory.
- **Uploads:** nginx buffers each request body before passing it on, under `/var/cache/nginx`, a 96 MiB
  tmpfs (2K x 22 MiB = 88 MiB for K = 2, rounded up to 32 MiB): in memory, never on disk. At most 4
  uploads (`POST /api/analyses`) are in progress at once, for everyone together; the 5th gets nginx's own
  `503 analysis_unavailable` before its body is read. nginx's own `503` carries `Retry-After` too.
- **Restart:** nginx resolves `api` once at start. If the `api` container is recreated (not just
  stopped and started), run `docker compose restart web` too.
- **HTTPS:** plain HTTP, `localhost` only. The `Secure` session cookie works over plain HTTP only on
  `localhost`; any other host needs TLS terminated in nginx first (not part of Stage 17).

Manual check through nginx (test account and password only; `-c`/`-b` keep the session cookie):

```bash
O='Origin: http://localhost:8001'; B=http://localhost:8001; J=$(mktemp)
curl -si $B/docs                                         # 404 not_found from nginx
curl -si $B/                                             # 302, Location: /analyze
curl -si $B/history/req_00000000000000000000000000000000 # 200 text/html, no-cache, the 3 headers
curl -si $B/history/foo                                  # 404 not_found (application/json)
curl -si $B/assets/$(ls web/dist/assets | grep '^index-.*\.js$')   # 200, immutable (same build)
curl -si $B/assets/missing.js                            # 404 not_found, no Cache-Control
curl -si -c $J -H "$O" -H 'Content-Type: application/json' \
     -d '{"username":"analyst01","password":"..."}' $B/api/session   # 200, Set-Cookie vsd_session
head -c 22020096 /dev/zero > /tmp/21m.wav                # 21 MiB: the API's 413 (X-Request-ID set)
head -c 24117248 /dev/zero > /tmp/23m.wav                # 23 MiB: nginx's 413 (no X-Request-ID)
curl -si -b $J -H "$O" -F file=@/tmp/21m.wav $B/api/analyses
curl -si -b $J -H "$O" -F file=@/tmp/23m.wav $B/api/analyses
for i in $(seq 1 8); do curl -s -o /dev/null -w '%{http_code} ' -H "$O" -H 'Content-Type: application/json' \
  -d "{\"username\":\"burst$i\",\"password\":\"y\"}" $B/api/session; done   # 401s, then 429
docker compose stop api; curl -si -b $J $B/api/status    # 503 analysis_unavailable from nginx
docker compose start api
docker compose logs web api | grep -Ei 'client:|172\.|127\.0\.0\.1|192\.168\.|::1|x-forwarded'   # nothing
rm -f /tmp/21m.wav /tmp/23m.wav "$J"
```

The burst uses a different username per request so the API's lockout (5 failures per username) does not
answer `429 account_locked` first.

## Colab

1. Open a notebook from `notebooks/` in Colab (Python 3.13 runtime, GPU when training).
2. The first cell clones the repo at a given branch, prints the Python version and commit hash, and
   runs `pytest`. If the runtime lacks a package, run `pip install -r requirements.txt` first.
3. Mount Drive. Datasets live in `MyDrive/voice-spoofing-detection/raw/...`; **copy them to
   `/content/data/` before heavy I/O** (`AGENTS.md`, Compute and data).
4. Data roots and output folders come from `configs/*.yaml` or CLI arguments. Never hardcode a
   Colab or Drive path in `src/`.
5. Put tokens in Colab secrets or environment variables, never in a notebook cell.

## Weights & Biases (D40)

- W&B accounts sign in through CoreWeave Forge (`forge.coreweave.com`); the SDK and `api.wandb.ai`
  are unchanged.
- Entity `voice-spoofing-detection-must`, project `voice-spoofing-detection` (private, Academic plan).
- Each member uses their own API key, stored only in `.env` locally and in Colab Secrets (key name
  `WANDB_API_KEY`) in notebooks; never in code, cells, commits or prompts.
- W&B receives FoR training and validation metrics and configs only; never audio, test-split or
  external data.
- W&B Training, Sandboxes, Inference and the ARIA agent are not used: data must not leave Colab and
  Drive (D27 for AI tools).

## Datasets and pins

| Dataset | Role | Pin (D21, `configs/audit.yaml`) |
|---|---|---|
| FoR-2sec (Hugging Face `UncovAI/FOR-2sec`) | training, validation, internal test | HF revision `ff8c82c7…9055` |
| DEEP-VOICE (Kaggle) | external test, **touched once** (hard rule 1) | zip SHA-256 `8cb25853…bdcf` |

The audit notebook refuses to run on unpinned or changed data. Pins change only through a new
decision (D21). DEEP-VOICE: only the accesses listed in D20 before the single guarded external run;
`tests/governance/test_deepvoice_access.py` fails CI if its paths appear elsewhere. Datasets are
never committed or redistributed (D25).

### Live Check with a real bundle (opt-in)

The normal end-to-end suite uses the mock and includes destructive outage/lockout
checks. **Do not point it at the real-model stack.** The separate
`npm run test:live-real` command runs only Live Check verification against an
isolated real-bundle development stack, through nginx on a loopback origin.
It never starts/stops Compose or edits a store/config itself.

1. Verify a copy of F5 outside Git, then start an isolated real-model project
   using the Compose files above. Use a separate project/volumes and an unused
   loopback port; ensure its private API config allows that origin. Do not stop
   an existing host/production service or reuse its database for this check.
2. Create a disposable account named `live-smoke` or `live-smoke-<suffix>` in
   that isolated store using `python -m api.admin create-account`. Keep its
   generated password private; never put it in command arguments or a PR.
3. With Node 26.13.0 and the locked Playwright browser installed, provide process
   environment variables `VSD_LIVE_CHECK_URL` (e.g. `http://127.0.0.1:8127`),
   `VSD_LIVE_CHECK_USER`, `VSD_LIVE_CHECK_PASSWORD` and `VSD_LIVE_CHECK_OUT`
   (a new absolute directory outside Git). From `web/`, run:

   ```text
   npm run test:live-real
   ```

The command refuses remote origins, a mock analyzer or a manifest different
from `configs/api.bundle.yaml`. A generated WAV drives Chromium's fake
microphone: no microphone hardware, personal recording or corpus is used.
Both fake-device and fake-UI flags are needed for file-backed capture. It checks
consent, real server windows/warm-up/Stop, a short Stop without a verdict, route
cleanup, interruption, keyboard Start, light/dark axe scans at 1440/1024/390 px
and high-density reflow at 720 CSS px / DPR 2. The temporary generated WAV is deleted afterwards.

`verification.json` records source commit/dirty state, Node/browser versions,
UTC start/end, manifest identity and check results. Existing output is never
overwritten. Traces, video, cookies, passwords and PCM are not exported.
Optional `VSD_LIVE_CHECK_SCREENSHOTS=1` saves only authenticated Live Check
states after sign-in; never a password page. Generated-signal transport checks
are not model-accuracy, hardware microphone, screen-reader, production/Funnel,
P4 capacity or human usability acceptance. The density check is a 200%-equivalent desktop viewport,
not a claim that browser-chrome zoom or text-only scaling was manually operated.

After preserving verification output, disable the disposable account and stop
only the isolated project. Retain its volume until review if needed; never
purge another project's data. Return to the original stack unchanged.

## End-to-end tests (Stage 18)

Playwright drives a real browser against the **real stack**: nginx on http://localhost:8001 in front of the
API (the Compose setup above). Never the Vite dev server: its proxy rewrites `Origin` (A12), so it would hide
exactly the Origin and cookie bugs these tests exist to catch. Chromium runs in CI; Firefox is a local run.

```bash
docker compose up -d                       # the stack, with the three secrets in .env
cd web
npx playwright install chromium firefox    # once; Linux system libraries: sudo npx playwright install-deps
npm run test:e2e                           # Chromium
npm run test:e2e:firefox                   # Firefox
```

- **Always through the scripts** (`web/e2e/run.ts`); a plain `npx playwright test` refuses to start. One
  browser per run.
- **What a run does to the stack:** it restarts the `web` container (nginx's sign-in rate limit starts empty),
  then creates or resets the accounts `e2e-main`, `e2e-invalid`, `e2e-denied`, `e2e-locked` and `e2e-signout` (`api.admin`
  through `docker compose exec -T`, password on stdin). At the end it disables them, which ends their sessions.
  `analyst01` and other accounts are never touched.
- **Projects, per browser:** `<browser>-setup` (sign in, save the session) → `<browser>` (sign-in flows, stub
  pages, the shell and its page-change rules, the HTTP/Origin matrix, security headers, the JSON 404, sign-out as
  `e2e-signout` in its own context, the theme control, the rail status line and its one `GET /api/status`, S10 with Check now, S2 and S3 with a WAV built in the spec) → `<browser>-last`, ordered by dependencies. The
  last project restarts `web` a second time and locks `e2e-locked` through the form (unlocked at the end), then
  **stops the `api` container** and starts it again, three times (outage and Retry; a sign-out that gets nginx's 503 and
  keeps `e2e-main` signed in; S10 Check now → Unavailable with "Last attempt", then Ready). If a run is interrupted, the global
  teardown starts `api` again; otherwise run `docker compose start api`. If an earlier project fails, the last
  one does not run.
- **Accessibility:** axe-core (`@axe-core/playwright`) scans every S1 state the suite reaches, the stub pages
  inside the shell, the shell at 390 px with the drawer closed and open, the rail footer and S1 after sign-out, the rail status line (wide and in the 390 px drawer), S10 Ready (details closed and open) and S10 Unavailable with the api stopped, in light and dark, with the WCAG 2.0/2.1/2.2 A and AA tags (HANDOFF section 13); 0 violations expected. A
  failure lists only rule, impact and selector, never the page's HTML. No rule is disabled; an exclusion is one
  exact rule and selector with its reason, in the spec and the project log.
- **Password:** made for the run (48 hex characters, which always pass the §4.8 rules) and held only in the
  environment of the Playwright process. Set `VSD_E2E_PASSWORD` yourself to use your own (e.g. to grep for it
  afterwards). It is never printed or written: Playwright puts typed text in its step titles, so the tests
  type it through `typeSecret()`, and assertions on it are booleans.
- **Sign-in rate limit:** nginx allows 6 sign-in POSTs at once from a fresh limit and counts every POST to
  `/api/session`, whatever the API answers (`DELETE /api/session` is not limited). A run makes 12 in two segments,
  each after a `restart web`: 6 (setup, invalid, denied, two refused for their Origin, sign-out) and 6 (the lockout:
  5 wrong passwords, then the right one, answered `429 account_locked`). **Both segments are full:** a new sign-in
  POST needs its own segment, opened by another `restart web`. Afterwards `run.ts` counts them in nginx's log: a
  passing run must show exactly 12 and exactly one 429 (0 POSTs means the check read nothing); a failed run at most
  12 and at most one 429.
- **Outputs:** no trace, video or screenshot; the `list` reporter and a JSON report at
  `web/playwright-report/results.json` (plain text). `web/test-results/` and `web/playwright-report/` are
  gitignored and kept out of the web image's build context. The signed-in storage state lives in a private
  temp folder outside the repo and is deleted at the end of the run.
- **Secret scan:** after each run, every output file is scanned for the password, the saved cookie value
  and any `vsd_session=<id>`; Playwright's console output is redacted line by line. A hit fails the run
  with exit code 3 and names the file, never the value.
- **CI** (`e2e` job): a per-run sign-in key and both database passwords from `openssl rand -hex 32`
  (masked), `docker compose up --wait`,
  Chromium only, `npm run test:e2e`. The JSON report is uploaded only when the job fails and the scan is
  clean; `docker compose down -v` always runs.

## Tests and CI

- `pytest -q` from the project venv before every PR, with the test database; paste the real output in
  the PR:

  ```bash
  docker compose --profile test up -d db-test
  REQUIRE_POSTGRES_TESTS=1 VSD_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:55432/postgres .venv/bin/python -m pytest -q
  ```

- **Test database:** `db-test` (Compose profile `test`) is the same PostgreSQL image with its data in
  memory, on `127.0.0.1:55432` only, with no password (trust): never put real data in it. Compose still
  needs the `.env` secrets to read the file. The tests use it as a superuser only to set up: they create
  the `vsd_app` role and one database per test, and the API under test always connects as `vsd_app`.
  `docker compose --profile test stop db-test` stops it.
- **Without it,** the database tests are skipped and the run ends with
  `WARNING: <n> database tests skipped: no PostgreSQL server (set REQUIRE_POSTGRES_TESTS=1 to fail instead)`.
  A run that reached it prints `database tests ran on PostgreSQL 18.7 ...` instead. With
  `REQUIRE_POSTGRES_TESTS=1` an unreachable server fails the run.
- GitHub Actions (`.github/workflows/ci.yml`) runs `pytest -q` on Python 3.13 for every PR and every
  push to `main`, with a PostgreSQL service container (same image) and `REQUIRE_POSTGRES_TESTS=1`, then
  prints the docs reminder. It never downloads datasets.
- **Coverage:** CI adds `--cov=src --cov=api --cov=tools --cov-report=term` through `PYTEST_ADDOPTS`, so
  the `checks` log ends with a line-coverage table (`pytest-cov` is in `requirements.txt`). The same
  locally: `PYTEST_ADDOPTS="--cov=src --cov=api --cov=tools --cov-report=term"` before the pytest command
  above. Without PyTorch the model tests are skipped and the figure is lower
  ([implementation](final/implementation.md)).

## Troubleshooting

- **Problem:** `./scripts/setup.sh: Permission denied` or `bash\r: No such file or directory`.
  **Fix:** run `bash scripts/setup.sh`; line endings are fixed to LF by `.gitattributes` (re-clone
  or `git add --renormalize .` if an old checkout still has CRLF).
- **Problem:** `soundfile` cannot find `libsndfile` on Linux.
  **Fix:** `pip install --force-reinstall soundfile` (the wheel bundles the library), or
  `apt-get install libsndfile1`.
