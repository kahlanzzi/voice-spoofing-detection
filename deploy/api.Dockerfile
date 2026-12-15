# The Stage 17 API image (docs/api_design.md §2, §4.8; docs/setup.md "Running with Docker Compose").
# Build from the repo root: docker compose build api. The context is limited by .dockerignore.
# API dependencies (requirements-api.txt) and CPU torch; the scoring modules of src/ only (no training, tuning or
# evaluation code); no datasets, no model bundle (mounted read-only at run time, D60), no .env.
# Python 3.13.15 is the official version (D15). The tag and digest are pinned together.
FROM python:3.13.15-slim-trixie@sha256:7c61056e61ac89e852de05f3dc6fa51a6dd2181797bceed46aa725dd7cb2cd3b

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# One thread per worker (D53 (1)). torch.set_num_threads(1) limits torch only; numpy and scipy bring their own
# OpenBLAS pool, whose size is read from the environment when the library loads.
ENV OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1

# librosa's first use decorates numba functions, which refuse a process with no writable cache folder; the root
# filesystem is read-only, so docker-compose.yml mounts a tmpfs here.
ENV NUMBA_CACHE_DIR=/var/cache/numba

WORKDIR /app
COPY requirements-api.txt ./
# The same command as .github/workflows/ci.yml (F4 and F5 were built and verified with 2.11.0+cpu).
RUN pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cpu
RUN pip install -r requirements-api.txt

# Non-root user. The store is PostgreSQL (the db service, D53 (4)). /app/var holds only the old SQLite
# file on the vsd-var volume, mounted read-only for the one-time import (python -m api.migrate_sqlite);
# the volume takes this folder's owner when Docker first creates it.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app \
    && mkdir -p /app/var && chown app:app /app/var
COPY api/ api/
COPY src/__init__.py src/
COPY src/bundle/ src/bundle/
COPY src/models/ src/models/
COPY src/preprocessing/ src/preprocessing/
COPY src/risk/ src/risk/
COPY src/training/__init__.py src/training/normalization.py src/training/
COPY configs/api.yaml configs/api.bundle.yaml configs/api_logging.yaml configs/
USER app

EXPOSE 8000
# Liveness only (§4.8 GET /health); Python's urllib because the slim image has no curl.
# The API listens only once every worker is ready: start-period = analysis_worker_start_timeout_s (40, set by D75
# from P4 U5) + 30 s, checked by tests/deploy; a probe that passes sooner makes the container healthy at once.
HEALTHCHECK --interval=10s --timeout=5s --start-period=70s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3).status != 200)"]
# No access log and no proxy headers: no client IP is logged or read (§1, §7). The api logger runs at INFO.
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--ws", "websockets-sansio", \
     "--no-access-log", "--no-proxy-headers", "--log-config", "configs/api_logging.yaml"]
