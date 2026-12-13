# P4 load test: part 1 (uploads) and part 2 (live sessions)

The tools for P4, built from Iheb's brief of 30 Nov 2026 (the spec: every measurement with its inputs and
outputs; D69 (5)). Both parts are **measurements only**: no value is decided here. One decision after part 2
records K, L, `analysis_timeout_s`, `L_MAX`, `analysis_retry_after_s`, `analysis_worker_start_timeout_s`, the
tmpfs sizes and the Q1 bound (D53 (3), Execution Plan v3.0 P4). Part 2 (V1–V6) is in
[Part 2](#part-2-live-sessions-v1v6) below; it needs L1 (`/api/live`) on the stack, so `v0.3.0` on the host.

Two programs, because the load and the memory are measured on different machines:

| Program | Runs on | Needs | Does |
|---|---|---|---|
| `python -m tools.loadtest` | the client machine (Iheb's laptop), from the repo root | `requirements.txt` (part 2 also uses its `websockets` pin, L1's) | sign-in once, `/status` and `/limits` checks, uploads, live sessions, result files |
| `python3 tools/loadtest/host.py` | the production host (Khalil's PC), WSL Ubuntu, from the repo folder | Python 3 standard library, `docker` | container memory, CPU and tmpfs; api restarts (U5); worker memory (U7); `processing_ms` export and purge; `live_session` export (part 2) |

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

## Part 2: live sessions (V1–V6)

From the brief's part 2 table, against `/api/live` as built in L1 (`docs/api_design.md` §4.9,
`api/live_protocol.py`). The client signs in once, passes the session cookie and the Origin of `--base-url` in the
WebSocket handshake, and streams part 1's signal at 48 kHz mono (`pcm_s16le`) in 100 ms messages (9,600 B) at
real-time pace, so D17's energy filter keeps every window, as for uploads. Window latency is measured on the client:
from the message holding a window's last sample to that window's `window_update`. The server's own per-session
p50/p95/max are exported on the host with `host.py export-live`, for comparison.

| Command | Brief | What it does | Expected |
|---|---|---|---|
| `v1 --seconds 60` | V1 | one session | `final`, close 1000, every window kept |
| `v2 --levels 1 2 3 --level-seconds 120` | V2 | each level alone, then each level again with K threads of maximum WAV uploads | close 1000 per session (a `1013`, e.g. `live_overloaded`, is a result, not a failure) |
| `v3 --seconds 30` | V3 | L sessions, then one more | the extra one: `analysis_unavailable`, `retry_after_s`, close 1013 |
| `v4` | V4 | one message of exactly `max_message_bytes`, then one byte more | `message_too_large`, close 1009 |
| `v5` | V5 | one session past `max_session_s` of stream time (about 10 min) | `live_too_long`, close 4408 |
| `v6 --audio-seconds 4` | V6 | a little audio, then silence | `live_idle_timeout`, close 4408, about `idle_timeout_s` after the last audio |

**Setups.** L (`live_sessions_max`) is 1 in the deployed config, so V2's 2 and 3 sessions need L = 3. Two setups,
each with its own `host_config.json` written by `host.py config` after the change, never mixed:
- **A, L = 1:** V1, V3, V4, V5, V6.
- **B, L = 3:** V2 (`v2` refuses to start if L is below its top level).
L is changed in the production `api.yaml` on the `vsd-prod-config` volume, then the api is restarted; the image
and the tag do not change. Restore L = 1 after the window. The part 2 run sheet gives the exact steps.

**Live stop rules** (on top of part 1's):
- a `window_update` labelled `no_speech`;
- a refused handshake, or a session ending without a close frame or with 1011 or 1012 (the API failed or
  restarted, as after the host sampler's 3.3 GiB stop);
- a `ready` whose `max_message_bytes`, `idle_timeout_s` or `max_session_s` differs from the host config
  (stale host config, or a config change during the window), or `ready.is_mock` not `false`;
- in V2's alone phase, a session refused at admission (`analysis_unavailable`, close 1013): every level is at
  most L, so the refusal means a slot was not free, not a measurement. In the mixed phase a 1013 is a result.
The expected refusals above (1009, 1013, 4408) are measurements.

The host config must have the `live_*` values: `host.py config` writes them on a stack with L1 (`null` on
`v0.2.0`, which part 1 used), and every `v*` command stops before the password prompt without them.

**Host, during and after the runs:** `host.py sample --label V<n>` alongside each run, as in part 1; after the
window, `python3 tools/loadtest/host.py export-live --project vsd --out ~/p4 <client V files>` writes
`*_host_live_session.jsonl` (end reason, window counts, latency p50/p95/max in ms per session). Export only: no
row is deleted.

**Result files:** after the `header`, a `live_setup` record (rate, message size, live config, the audio's
SHA-256), one `session` record per session (session ID, `ready` values, error code, close code,
`retry_after_s`, windows received), one `window` record per `window_update` (index, label and latency; never a
probability or a result), V2's upload `request` records (with `live_sessions` and `phase: mixed`), and the
`summary` with a `live` part. `summarize` adds the same `live` part for part 2 files.

## Development

The tests need no outside network: `python -m pytest -q tests/loadtest` (the live tests run a scripted
`/api/live` on 127.0.0.1). To try the client against a local stack, run the API and use
`--base-url http://localhost:<port>` with `--allow-mock` (the mock analyzer, or an unknown bundle) and
`--allow-dirty` (uncommitted changes); both are recorded in the header, and no official run uses them.
`/api/live` refuses the mock analyzer at `start` (L1-R2), so the `v*` commands need a stack with a real bundle
(`vsd-real`) or another non-mock analyzer.
