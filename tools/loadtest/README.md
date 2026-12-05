# P4 load test, part 1 (uploads)

The tools for P4 part 1, built from Iheb's brief of 30 Nov 2026 (the spec: every measurement with its inputs and
outputs; D69 (5)). Part 1 is **measurements only**: no value is decided here. One decision after part 2 records
K, `analysis_timeout_s`, `analysis_retry_after_s`, `analysis_worker_start_timeout_s`, the tmpfs sizes and the
Q1 bound (D53 (3), Execution Plan v3.0 P4). Part 2 (live sessions, V1–V6) comes in a later PR, after L1.

Two programs, because the load and the memory are measured on different machines:

| Program | Runs on | Needs | Does |
|---|---|---|---|
| `python -m tools.loadtest` | the client machine (Iheb's laptop), from the repo root | `requirements.txt` | sign-in once, `/status` and `/limits` checks, uploads, result files |
| `python3 tools/loadtest/host.py` | the production host (Khalil's PC), WSL Ubuntu, from the repo folder | Python 3 standard library, `docker` | container memory, CPU and tmpfs; api restarts (U5); worker memory (U7); `processing_ms` export and purge |

## Safety rules (enforced by the tools)

- The run stops in preflight if `GET /api/status` is not `ready`, reports `mock: true`, or a bundle hash other
  than F4's or F5's (read from `docs/audit_evidence/stage12_bundle/f4_record.json` and
  `docs/audit_evidence/v2_bundle/f5_record.json`).
- Sign-in once per run, the session reused, sign-out at the end: no loop of sign-ins, so no sign-in limit or
  lockout (§4.8). The password is read at a hidden prompt, never from an argument, a file or the environment.
- The audio is synthetic, from a fixed seed, each file's SHA-256 in the result header (D70 (4)); see
  "Audio" below.
- A run stops after 20 consecutive 5xx or network failures, and if a `201` contains a `no_speech` window.
- The host sampler restarts the api container and stops if the containers' summed memory passes 3.3 GiB, so
  the PC cannot go down; the client then stops on its 5xx limit.
- Result files hold no password, session cookie, client address or audio, and must be written outside the
  repository (`--out` inside it is refused). An official run refuses local changes in `tools/loadtest/`.

## Before the window

1. The host runs F5 (`bundle-v2`, after the `v0.2.0` deploy): part 1 runs on F5 only (agreed 3 Dec, Entry 261;
   Execution Plan v3.0 P4), so the F4 fallback of the original P4 card no longer applies. The preflight accepts
   either verified hash (F4 or F5): after it, check that the result header reads `"bundle": "F5"` and stop the
   run if it reads `"F4"`. Close other heavy programs on the host and note what is still running.
2. Khalil creates the account at the start of the window:
   `docker compose -p vsd -f docker-compose.yml -f docker-compose.prod.yml exec api python -m api.admin create-account loadtest`, and sends the password to the
   client operator by private message only.
3. Both machines check out the same `main` commit (the result header records it).

## Run order (part 1, about 2 hours)

Host commands below use `--project vsd --out ~/p4`; client commands use the common options
`--base-url https://<host>.ts.net --username loadtest --host-config <host_config.json> --out <folder outside the
repo> --operator <name> --client-label "<machine>" --network "<network>"`, shown as `…`.

| Step | Host (Khalil) | Client (Iheb) |
|---|---|---|
| 0 | `host.py config --host-label "Khalil PC" --out ~/p4/host_config.json`, then send that file to the client (it holds config values, tmpfs sizes and image IDs, no secret) | |
| 1 | `host.py u5` (quiet host: 5 api restarts, start seconds each) | |
| 2 | `host.py sample --label preflight` | `python -m tools.loadtest preflight …` |
| 3 | `host.py sample --label U1` | `python -m tools.loadtest u1 …` (20 repeats each of the 3 s WAV, max WAV, max FLAC) |
| 4 | `host.py sample --label U2 --tmpfs` (U6) | `python -m tools.loadtest u2 …` (levels 1–4, 300 s each, 30 s pauses) |
| 5 | `host.py sample --label U3` | `python -m tools.loadtest u3 …` (K + 1 concurrent, 3 rounds) |
| 6 | `host.py u7` (restart, READY, wait, read VmHWM; per file) | `python -m tools.loadtest u7 …` (upload when the host says READY) |
| 7 | | `python -m tools.loadtest summarize <all client files>` (U4: the largest latency at K, every 504 and nginx 503) |
| 8 | the backup (runbook), then copy the client files to the host and run `host.py export-purge <client files>`; until a backup and restore has been tested, add `--export-only` and keep the rows (agreed 5 Dec) | |

Stop a `sample` with Ctrl+C after its client run ends. U2 at levels K and K + 1 gives U6 (K stays 2 in part 1;
K above 2 only after the Q1 bound, D71 (9)).

## How to stop a run

- **Client:** Ctrl+C. The threads stop within a second and the summary is still written (`"stopped"`).
- **Host sampler:** Ctrl+C. Its own safety stop restarts the api container (above).
- **Emergency:** Khalil stops the stack as in the runbook; the client then stops on its 5xx limit.

## What the results mean

- **Who answered.** Every non-201 is labelled `api` (it has `X-Request-ID`), `nginx` (a §6 error with
  `request_id: null` and no `X-Request-ID`) or `edge` (Funnel, the sidecar, the network). nginx turns its own
  502 and its 60 s read timeout into `503 analysis_unavailable` with `Retry-After`, the same code as the API's
  full pool (`deploy/nginx.conf`), so a `503/nginx` is never API capacity, and U4 counts it with the 504s.
- **Three times per upload.** `latency_s` is the client's total; `send_s` is the time to hand the whole body to
  the network (nginx buffers the body before the API sees it); `processing_ms` is the server's own time,
  stored but not returned (api_design §5), exported on the host by `export-purge` and joined by `request_id`.
  If `send_s` dominates in U2, the level measures the client's upload speed, not K (preflight records it as
  `uplink_mbit_s`).
- **Retry-After.** U2 waits `Retry-After` after a 503 (as a real client should) unless
  `--no-honor-retry-after`.

## Audio

`audio.py` makes every file from seed 2026: a sum of 27 tones from 125 Hz to 3,375 Hz at about −20 dBFS,
with no gap, made with integer arithmetic (the same bytes on every processor; the WAV hashes are pinned in
the tests). D17's filter is an energy rule: a 20 ms frame counts as speech above −50 dBFS, and a window is
kept when half its frames pass (`configs/preprocessing.yaml` "silence"). The tests run the real F3 mono, resample
and `speech_mask` on every file: every frame passes, so D63 cannot drop a window. `python -m tools.loadtest audio
--out <folder>` writes the files and their SHA-256.

| File | Format | Rate | Channels | Length | Bytes | Used by |
|---|---|---|---|---|---|---|
| `short_wav` | WAV | 16 kHz | 1 | 3 s | 96,044 | U1, preflight |
| `max_wav` | WAV | 87 kHz | 2 | 60 s | 20,880,044 | preflight, U1–U3, U7 |
| `max_flac` | FLAC | 192 kHz | 8 (2 with signal, 6 silent) | 60 s | about 8.8 MB | U1, U7; `422 recording_too_large` after the Q1 fix |
| `bound_mono_wav` | WAV | 192 kHz | 1 | 54.6 s | 20,971,520 (the size limit) | U7 |
| `bound_flac` | FLAC | 96 kHz | 2 | 54.6 s | about 2.6 MB | U7 (exactly 10,485,760 samples) |

## Result files

One JSON Lines file per run: a `header` record, then one `request` record per upload, then a `summary`. The host
writes its own files (`*_host_sample.jsonl`, `*_host_u5.jsonl`, `*_host_u7.jsonl`, `*_host_processing_ms.jsonl`)
with the same UTC timestamps, so samples line up with requests. The decision PR commits them under
`docs/audit_evidence/p4/<run>/` after a secret and token check.

## Development

The tests need no network: `python -m pytest -q tests/loadtest`. To try the client against a local stack, run
the API and use `--base-url http://localhost:<port>` with `--allow-mock` (the mock analyzer) and
`--allow-dirty` (uncommitted changes); both are recorded in the header, and no official run uses them.
