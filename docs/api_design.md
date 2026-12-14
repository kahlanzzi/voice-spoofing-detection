# API design: backend ↔ analyst web app (Stage 17)

- **Status:** Approved (PR #65, Donia, 2026-10-30).
- **Owner:** Iheb Zemzemi (Part E). **Reviewers (D26):** Donia Mabrouk, Malak Ben Salem, Khalil Dridi.
- **Serves:** the Stage 17 API (`api/`, FastAPI) and the Stage 18 web app (`web/`, React, D38).
- **Sources:** [HANDOFF.md](design/HANDOFF.md) §1, §11, §12; the
  [prototype v4](design/analyst-console-prototype.html); Protocol v1.0 §11
  ([experimental_protocol.md](experimental_protocol.md)); [architecture.md](architecture.md) §4–5;
  [ADR 0008](decisions/0008-web-frontend-react.md).

[D63](decisions/0016-calibrated-spoof-probability.md) is implemented for uploads: a result carries the
unrounded calibrated spoof probability, the policy values it was decided with and its ordered 2 s windows
(sections 4.3–4.5, 5, 7), and a recording with no kept window is `422 no_speech`. The live WebSocket
(section 4.9), with the D63 fields of section 5 "D63 live event", is built in L1 (project log Entry 296).

## 1. Principles

- The API is the only source of verdicts, upload limits and statistics. The web app computes none
  of them and holds no risk-policy logic (ADR 0008 §3, §4, §8; NFR-08).
- Every result is decision support, not proof of fraud. The `notice` field says so on every result.
- Errors never carry a verdict: no `prediction`, `confidence` or `risk_level` in any error (NFR-06).
- No audio, original file name or IP address is ever stored (FR-09, NFR-04).

## 2. Conventions

- **Base path:** every endpoint is under `/api` (for example `POST /api/analyses`). The web app
  reaches it on the same origin through nginx, which serves the app and proxies `/api` to the
  `api` container. No CORS is needed or enabled.
- **Routing (nginx):** `/api/` is proxied. `/` redirects (302) to `/analyze`, and the app routes
  `/signin`, `/analyze`, `/history`, `/history/req_<32 hex>`, `/overview` and `/status` serve the
  built app's `index.html` (`Cache-Control: no-cache`). `/assets/` serves the built files only
  (`immutable`, a missing file is a 404). Every other path, including `/index.html` and
  `/history/<anything else>`, gets nginx's `404 not_found`, so FastAPI's `/docs`, `/redoc` and
  `/openapi.json` are not reachable through nginx (`deploy/nginx.conf`; team decision A2).
- **Security headers (nginx, A13):** every answer, the API's and nginx's own errors included, carries
  `Referrer-Policy: strict-origin-when-cross-origin` (never `no-referrer`, which would make the
  browser send `Origin: null`), `X-Content-Type-Options: nosniff` and a same-origin
  `Content-Security-Policy` (`deploy/nginx_security_headers.conf`).
- **Transport:** plain HTTP on `http://localhost:8001` only. The `Secure` cookie works over plain HTTP
  only on `localhost` (section 4.8). Any other host needs TLS terminated in nginx first; that is a
  deployment step, not part of Stage 17.
- **Format:** JSON, field names in `snake_case`. File upload is the only multipart request.
- **Times:** UTC, ISO 8601 with `Z` (for example `2026-10-30T09:14:05Z`). **Dates** in queries:
  `YYYY-MM-DD`, read as days in the statistics time zone (section 9).
- **Request IDs:** made by the server, `req_` + 32 lowercase hex characters from a random UUID
  (the prototype shows a shortened form, `req_8fa98c02`). The browser never makes one.
- **Verdict values:** `synthetic`, `uncertain`, `authentic` (the §11 `prediction`).
  **Risk values:** `LOW`, `MEDIUM`, `HIGH`.

## 3. Endpoints at a glance

Paths are relative to `/api`.

| Method | Path | Purpose | Prototype screen |
|---|---|---|---|
| GET | `/status` | Service and bundle status | S10 System status; rail status line |
| GET | `/limits` | Accepted formats, size and duration caps | S2 Upload, S3 File selected |
| POST | `/analyses` | Analyze one recording | S4 Processing, S5 Error, S6 Result |
| GET | `/analyses` | Stored results, filtered and paged | S7 History |
| GET | `/analyses/{request_id}` | One stored result with its note | S8 Analysis details |
| PUT | `/analyses/{request_id}/note` | Save or remove the analyst note | S6 and S8 note panel |
| GET | `/stats` | Operational figures for a period | S9 Overview |
| POST | `/session` | Sign in (section 4.8) | S1 Sign in |
| GET | `/session` | Who am I | S1 on load |
| DELETE | `/session` | Sign out | Rail sign-out, D1 |
| GET | `/live` | Live analysis, WebSocket (section 4.9; built in L1) | Live check screen (D67) |
| GET | `/health` | Container liveness, no data | none |

## 4. Endpoints

### 4.1 `GET /status`

Request: no parameters.

Response `200`:

```json
{
  "state": "ready",
  "checked_at": "2026-10-30T09:14:05Z",
  "checks": { "analysis": "available", "history_and_stats": "available" },
  "versions": { "model_version": "mock", "profile_version": "preprocessing-v1", "policy_version": "risk-v1" },
  "bundle_manifest_sha256": null,
  "deferral_on_fit": 0.0993,
  "mock": true
}
```

- `state`: `ready`, `degraded` or `unavailable`. `unavailable` when analysis is unavailable.
  **Open decision 7:** the rule for `degraded` (prototype proposal: analysis works, History or
  statistics do not).
- `checks.history_and_stats` is `available` when a read-only query on the §7 database succeeds
  within a short timeout. The check never writes. A failure is reported here, never as an error.
- The connection check on S10 is done by the browser: no answer means "cannot reach the service".
- `versions`, `bundle_manifest_sha256`, `deferral_on_fit` and `mock` come from the analyzer
  (section 8). With the MockAnalyzer the manifest hash is `null`; with the real bundle it is the pinned
  F4 hash and `mock` is `false`.
- The endpoint reports problems in its body; it answers `200` even when `state` is `unavailable`.
- Sessions use the same store, so if the store cannot be read, the session check answers
  `500 internal_error` before `GET /status` runs; the app treats a `500` or no answer from `/status`
  as Unavailable.
- Needs a session (section 4.8).

Status codes: `200`; `401`; `500 internal_error`.

### 4.2 `GET /limits`

Request: no parameters.

Response `200`:

```json
{
  "formats": ["wav", "flac", "mp3"],
  "max_size_bytes": 20971520,
  "max_duration_s": 60,
  "max_decoded_samples": 10485760,
  "audio_deletion": "Deleted when processing finishes"
}
```

- All five values come from config. **Open decision 2:** the real limits; the values above are the
  prototype mock.
- `max_decoded_samples` (D71 (8), proposed): channels × frames after decoding, checked by the API only. The
  browser does not check it: its decoder resamples to the audio context's rate, so it cannot count the file's
  own frames.
- Size is in bytes so the browser compares it with `File.size` directly (the prototype mock used
  `max_size_mb`).
- The browser runs the same checks before upload, using these values only (NFR-08), except
  `max_decoded_samples` (API only, bullet above). If this call fails, the app keeps analysis off (S2
  "limits unavailable").
- Needs a session (section 4.8).

Status codes: `200`; `401`; `500 internal_error`.

### 4.3 `POST /analyses`

Request: `multipart/form-data` with one part, `file`. The server reads only the extension from the
part's file name, then discards the name. The part's content type is ignored.

Response `201`, header `Location: /api/analyses/{request_id}`, body = `AnalysisDetail` (section 5): the eight
§11 fields plus `spoof_probability`, `threshold`, `uncertain_band`, `policy_provenance` and `windows`. It is
built from the record the API has just stored (`api/routers/analyses.py`, `record_of` then `to_detail`), so
`GET /analyses/{request_id}` returns the same values. A real result (values illustrative):

```json
{
  "prediction": "authentic",
  "confidence": 0.81,
  "risk_level": "LOW",
  "model_version": "cnn-v1",
  "profile_version": "preprocessing-v1",
  "policy_version": "risk-v1",
  "request_id": "req_8fa98c02e4b14d0c9a1f3b7d6e5c2a10",
  "notice": "Decision support only. This result estimates whether the recording is synthetic. It does not prove fraud and does not verify identity.",
  "spoof_probability": 0.19403017526413812,
  "threshold": 0.633,
  "uncertain_band": [0.269, 0.997],
  "policy_provenance": { "threshold": 0.633, "half_width": 0.364, "target_deferral": 0.1, "deferral_on_fit": 0.0993,
                         "n_spoof_fit": 1000, "n_bonafide_fit": 1000, "model_version": "cnn-v1",
                         "bundle_manifest_sha256": "…64 lower-case hex characters…" },
  "windows": [
    { "index": 0, "start_s": 0.0, "end_s": 2.0, "p": null, "label": "no_speech" },
    { "index": 1, "start_s": 2.0, "end_s": 4.0, "p": 0.1514230918884277, "label": "authentic" },
    { "index": 2, "start_s": 4.0, "end_s": 6.0, "p": 0.2366372586398485, "label": "authentic" }
  ]
}
```

A mock result (`analyzer: mock`) has the same keys with `spoof_probability`, `threshold`,
`uncertain_band`, `policy_provenance` and `windows` all `null`: the MockAnalyzer has no calibrated
probability (`api/analyzer.py`, `MockAnalyzer`).

**Processing order.** The `Origin` and session checks (section 4.8) run first, before the body is
read; their errors carry `request_id: null` in the body. The upload is given its request ID next, so
every upload error below carries it. Then the API takes one of the K analysis workers (D53 (2);
`analysis_workers`, section 9), before it reads the body, so at most K uploads are in the temp folder at
once. If all K are busy, the answer is `503 analysis_unavailable` with a `Retry-After` header
(`analysis_retry_after_s` seconds), the body is drained unread, and no step below runs. There is no
queue. The worker is released when the request ends, on success and on every error below.

| Step | Check | On failure |
|---|---|---|
| 1 | Extension (lower case) is in `formats` | `415 unsupported_format` |
| 2 | Size cap (see the first note below); stream the file to a temp file in chunks and stop as soon as it passes `max_size_bytes` | `413 file_too_large` |
| 3 | File is not empty (more than 0 bytes) | `422 empty_file` |
| 4 | Decodes with `soundfile`; a file that decodes to 0 frames counts as empty | `422 corrupt_audio`; `422 empty_file` for 0 frames |
| 5 | Duration (frames ÷ sample rate) ≤ `max_duration_s` | `422 recording_too_long` |
| 5b | Decoded size (channels × frames) ≤ `max_decoded_samples`, after the duration check (D71 (8)) | `422 recording_too_large` |
| 5c | Every decoded sample is finite (no NaN or infinity), after the bound check | `422 corrupt_audio` |
| 6 | `analyzer.analyze(path)` in the request's worker process, within `analysis_timeout_s` | `422 no_speech` (no kept window, below), `503 analysis_unavailable`, `504 analysis_timeout`, `500 internal_error` |
| 7 | Store the analysis record (section 7) | `500 internal_error` |

- **Size protection (step 2):** Starlette reads the whole multipart body before the handler runs,
  so the handler's streamed check cannot stop a large upload on its own. The real protection is
  nginx's body-size limit plus a `Content-Length` check before the body is parsed. The streamed
  check in the handler is the second line of defence. `Content-Length` counts the whole multipart
  body, so the `Content-Length` check and the body limit allow 64 KiB of multipart framing above
  `max_size_bytes`; the streamed check enforces the exact cap on the file bytes.
- The temp file has a random name in the configured temp folder. It is deleted when the request
  ends, on success and on every error (NFR-03). **Open decision 4:** what happens if deletion fails.
- No record is stored when any step fails. A verdict is returned only after the record is stored,
  so every shown result can be found again in History.
- On `504` the API kills the worker process running that analysis, stores nothing, and starts a
  replacement worker (D53 (2)). The temp file is deleted after the worker is gone.
- Stage 18: the prototype's timeout screen must not say a late result will appear in History;
  with this contract a server timeout stores nothing.
**Windows (D63, ADR 0016; D5, D17).** The analyzer (section 8) cuts the decoded recording into every
complete, non-overlapping 2 s window from its start (`src/preprocessing/windows.py`); a trailing fragment
shorter than 2 s is dropped. Each window goes once through the bundle's frozen preprocessing profile and is
kept if its speech fraction is at least 0.50 (D17, the profile's `external_min_speech_fraction`). Each kept
window is scored and calibrated once; the file's `spoof_probability` is the unrounded mean of the kept
windows' `p` (D34), and `prediction`, `confidence` and `risk_level` come from that same mean
(`src/risk/aggregate.py`). A dropped window stays in `windows` with `p: null` and `label: "no_speech"`, and
is not in the mean: `p` is `null` if and only if `label` is `no_speech`. One or two kept windows give a
normal result; D52's three-kept-window warm-up applies to live analysis only.

**No kept window: `422 no_speech`.** A recording with no complete window that survives D17 answers
`422 no_speech` (section 6) with the request ID, and nothing is stored. This includes every recording
shorter than 2 s: intake has no minimum duration (`api/intake.py:172` checks only the maximum), so such a
recording reaches the analyzer and has no complete window. The API writes exactly one line for it, at
INFO on the `api` logger: `analysis rejected: request_id=req_… error=no_speech`; no audio, request body or
file name. The worker that answered stays in the pool. The web app's own `no_speech` error kind (S5, 11th)
is open UI work; until then the app shows it as an unexpected service error.

Status codes: `201`; `400 invalid_request` (no `file` part); `413`; `415`; `422`; `401`/`403`
(section 4.8); `503`; `504`; `500`.

### 4.4 `GET /analyses`

Query parameters:

| Name | Meaning | Default |
|---|---|---|
| `verdict` | Repeatable: `?verdict=synthetic&verdict=uncertain`. None given = all verdicts | all |
| `from`, `to` | Inclusive day range (`YYYY-MM-DD`) | no limit |
| `q` | Part of a request ID, case-insensitive | none |
| `note` | `missing` (no note) or `present` (has a note), D67 | all |
| `page` | Page number, from 1 | 1 |
| `page_size` | Items per page, 1 to `page_size_max` | 10 |

Response `200`:

```json
{
  "items": [ { "analysis": { "...AnalysisSummary: 8 §11 fields + 4 D63 fields...": "" }, "created_at": "2026-10-30T09:14:05Z", "note": null } ],
  "total": 37,
  "page": 1,
  "page_size": 10,
  "counts": { "synthetic": 9, "uncertain": 6, "authentic": 22 }
}
```

- `items`: stored results (`StoredAnalysis`, section 5), newest first. Each `analysis` is an
  `AnalysisSummary`: no `windows` (the History query does not read them).
- `total`: number of results matching all filters.
- `counts`: results per verdict matching `from`, `to`, `q` and `note`, **ignoring** the verdict filter, so
  each verdict chip shows how many results it would add (as in the prototype).
- A page past the last one returns `200` with empty `items` and the correct `total`.
- Newest first means by `created_at`; results stored in the same second come last-stored first.
- `from` and `to` are exactly `YYYY-MM-DD` and are read as UTC days while `stats_time_zone` is `UTC`
  (open decision 6); no time-zone conversion is done. Any other `stats_time_zone` stops the API at start.
- `q` matches anywhere in the request ID, ignoring case; an empty `q` is no filter; a `q` that matches
  nothing returns empty `items`, not an error.
- `note` filters the presence of the separate note row before counting and paging. Omit it for all
  records; an empty or unknown value is `400 invalid_request`. Saving a note moves a result into
  `present`; replacing it keeps it there; removing it (section 4.6) moves it into `missing`.
  Combine it with repeated verdicts, dates and request-ID search. For the D67 Flagged reviews queue,
  use `?verdict=synthetic&verdict=uncertain&note=missing` (Pending), or `note=present` (Reviewed).
- `counts` always lists all three verdicts, with 0 when there are none. A repeated `verdict` counts once.
  Unknown query parameters are ignored. If `page_size_max` is below 10, the default `page_size` is `page_size_max`.
- `page < 1`, `page_size` out of range, an unknown `verdict` or `note`, a malformed date, or `from` after
  `to` → `400 invalid_request`.
- Items include `confidence` because they carry the whole §11 object. The History table does not
  show it (HANDOFF §10).
- Items keep the scalar D63 fields (`spoof_probability`, `threshold`, `uncertain_band`,
  `policy_provenance`; all `null` for mock and older results); the `windows` array comes only from
  `POST /analyses` and `GET /analyses/{request_id}`.

Status codes: `200`; `400`; `401`/`403`; `500`.

### 4.5 `GET /analyses/{request_id}`

Response `200`: one stored result as `StoredAnalysisDetail` (section 5): `analysis` is the `AnalysisDetail`,
with the same values `POST /analyses` returned, beside `created_at` and `note`. Used by S8, and by S6 if the
page is reloaded.
- An ID that does not have the request-ID form (section 2) also answers `404 not_found`.

Status codes: `200`; `404 not_found` (unknown ID: S8 "unknown request ID"); `401`/`403`; `500`.

### 4.6 `PUT /analyses/{request_id}/note`

Request body: `{ "text": "Called back on the known number; caller confirmed." }`

Response `200`: `{ "note": { "text": "…", "updated_at": "2026-10-30T09:20:11Z", "updated_by": "analyst01" } }`

- One note per analysis; a new `PUT` replaces it.
- Empty text (after trimming spaces) removes the note; the response is `{ "note": null }`.
- Text longer than `note_max_chars` → `400 invalid_request`.
- Spaces and line breaks at the start and end are removed before the length check and before storing;
  length is counted in characters (Unicode code points).
- The body is exactly `{ "text": <string> }`, sent as `application/json` and at most
  12 × `note_max_chars` + 1 KiB bytes; a missing or non-string `text`, any other field, or a larger body
  → `400 invalid_request`.
- `updated_at` is set by the server at every save. Removing a note that does not exist also answers
  `{ "note": null }`.
- The note records the account that last saved it: `updated_by` is that account's username (section
  4.8). A new `PUT` by another account replaces the text and the author. Removing the note keeps no
  author. `updated_by` is `null` for notes saved before sign-in existed. The note text is never logged.
- The note is stored in its own table and never changes the analysis record (FR-11).

Status codes: `200`; `400`; `404 not_found`; `401`/`403`; `500`.

### 4.7 `GET /stats`

Query parameters: `from`, `to` (inclusive days). Without them: the last 7 days, including today.

Response `200`:

```json
{
  "from": "2026-10-24",
  "to": "2026-10-30",
  "time_zone": "UTC",
  "generated_at": "2026-10-30T09:14:05Z",
  "today": { "date": "2026-10-30", "total": 12 },
  "total": 214,
  "counts": { "synthetic": 41, "uncertain": 23, "authentic": 150 },
  "uncertain_share": 0.1075,
  "median_processing_ms": 840,
  "awaiting_note": { "total": 18, "recent": [ { "analysis": { "...": "" }, "created_at": "…", "note": null } ] },
  "days": [ { "date": "2026-10-24", "synthetic": 5, "uncertain": 3, "authentic": 20, "total": 28 } ],
  "monitoring_marker": { "deferral_on_fit": 0.0993, "policy_version": "risk-v1", "mock": true }
}
```

- `awaiting_note`: synthetic or uncertain results with no note; `recent` holds the 6 newest, as
  `StoredAnalysis` items (`AnalysisSummary`, no `windows`), as in History.
- `days` lists every day of the period, with zeros for empty days.
- `uncertain_share` = uncertain ÷ total; `null` when total is 0.
- A figure the service cannot compute is `null`; the app shows "Not available" for that figure
  only (S9 "one figure unavailable").
- `monitoring_marker` comes from the analyzer (section 8), never from a constant in code
  (ADR 0008 §8).
- **Open decision 6:** the time zone used to count days (config; UTC for now).
- No accuracy, EER or other quality metric, no per-analyst figure, nothing from DEEP-VOICE
  (ADR 0008 §8).
- Malformed date or `from` after `to` → `400 invalid_request`.
- Only `from` given: `to` is today. Only `to` given: `from` is 6 days before `to`.
- A period longer than 366 days, or one that would start before 0001-01-01, → `400 invalid_request`.
- `today` is always the current day in `stats_time_zone`, with its total across all verdicts, whatever
  `from` and `to` are. Its `date` is the date of `generated_at`.
- `total`, `counts`, `days`, `uncertain_share`, `median_processing_ms` and `awaiting_note` cover the period
  only. For the same `from` and `to`, `total` and `counts` equal those of `GET /analyses`.
- `uncertain_share` is rounded to 4 decimal places. `median_processing_ms` is the middle `processing_ms` of
  the period, or the mean of the two middle values rounded to the nearest integer (halves up); `null` when
  total is 0. `awaiting_note.recent` is newest first, ordered as in History.
- Stats and History count every stored result, mock or real; `is_mock` is not a filter.
  `monitoring_marker.mock` describes the analyzer now loaded. A store holds one kind only: at every start
  the API refuses a store with any row whose `is_mock` differs from the loaded analyzer's `mock`
  (`MixedStoreError`), so the figures never mix the two. The real bundle runs on a store of its own
  (`docs/setup.md` "Real model stack (vsd-real)"). The check is at start only.
- Dates use the §4.4 rules (exactly `YYYY-MM-DD`, a real date). Unknown query parameters are ignored. All
  figures are read in one consistent snapshot. A failed read → `500 internal_error`.

Status codes: `200`; `400`; `401`/`403`; `500`.

### 4.8 Sign-in and sessions

**Decided (D47, [ADR 0011](decisions/0011-analyst-sign-in-sessions.md), team, 2026-11-01):** open
decision 1, Option A: username + password, with a server-side session held in a cookie. Accounts are
created by an administrator; there is no self-signup. Values marked *proposed* in section 9 are for
the team to confirm in review.

#### Endpoints

| Method | Path | Purpose | Needs a session |
|---|---|---|---|
| POST | `/session` | Sign in | no |
| GET | `/session` | Who am I | yes |
| DELETE | `/session` | Sign out | yes |
| GET | `/health` | Liveness for the container health check | no |

**`GET /health`.** Response `200`, always exactly `{ "ok": true }` while the process is up. It needs no
session and no `Origin`, reads no database, calls no analyzer, returns no version, hash or count, and
writes no log line. It is liveness only: readiness stays in `GET /status`, which needs a session. The Step 8
Docker health check calls it.

**`POST /session`.** Request body, `application/json`, exactly:

```json
{ "username": "analyst01", "password": "correct horse battery staple" }
```

Response `200`, with `Set-Cookie` (see Cookie below):

```json
{ "username": "analyst01", "signed_in_at": "2026-11-01T09:00:00Z", "expires_at": "2026-11-01T21:00:00Z" }
```

- `username` is compared in lower case. `password` is never trimmed or changed.
- A missing or non-string field, an empty field, any other field, a `password` longer than
  `password_max_chars` or a body over 4 KiB → `400 invalid_request`. The app checks for empty
  fields first (S1 field errors), so this is a second check.
- Checks run in this order, and the first one that fails gives the answer:
  1. The username is locked (Lockout below) → `429 account_locked`. The password is not checked.
  2. Unknown username or wrong password → `401 invalid_credentials`. For an unknown username,
     the password is still verified against a fixed dummy argon2id hash, so both cases take the
     same time. The response body is identical in both cases.
  3. Correct password, but the account is disabled → `403 access_denied`. This neither counts as a
     failed sign-in nor resets the failure count.
  4. Success: the failure count for this username is reset, and a new session is created. A
     session cookie already sent with the request is deleted first, so the session ID is always
     new (no session fixation).
- The account store cannot be read or written → `503 sign_in_unavailable` on the `/session` routes.
  On any other route, a session check that cannot read the store → `500 internal_error`.
- `expires_at` is the absolute end of the session. The idle limit can end it earlier.

**`GET /session`.** Response `200`: the same shape as sign-in. The app calls it on load to see whether
a session already exists. No session → `401 session_expired`.

**`DELETE /session`.** Deletes the session row and clears the cookie. Response `204`, no body. No
valid session → `401 session_expired`; the cookie is cleared anyway. Sign-out takes effect at once
and asks for no confirmation. The unsaved-note dialog (D1) belongs to the app.

#### Which routes need a session

Every route under `/api` needs a valid session except `POST /session` and `GET /health`. **This
includes `GET /status` and `GET /limits`.** It also includes unknown paths and methods under `/api`:
without a session they answer `401 session_expired`, not `404` or `405`.
The sign-in screen (S1) calls only `GET /session` and
`POST /session`. Limits are needed from S2 on, and the status line and S10 from the rail, so both are
read after sign-in. `/status` exposes the model versions and the bundle hash, and nothing calls it
before sign-in. The container health check uses `GET /health`, which carries no data.

Session and Origin checks run in middleware, before the route and before any request body is
read. An upload without a session is therefore refused before it is parsed, and before the upload
is given its request ID (`request_id: null` in the body).

#### Cookie

`Set-Cookie: vsd_session=<id>; HttpOnly; Secure; SameSite=Strict; Path=/api`, with no `Domain` and
no `Max-Age` (it is a browser-session cookie; the server enforces the lifetimes).

- The session ID is 32 random bytes from `secrets.token_urlsafe(32)` (43 URL-safe characters,
  256 bits).
- **Stored hashed:** the database keeps only the SHA-256 of the ID (hex). Anyone who reads the
  database file, a backup or the volume gets no usable session. A fast hash is enough because the
  ID is 256 random bits, not a password. Lookup by hash keeps an index.
- The `__Host-` prefix is not used because it requires `Path=/`.
- `Secure` stays on in every environment. Browsers accept it on `http://localhost`, and tests use
  an `https://` base URL.

#### Sessions

Sessions are stored in the database (`session` table, section 7).

- **Idle limit** `session_idle_minutes`: a session unused for longer than this is ended.
  `last_seen_at` is updated on every request that has a valid session.
- **Absolute limit** `session_absolute_hours`, counted from sign-in. It is never extended.
- An ended session, an unknown ID or no cookie → `401 session_expired`, and the response clears
  the cookie. Expired rows are deleted when they are found and at each sign-in.
- Sign-out deletes the session row.
- Setting a new password, or disabling an account, deletes **all** sessions of that account.
- Several sessions per account are allowed (for example, two browsers).

#### Accounts

- Accounts are created only with an admin command on the server, `python -m api.admin`.
  Subcommands: `create-account <username>`, `set-password <username>`, `disable <username>`,
  `enable <username>` and `unlock <username>`. The password is typed twice at a hidden prompt
  (`getpass`), never given on the command line or in a file. There is no signup endpoint and no
  password-change endpoint in v1.
- Usernames: 3 to 64 characters from `a–z 0–9 . _ -`, stored in lower case, unique, never renamed
  or deleted. An account that is no longer needed is disabled.
- Passwords: at least `password_min_chars` and at most `password_max_chars` characters (Unicode
  code points), with no other composition rules. They are hashed with **argon2id** (`argon2-cffi`,
  pinned in Step 7b; its RFC 9106 low-memory profile: t = 3, m = 64 MiB, p = 4, 16-byte salt). A
  stored hash with older parameters is rehashed at the next successful sign-in.
- **Recovery:** the analyst asks an administrator, who runs `set-password`. This ends all of the
  account's sessions.

#### Lockout and rate limit

- **Lockout (API):** after `lockout_threshold` consecutive failed sign-ins for one username, that
  username is locked for `lockout_minutes`. While it is locked, every sign-in for it answers
  `429 account_locked`, even with the right password. The count resets on success, when a lock
  ends, or when the last failure is more than `lockout_minutes` old. An admin `unlock` also resets it.
- The count is kept per submitted username, known or not, under the **HMAC-SHA-256** of the
  lower-case username, keyed with a server secret (`sign_in_failure`, section 7). An unknown
  username therefore locks the same way, and lockout does not reveal whether a username exists.
  The typed text is never stored. A plain hash would let anyone holding a leaked database file
  guess offline any password that was typed into the username field. Without the key that is not
  possible.
- The key `VSD_SIGNIN_HMAC_KEY` (at least 32 random bytes, hex) is read from the environment: `.env`
  locally (its name only in `.env.example`) and a secret in deployment. It is never in the repo,
  `configs/` or a log. The API refuses to start without it. Changing the key only resets the failure
  counts.
- **Accepted risk:** anyone who knows a username can lock that analyst out for `lockout_minutes` by
  failing on purpose. nginx's per-IP limit only slows this down. The remedy is an admin `unlock`. The
  team accepts this knowingly (D47, ADR 0011).
- **Rate limit (nginx):** nginx limits `POST /api/session` per client IP (`signin_rate_per_minute`,
  `signin_burst`, with `nodelay`: requests within the burst are answered at once, not queued) and
  answers over-limit requests itself with `429 too_many_requests` in the section 6 shape. `GET` and
  `DELETE /api/session` are not limited. Behind the production Funnel sidecar, the client IP is the address
  Tailscale puts in `X-Forwarded-For`, trusted only from the sidecar's fixed address (ADR 0020 point 7). A
  second, global limit (30 per minute, burst 10, the same for every address together) bounds sign-in
  whatever the address. The IP stays in nginx memory only; the API never sees or stores it (§1). nginx
  stops floods before they reach argon2, and lockout stops slow guessing against one account. In
  production the API runs only behind nginx. In development there is no IP limit, and lockout
  still applies.

#### CSRF

- Every request that changes data must carry an `Origin` header equal to one of `allowed_origins`:
  `POST /analyses`, `PUT /analyses/{request_id}/note`, `POST /session` and `DELETE /session`. A missing
  or other `Origin` → `403 origin_not_allowed`, checked before the session.
- `SameSite=Strict` is a second line of defence. GET routes change nothing (the `last_seen_at`
  update is not a user action).
- No CORS: the app is same-origin through nginx (section 2).

#### Errors for S1

| S1 state | Answer |
|---|---|
| Invalid credentials | `401 invalid_credentials`: same body for an unknown username and a wrong password |
| Access denied | `403 access_denied`: correct password, account disabled |
| Temporarily locked | `429 account_locked` |
| Sign-in service unavailable | `503 sign_in_unavailable`. nginx's `429 too_many_requests`, its `503 analysis_unavailable` (API not reachable) and a network failure also show this state. |
| Expired session (notice) | `401 session_expired` from any other route |

All of them use the section 6 shape with `request_id: null`, as do `401 session_expired` (no valid
session) and `403 access_denied` (signed in, not allowed; reserved earlier and kept).

#### Privacy and logging

- Never logged, and never in a response body: passwords, session IDs, their hashes, the `Cookie`
  header and the request body of `POST /session`. The session ID leaves the server only in `Set-Cookie`. A failed sign-in is logged without the username, because a
  password is sometimes typed into that field. A successful one is logged with the account ID only.
- nginx logs no client address: its access-log format has no address, request header or query string,
  and its error log, whose lines carry a `client:` address field, runs at `crit` only. It clears
  `X-Forwarded-For`, `X-Real-IP` and `Forwarded` towards the API. The address is used only as the
  rate-limit key, in nginx memory.
- The §1 and §7 rules do not change. The `session` table has no IP or user-agent column, and no
  audio, file name or IP is stored anywhere.

### 4.9 `GET /live` (WebSocket)

**Built in L1 (project log Entry 296; D51 (b), D52, D53 (2), (6), D63; FR-22–FR-25, UC-12, UC-13).**
`api/routers/live.py` (socket, timers, pool, record) and `api/live_protocol.py` (messages, windows,
values). This is the contract the Live check screen (D67) is built against; review by Khalil. Where SDD v2.0 §3.2 and §4.2 speak of the streaming endpoint, this section is its
contract (SDD v2.1 points here). The browser opens `wss://<host>/api/live`; on the dev stack
`ws://localhost:8001/api/live`.

#### Handshake

- The section 4.8 checks apply to the handshake, but today's middleware does not run them on it:
  `SessionGuard` passes every non-`http` ASGI scope through (`api/session_guard.py:124`), and
  `needs_origin()` checks only POST, PUT and DELETE (`api/session_guard.py:92`). L1 therefore checks
  the handshake explicitly, before `accept`, in this order:
  - `Origin` missing or not in `allowed_origins` → refused, no upgrade. (A WebSocket handshake is not
    covered by the same-origin policy, so this check is what stops another site from opening a socket
    with the analyst's cookie.)
  - No valid session (the `vsd_session` cookie, `Path=/api`, is sent by the browser on this
    same-origin request) → refused, no upgrade.

  A refusal is an HTTP denial response in the section 6 shape: `403 origin_not_allowed`, `401
  session_expired`, and `500 internal_error` if the session store fails [verified: uvicorn 0.54 with
  `--ws websockets-sansio`, `deploy/api.Dockerfile`, which offers the `websocket.http.response`
  extension]. Under a server without that extension the socket is closed before accept, which answers
  HTTP 403. `tests/api/test_api_live_handshake.py` covers each refusal, the foreign `Origin` included.
- A failed handshake gives the page no HTTP status (the browser reports only a failed connection), so
  the client calls `GET /session` first, as the session guard already does, and treats a failed
  handshake after a valid session as "service unavailable".
- After the upgrade, if `L` live sessions are already open (`live_sessions_max`, D53 (2)), the server
  sends one `error` with `analysis_unavailable` and `retry_after_s`, then closes with 1013. `L` is
  counted per API process; the stack runs one uvicorn process.
- **Mock analyzer (L1-R2, proposed in the L1 PR for Khalil's confirmation):** a `start` while the
  MockAnalyzer is active is refused with `analysis_unavailable` and `retry_after_s`, close 1013, so no
  `window_update` is ever built from mock values and `ready.is_mock` is `false` in L1.
- `live_idle_timeout_s` also runs before `start` (L1 Q1): a socket that sends no `start` in time ends
  with `live_idle_timeout`, close 4408, and holds its admission slot no longer.

#### Messages

Text messages are JSON objects with a `type`. Audio travels only in binary messages.

**Client → server**

| Message | Shape | When |
|---|---|---|
| `start` | `{"type": "start", "sample_rate": 48000, "format": "pcm_s16le"}` | First message, exactly once. `sample_rate` is an integer from `live_sample_rate_min` to `live_sample_rate_max` (8,000–192,000 Hz, *proposed*); `format` is `pcm_s16le` only. |
| audio | binary: mono PCM, signed 16-bit little-endian, at `sample_rate` | After `ready`, any number. Each message holds whole samples (even byte count) and at most `live_max_message_bytes`. |
| `stop` | `{"type": "stop"}` | Once, when the user presses Stop. |

The client sends mono (it downmixes), at its own capture rate; it never resamples. Resampling to the
profile rate is the server's (D52 (1)).

**Server → client**

| Message | Shape | When |
|---|---|---|
| `ready` | `{"type": "ready", "session_id": "live_…", "window_s": 2, "warmup_kept_windows": 3, "max_message_bytes": 65536, "idle_timeout_s": 30, "max_session_s": 600, "is_mock": false}` | Once, after a valid `start`. The values come from config and D52; the client uses them, never constants. `is_mock` would be true under the MockAnalyzer; in L1 a start under it is refused (L1-R2, Handshake above), so it is always `false`. |
| `window_update` | D63 `LiveWindowUpdate`, unchanged (section 5) | Once per complete window, in index order. |
| `trend` | `{"type": "trend", "window_index": 4, "last5_mean_p": 0.15 \| null}` | Right after each `window_update`, same `window_index`. No label (D52 (7)). |
| `final` | `{"type": "final", "session_id": "live_…", "windows_total": 14, "windows_kept": 11, "running_result": RunningResult \| null}` | Once, after `stop`, when every complete window has its `window_update`. Then the server closes with 1000. |
| `error` | `{"type": "error", "error": {"code": "…", "message": "…", "request_id": null}, "session_id": "live_…" \| null, "retry_after_s": 30}` | Once, then the server closes (table below). `retry_after_s` only with `analysis_unavailable`. No probability, verdict or window (FR-23). |

`session_id` is `live_` plus 32 lowercase hex characters, random, generated by the server; it names the
metadata record (section 7) and the log events, and nothing else. It exists from `ready` on: an `error`
before `ready` carries `session_id: null` and no record is written.

#### Message order (L1-R3)

| Phase | Accepted | Then | Anything else |
|---|---|---|---|
| Before `start` | `start` (valid) | `ready`; streaming | `invalid_request` (audio, `stop`, not JSON, unknown `type`); a bad `sample_rate` or `format` is `unsupported_audio`; both 4400 |
| Streaming | audio; `stop` | windows answered in order; at `stop`, draining | `invalid_request` 4400 (a second `start`, odd byte count, any other text) |
| Draining (after `stop`) | nothing | `final` once every queued window has its `window_update`, then close 1000 | `invalid_request` 4400 (audio, a second `stop`, any text) |

A text message must be exactly `{"type": "start", "sample_rate", "format"}` or `{"type": "stop"}`, with no
other key (section 5); anything else is `invalid_request`, close 4400.

#### Windows (D52, D63)

- Window *i* holds the received samples from `2·i·sample_rate` (inclusive) to `2·(i+1)·sample_rate`
  (exclusive), counted from the first audio message. `start_s = 2i`, `end_s = 2i + 2`: **stream time**,
  not wall-clock time; a pause in the stream does not create a gap.
- A window is processed when its last sample has arrived. It goes through the same per-window path as
  upload windows (D63): the frozen F3 profile on that window (D39: channel mean, `soxr_hq` to 16 kHz,
  20 ms frame-RMS edge trim at −50 dBFS, centred pad/crop to 32,000 samples, loudness mode `none`;
  D52 (1)), then the deployed bundle. So a live session and an upload of
  the same samples form the same windows with the same values (D52 (5)).
- Kept if at least 50 % of the window's frames are speech by the F3 speech detector (D17, D52 (3));
  otherwise `p: null`, `label: "no_speech"`, still sent and still in the timeline, never in the mean.
- `running_result` follows D52 (5)–(6) and D63: `null` until 3 kept windows, then the frozen threshold
  and band applied to the unrounded mean `p` of all kept windows since `start`. The trend (D52 (7))
  comes from the server as its own message, `trend`, sent right after each `window_update`: the
  unrounded mean `p` of the last 5 kept windows, `null` until 5 windows are kept. The client draws it
  without a label and computes nothing (section 1); D63's `window_update` is unchanged.
- At `stop`, a remainder shorter than 2 s is dropped (D52 (2)). `final.running_result` is the last
  `running_result`, and **`null` if fewer than 3 windows were kept** (D52 (6); L1-R1, built as written;
  section 10, question B, stays open).

#### Capacity, limits and timing (D53)

- Windows run in the same process pool of K workers as uploads (D53 (2)). Each session has at most one
  window in flight and at most `live_window_backlog` complete windows waiting (2, *proposed*). A window
  counts as waiting until it holds a worker (L1 Q5), so one waiting for a free worker counts too.
- A waiting window waits for a free worker at most `analysis_timeout_s`; if none frees up, the session
  ends with `analysis_unavailable` (close 1013). It is never dropped silently, because a missing kept
  window would change the mean (see section 10, question A). More waiting windows than
  `live_window_backlog` end the session with `live_overloaded` (close 1013).
- A window whose analysis passes `analysis_timeout_s` ends the session with `analysis_timeout` (close
  1013); the worker is terminated and replaced as for uploads (D53 (2)).
- A binary message above `live_max_message_bytes` → `message_too_large`, close 1009 (D53 (6)). No audio
  for `live_idle_timeout_s` → `live_idle_timeout`, close 4408. A session longer than
  `live_max_session_s` of stream time → `live_too_long`, close 4408.
- The session is checked at each window and counts as activity, like a request (section 4.8). Signed
  out, disabled, or past its absolute limit → `session_expired`, close 4401.
- Latency per window = from its last sample's arrival to its `window_update` being sent. The values are
  kept per session (p50, p95, max) for P4 part 2 and `L_MAX` (NFR-01); no latency target is claimed here.
  p50 and p95 use NumPy's default linear method, the same as `tools/loadtest/results.py`; each value is
  rounded to whole milliseconds, like `processing_ms`.
- `windows_total` (in `final` and the record) counts the windows that got a `window_update`;
  `windows_kept` the kept ones among them.

#### Errors and close codes

| Code | Close | When |
|---|---|---|
| — | 1000 | After `final` (normal end). |
| `invalid_request` | 4400 | Not JSON, unknown `type`, `start` missing, repeated or not first, audio before `ready`, odd byte count. |
| `unsupported_audio` | 4400 | `sample_rate` out of range or not an integer; `format` not `pcm_s16le`. |
| `message_too_large` | 1009 | A binary message above `live_max_message_bytes`. |
| `analysis_unavailable` | 1013 | `L` sessions already open; analyzer not loaded; no free worker within `analysis_timeout_s`. With `retry_after_s` = `analysis_retry_after_s`. |
| `live_overloaded` | 1013 | More than `live_window_backlog` complete windows waiting. |
| `analysis_timeout` | 1013 | One window's analysis passed `analysis_timeout_s`. |
| `session_expired` | 4401 | The D47 session ended during the stream. |
| `live_idle_timeout` | 4408 | No audio for `live_idle_timeout_s`. |
| `live_too_long` | 4408 | Stream time passed `live_max_session_s`. |
| `internal_error` | 1011 | Anything unexpected. |

1009, 1011 and 1013 are standard WebSocket close codes (message too big, internal error, try again
later); 4400, 4401 and 4408 are in the application range 4000–4999. If the client disconnects without
`stop`, the server stops at once, discards waiting windows and writes the metadata record with
`end_reason: disconnected`.

#### Privacy and storage (D51, NFR-03, NFR-04, UC-12)

- Audio is held in memory per window and discarded after its analysis; never written to disk, tmpfs or
  logs. Per-window values are sent to the client and not stored (UC-12: "Audio and per-window values
  are processed in memory only").
- One metadata record per session (FR-25), written at every end, `disconnected` included: section 7,
  `live_session`.
- One service-log event at start and one at the end: `session_id`, `account_id`, sample rate, window
  counts, end reason, latency p50/p95/max. No audio, no window values, no client address.

#### Example (values illustrative)

```text
→ GET /api/live  (Origin: https://<host>, Cookie: vsd_session=…)      ← 101 Switching Protocols
→ {"type": "start", "sample_rate": 48000, "format": "pcm_s16le"}
← {"type": "ready", "session_id": "live_3f9c…", "window_s": 2, "warmup_kept_windows": 3,
   "max_message_bytes": 65536, "idle_timeout_s": 30, "max_session_s": 600, "is_mock": false}
→ [binary 9,600 B] [binary 9,600 B] …        (100 ms per message at 48 kHz s16)
← {"type": "window_update", …, "window": {"index": 0, "start_s": 0, "end_s": 2, "p": null,
   "label": "no_speech"}, "running_result": null}
← {"type": "trend", "window_index": 0, "last5_mean_p": null}
← {"type": "window_update", …, "window": {"index": 1, "start_s": 2, "end_s": 4, "p": 0.12,
   "label": "authentic"}, "running_result": null}
← {"type": "trend", "window_index": 1, "last5_mean_p": null}
   … two more kept windows …
← {"type": "window_update", …, "window": {"index": 4, "start_s": 8, "end_s": 10, "p": 0.18,
   "label": "authentic"}, "running_result": {"spoof_probability": 0.15, "prediction": "authentic",
   "confidence": …, "risk_level": "LOW"}}
← {"type": "trend", "window_index": 4, "last5_mean_p": null}
→ {"type": "stop"}
← {"type": "final", "session_id": "live_3f9c…", "windows_total": 5, "windows_kept": 4,
   "running_result": {"spoof_probability": 0.15, "prediction": "authentic", "confidence": …,
   "risk_level": "LOW"}}
← close 1000
```

`…` in a `window_update` stands for the D63 identity and policy fields (`model_version`,
`profile_version`, `policy_version`, `bundle_manifest_sha256`, `threshold`, `uncertain_band`,
`policy_provenance`), present in every one.

#### Notes for the builders (not contract)

- **Consumer review:** [Khalil's source-pinned follow-up](live_contract_review.md#follow-up-findings--6-december-2026)
  records the short-Stop interpretation, mock-event shape and Stop/message-ordering questions
  for Iheb, plus L1/L2 integration cases. L1 answers them as R1 (short Stop as written), R2 (mock
  refused at `start`, proposed for Khalil's confirmation) and R3 (the message-order table above).
- **nginx (done in L1):** `location = /api/live` in `deploy/nginx.conf` with `proxy_http_version 1.1`,
  constant `Upgrade` and `Connection` headers (no request-header variable), the server's
  `proxy_set_header` lines repeated (a location with its own drops them), so `X-Forwarded-For`,
  `X-Real-IP` and `Forwarded` stay blanked towards the API, and the security-headers include. The
  server's 60 s `proxy_read_timeout` stays above `live_idle_timeout_s` (`tests/deploy/test_nginx_conf.py`).
- **CSP (unchanged):** `deploy/nginx_security_headers.conf` has `default-src 'self'` and no `connect-src`;
  CSP Level 3 makes `'self'` match the `ws:`/`wss:` variants of the page's origin. Verified: Chromium on the
  CI stack (http → ws:), by `web/e2e/live.spec.ts`, which opens the socket from the page and expects no
  "Content Security Policy" console message (CI e2e); https → wss: through Funnel is checked at the L1
  deploy (production runbook Part E, step E11). Not verified in Safari; the demo uses Chrome (Donia's review
  of #236). There is no `Permissions-Policy` header, so the microphone is not blocked by the server.
- **Logs (done in L1):** uvicorn's own handshake lines carry the client address, so
  `api/logging_filters.py` drops them (`configs/api_logging.yaml`). After each denial response uvicorn
  also logs `ERROR: ASGI callable returned without completing handshake.`: upstream, harmless.
- **Open (L1):** (1) a client that sends a few bytes just inside `live_idle_timeout_s`, again and again,
  holds an admission slot for long: there is no wall-clock cap in L1, only stream time
  (`live_max_session_s`). (2) A record write that hangs in the database delays the process exit: it runs
  in a worker thread, which cancelling does not stop; the lifespan waits `database_timeout_s`, then logs
  and cancels it. (3) `L` is counted per API process; more uvicorn processes would each admit `L`.
- **Browser capture (L2):** an AudioWorklet module must be a same-origin file under `/assets/`, not a
  `blob:` URL (the CSP allows `blob:` for media only). The page converts float samples to s16 and sends
  about 100 ms per message (9,600 B at 48 kHz), far under the cap.
- **Microphone and HTTPS:** browsers allow `getUserMedia` only on HTTPS or `localhost`, so the
  production host needs its `https://….ts.net` origin (hosting amendment, in review) and the D69 (3)
  laptop fallback uses `localhost`.

## 5. Shapes

Every shape forbids unknown fields (`api/schemas.py`).

| Shape | Fields | Notes |
|---|---|---|
| `AnalysisResponse` | `prediction`, `confidence`, `risk_level`, `model_version`, `profile_version`, `policy_version`, `request_id`, `notice` | The approved §11 base shape, unchanged by D63 (exactly 8 fields). Mirrored by the web app's TypeScript type (ADR 0008 §3). The D63 shapes below extend it. |
| `AnalysisSummary` | the 8 `AnalysisResponse` fields, `spoof_probability`, `threshold`, `uncertain_band`, `policy_provenance` | History and stats items (sections 4.4, 4.7). |
| `AnalysisDetail` | the `AnalysisSummary` fields, `windows` | `POST /analyses` (section 4.3); `analysis` of `GET /analyses/{request_id}`. |
| `StoredAnalysis` | `analysis` (an `AnalysisSummary`), `created_at`, `note` (`{text, updated_at, updated_by}` or `null`) | History and stats items. |
| `StoredAnalysisDetail` | `analysis` (an `AnalysisDetail`), `created_at`, `note` | `GET /analyses/{request_id}`. |
| `PolicyProvenance` | `threshold`, `half_width`, `target_deferral`, `deferral_on_fit`, `n_spoof_fit`, `n_bonafide_fit`, `model_version`, `bundle_manifest_sha256` | Below. |
| `AnalysisWindow` | `index`, `start_s`, `end_s`, `p`, `label` | Below. |
| `Error` | `error.code`, `error.message`, `error.request_id` | Section 6. |

**D63 fields (ADR 0016).**

- `spoof_probability`: number in `[0, 1]` or `null`; the unrounded mean of the kept windows' `p`. The verdict,
  `confidence` and `risk_level` come from this same unrounded mean. `confidence` stays rounded to two
  decimals; clients never derive `p` from it.
- `threshold`: number in `[0, 1]` or `null`.
- `uncertain_band`: `[threshold - half_width, threshold + half_width]` or `null`, computed by the server from
  the stored threshold and half-width (`api/routers/analyses.py`, `_d63_fields`), the same bounds
  `three_way_decisions` uses: authentic when `p < lower`, uncertain when `lower <= p < upper`, synthetic when
  `p >= upper`. It is **not clamped** to `[0, 1]`: a band reaching past 0 or 1 is returned as computed.
- `PolicyProvenance`: `threshold` in `[0, 1]`, `half_width` in `[0, 1]`, `target_deferral` in `[0, 1]`,
  `deferral_on_fit` in `[0, 1]` (the rate achieved on the fit data), `n_spoof_fit` and `n_bonafide_fit`
  integers above 0, `model_version`, `bundle_manifest_sha256` (64 lower-case hexadecimal characters).
  Copied from the verified bundle's `RiskPolicy` and manifest of the response's `policy_version`, never
  typed by hand.
- `AnalysisWindow`: `index` integer from 0, `start_s` ≥ 0 (inclusive), `end_s` > 0 (exclusive), both in
  seconds from the start of the recording; `p` number in `[0, 1]` or `null`, required (never omitted),
  unrounded; `label` one of `synthetic`, `uncertain`, `authentic`, `no_speech`. `p` is `null` if and only
  if `label` is `no_speech`. Windows are in order and do not overlap; a 60 s upload has at most 30.
- **All or none:** `spoof_probability`, `threshold`, `uncertain_band` and `policy_provenance` are all set
  (real result) or all `null` (mock or older result); `windows` is present if and only if
  `spoof_probability` is. A response that breaks this is never sent: the API answers
  `500 internal_error` and stores nothing.
- **Mock and older results:** every D63 field is `null`: MockAnalyzer results, and rows stored before
  schema 0002 (section 7). Clients do not infer values from `confidence`.
- **D63 live event (D52 WebSocket, built in L1):**
  `LiveWindowUpdate = {type: "window_update", model_version: string, profile_version: string,
  policy_version: string, bundle_manifest_sha256: string, threshold: number, uncertain_band:
  [number, number], policy_provenance: PolicyProvenance, window: AnalysisWindow,
  running_result: RunningResult | null}`. Before the three-kept-window warm-up, each event still
  contains that window's value or `no_speech` marker (`p` is null if and only if its label is
  `no_speech`); no-speech windows stay in the timeline but do not contribute to the running mean.
  `running_result` is null before warm-up. After warm-up,
  `RunningResult = {spoof_probability: number, prediction: synthetic | uncertain | authentic,
  confidence: number, risk_level: LOW | MEDIUM | HIGH}`; probability is the unrounded running mean
  and confidence is computed from that same mean. Error events contain no probability, verdict or
  window. The client never derives a label or verdict. This changes only D63's data fields; ADR 0014
  still controls capture lifecycle and retention.
- Zero kept windows (`422 no_speech`) and the one- and two-window rule: section 4.3. Window storage:
  section 7.

`processing_ms` and the mock flag are stored but not returned per item; they feed `GET /stats`
and `GET /status`.

## 6. Errors

Every error uses one shape:

```json
{ "error": { "code": "corrupt_audio", "message": "The recording could not be decoded.", "request_id": "req_8fa98c02e4b14d0c9a1f3b7d6e5c2a10" } }
```

| Code | HTTP | When | Prototype state |
|---|---|---|---|
| `unsupported_format` | 415 | Extension not in `formats` | S3 check (browser), repeated by the API |
| `file_too_large` | 413 | Body passes `max_size_bytes` | S3 check, repeated by the API |
| `recording_too_long` | 422 | Duration passes `max_duration_s` | S3 check, repeated by the API |
| `recording_too_large` | 422 | Channels × frames pass `max_decoded_samples` | API only; shown as S5 File too large (input) |
| `empty_file` | 422 | 0 bytes, or decodes to 0 frames | S3 check, repeated by the API |
| `corrupt_audio` | 422 | `soundfile` cannot decode it, or a decoded sample is NaN or infinite | S5 Corrupt audio (input) |
| `no_speech` | 422 | No complete window survives D17 (D63), including recordings shorter than 2 s; nothing is stored | New S5 no-speech error kind (11th; UI work open, until then Unexpected service error) |
| `analysis_unavailable` | 503 | Analyzer not loaded or refusing work; or all K analysis workers busy, then with `Retry-After` (section 4.3); also a §4.9 close reason | S5 Analysis service unavailable |
| `analysis_timeout` | 504 | Analyzer did not finish in `analysis_timeout_s`; also a §4.9 close reason | S5 Request timeout |
| `session_expired` | 401 | No cookie, unknown, idle or expired session (section 4.8); also a §4.9 close reason | S5 / S1 Expired session |
| `access_denied` | 403 | Correct password but account disabled; or signed in, not allowed (section 4.8) | S1 Access denied |
| `invalid_credentials` | 401 | Unknown username or wrong password, same body for both (section 4.8) | S1 Invalid credentials |
| `account_locked` | 429 | Username locked after failed sign-ins (section 4.8) | S1 Temporarily locked |
| `too_many_requests` | 429 | nginx rate limit on `POST /api/session`, per IP or global (section 4.8) | S1 Sign-in service unavailable |
| `sign_in_unavailable` | 503 | Account store cannot be read or written | S1 Sign-in service unavailable |
| `origin_not_allowed` | 403 | Missing or other `Origin` on a request that changes data (section 4.8) | none (the app is same-origin) |
| `not_found` | 404 | Unknown request ID or route | S8 Unknown request ID |
| `internal_error` | 500 | Anything unexpected, including a failed store; also a §4.9 close reason | S5 Unexpected service error |
| `invalid_request` | 400 | Bad query or body (**proposal beyond the agreed list**); also a §4.9 close reason | none (the app prevents these) |
| `invalid_request` | 405 | Method not allowed on a known path | none (the app never sends these) |
| `unsupported_audio` | — | WebSocket close 4400, no HTTP status: `sample_rate` out of range or not an integer, or `format` not `pcm_s16le` (section 4.9) | L1 (Live check) |
| `message_too_large` | — | WebSocket close 1009, no HTTP status: a binary message above `live_max_message_bytes` (section 4.9) | L1 (Live check) |
| `live_overloaded` | — | WebSocket close 1013, no HTTP status: more than `live_window_backlog` complete windows waiting (section 4.9) | L1 (Live check) |
| `live_idle_timeout` | — | WebSocket close 4408, no HTTP status: no audio for `live_idle_timeout_s` (section 4.9) | L1 (Live check) |
| `live_too_long` | — | WebSocket close 4408, no HTTP status: stream time passed `live_max_session_s` (section 4.9) | L1 (Live check) |

Rules:

- No error contains `prediction`, `confidence`, `risk_level` or any partial result.
- `request_id` is the upload's ID for errors from `POST /analyses` after the ID is assigned;
  otherwise `null`. A network failure in the browser has no request ID at all (HANDOFF §12).
- `message` is one plain sentence for logs and support. The web app shows its own wording per
  `code` (HANDOFF §8) and never displays raw server text.
- FastAPI's default error bodies (validation `422`, `HTTPException`, unhandled `500`) are replaced
  by this shape. No stack trace or internal path ever reaches the client.
- nginx passes every API answer through unchanged (`proxy_intercept_errors` off), including the API's
  own `413`, `503` and `504`. Its body-size limit is set above the API's (`max_size_bytes` + 64 KiB) and
  its proxy timeouts above `analysis_timeout_s`, so the API's codes reach the app first. nginx answers
  itself only in these cases, in this shape with `request_id: null` and no `X-Request-ID` header:
  `413 file_too_large` (body above its own limit), `503 analysis_unavailable` (API not reachable or
  silent past the proxy timeout, or all 4 upload slots of `POST /api/analyses` in use; with `Retry-After` equal to
  `analysis_retry_after_s`), `429 too_many_requests` (`POST /api/session` rate limit) and
  `404 not_found` (a path it does not route, section 2).

## 7. Storage

Six tables (the sixth, `live_session`, built in L1), in PostgreSQL (D53 (4);
`api/schema/0001_initial.sql`, `0002_d63_policy_and_windows.sql` and `0003_live_session.sql`; setup:
`docs/setup.md` "Database"; rollback: "Rolling back schema 0003", then "Rolling back schema 0002"):

**Schema 0002 (D63, ADR 0016).** `api/schema/0002_d63_policy_and_windows.sql` adds ten nullable columns
to `analysis_record`: `spoof_probability`, `threshold`, `half_width`, `target_deferral`, `deferral_on_fit`
(`DOUBLE PRECISION`), `n_spoof_fit`, `n_bonafide_fit` (`INTEGER`), `bundle_manifest_sha256` (`TEXT`),
`windows_json` (`JSONB`) and `windows_schema_version` (`SMALLINT`). Its CHECKs: the four probabilities and
rates and `half_width` `BETWEEN 0 AND 1` (which also rejects NaN and ±Infinity), counts above 0, the hash
64 lower-case hex characters, `windows_json` a JSON array of 1 to 30 entries (a `CASE`, so a non-array fails
the CHECK instead of making `jsonb_array_length` raise), `windows_schema_version = 1`, and `analysis_record_d63_all_or_none`: the ten
values are all set (a real result) or all `null` (a mock result, or a row stored before 0002). Adding the
columns rewrites no row; older rows read back with every D63 value `null`. `uncertain_band` is not stored.

- **Applied** like every schema file: at API start and by `api.admin` (`AnalysisRepository.create_schema`),
  in one transaction under the schema advisory lock, together with its `schema_migration` row (version 2).
- **Forward-only:** never edited after merge (a change is a new numbered file). An API without 0002
  refuses to start on a database that has it (`SchemaError`, "schema versions [2] that this API does not
  know"); to go back, see `docs/setup.md` "Rolling back schema 0002".
- **Window array:** validated before it is written (`api/windows_schema.py`, schema version 1: 1 to 30
  entries; exactly `index`, `start_s`, `end_s`, `p`, `label`; `index` 0, 1, 2, …; windows in order without
  overlap; the four labels; `p` a finite number in `[0, 1]`, `null` if and only if `label` is `no_speech`).
  Numbers are written as Python's shortest representation (`json.dumps`, NaN refused) and read back to the
  same binary64 value. It stays with its parent row; no child table unless windows must be queried
  across analyses.
- **The 30-window cap** follows from `max_duration_s` 60 (`configs/api.yaml:6`): `floor(60 / 2) = 30`. A
  `max_duration_s` above 61 needs a new migration first; until then both start checks refuse it: the config
  loader (`api/config.py`, `D5_WINDOW_SECONDS`, `MAX_STORED_WINDOWS`) and the bundle analyzer against its
  own profile (`api/bundle_analyzer.py`).
- History and stats do not read `windows_json`; the detail (`GET /analyses/{request_id}`) does.


| Table | Columns |
|---|---|
| `analysis_record` | `request_id` (key), `created_at` (UTC), `prediction`, `confidence`, `risk_level`, `model_version`, `profile_version`, `policy_version`, `notice`, `processing_ms`, `is_mock`; schema 0002 (D63, nullable): `spoof_probability`, `threshold`, `half_width`, `target_deferral`, `deferral_on_fit`, `n_spoof_fit`, `n_bonafide_fit`, `bundle_manifest_sha256`, `windows_json`, `windows_schema_version` |
| `analysis_note` | `request_id` (key, refers to `analysis_record`), `text`, `updated_at` (UTC), `updated_by_account_id` (refers to `account`; `null` for notes saved before sign-in existed) |
| `account` | `account_id` (key), `username` (unique, lower case), `password_hash` (argon2id PHC string), `disabled`, `created_at`, `password_changed_at` |
| `session` | `session_hash` (key, SHA-256 hex of the session ID), `account_id` (refers to `account`), `created_at`, `last_seen_at`, `expires_at` (UTC) |
| `sign_in_failure` | `username_hmac` (key, HMAC-SHA-256 hex of the lower-case username, key `VSD_SIGNIN_HMAC_KEY`), `failures`, `last_failure_at`, `locked_until` (UTC) |
| `live_session` (schema 0003, L1) | `session_id` (key, `live_` + 32 hex), `account_id` (refers to `account`), `started_at`, `ended_at` (UTC), `end_reason` (`stopped`, `disconnected`, `idle_timeout`, `too_long`, `overloaded`, `unavailable`, `timeout`, `session_expired`, `error`), `sample_rate`, `windows_total`, `windows_kept`, `prediction`, `spoof_probability`, `confidence`, `risk_level` (all four null below 3 kept windows), `model_version`, `profile_version`, `policy_version`, `bundle_manifest_sha256`, `latency_p50_ms`, `latency_p95_ms`, `latency_max_ms`, `is_mock` |

- `processing_ms`: from upload received to result ready.
- `is_mock`: true for MockAnalyzer results, so they can be told apart from real ones.
- **Never stored:** audio, the original file name, the client IP address, passwords in clear,
  session IDs in clear, the typed username of a failed sign-in. The file name is not logged either.
- Storage only, not part of the contract: `analysis_record` also has an internal `seq` (store order,
  the tie-break of records stored in the same second; never returned), and `schema_migration` records
  the applied schema files. The SQLite store used before PostgreSQL is imported once with
  `python -m api.migrate_sqlite` (counts and hashes checked; `docs/setup.md`); it predates D63, so it
  reads the eleven schema-1 columns only and imported rows have every D63 value `null`
  (`LEGACY_COLUMNS`, `api/repository.py`).
- **`422 no_speech`** stores nothing and writes one INFO line on the `api` logger,
  `analysis rejected: request_id=req_… error=no_speech`: no audio, request body, file name or client
  address (section 4.3). The existing FR-20 service-log rules otherwise remain unchanged.
- `live_session` (schema 0003, built in L1) holds one metadata record per live session that reached
  `ready` (FR-25, section 4.9), written once at its end on every end path, `disconnected` and server
  shutdown included (the lifespan waits for pending writes up to `database_timeout_s`). CHECKs pin the ID
  format, the nine end reasons, `0 ≤ windows_kept ≤ windows_total`, the result all or none and set exactly
  when 3 or more windows were kept, the FR-07 risk mapping, no result from mock values, and the latencies
  all or none and ordered. No audio, no window values (UC-12), no client address. No read endpoint this
  semester. Forward-only; `docs/setup.md` "Rolling back schema 0003".

## 8. Analyzer seam

One interface is the only place the API calls model code:

```text
analyze(path) -> AnalysisOutcome   # prediction, confidence, risk_level,
                                   # model_version, profile_version, policy_version,
                                   # D63: spoof_probability, threshold, half_width, target_deferral,
                                   # deferral_on_fit, n_spoof_fit, n_bonafide_fit,
                                   # bundle_manifest_sha256, windows (all None for the mock)
                                   # or raises NoSpeech (no kept window: 422 no_speech)
window_p(pcm, sample_rate) -> float | None
                                   # L1: one live window (pcm_s16le, exactly one window of
                                   # samples): its calibrated p, or None if D17 drops it
info() -> AnalyzerInfo             # ready, versions, deferral_on_fit,
                                   # bundle_manifest_sha256, mock; L1: threshold, half_width,
                                   # target_deferral, n_spoof_fit, n_bonafide_fit (None for the mock)
```

- **`analyzer: mock`** (default; dev and CI): `MockAnalyzer`, with `model_version: "mock"` and `mock: true`. It returns fixed,
  plausible outcomes that follow `risk-v1` behaviour (as the prototype's mock data does) and reads
  its `deferral_on_fit` from config, labelled mock.
- **`analyzer: bundle`**: a frozen ModelBundle, `api/bundle_analyzer.py`: F4 (`cnn`, D60) or F5 (`crnn`,
  D66); the pinned manifest SHA-256 decides which. The configs pin F5 at `/app/bundle/bundle-v2`; production
  mounts the `vsd-bundle` volume read-only there (`docs/setup.md`). Each worker verifies
  the whole bundle with `src/bundle/`, refuses any manifest SHA-256 but the pinned one, uses one torch
  thread (D53 (1)) and runs a warm-up; a failure refuses the start. It also refuses to start when
  `max_duration_s` (passed from the config by `api/main.py`) allows more than 30 windows of its profile's
  duration (D63, section 7). Scoring is per 2 s window (D63, section 4.3): each window is preprocessed once,
  each kept window scored as the research path does at batch 1 (`src.tuning.risk_run.score_clips` for `cnn`,
  `src.tuning.v2_risk_run.score_clips` for `crnn`) and calibrated once with the
  bundled policy's calibration, then `src/risk/aggregate.py` labels the windows and takes the file decision
  with `three_way_decisions` on the unrounded mean; `RiskPolicy.decide()` is not called on calibrated `p`.
  The policy also supplies `deferral_on_fit`. Architectures `cnn` and `crnn` are served (same profile and
  log-Mel input, one scoring path); `cnn-aug` and `aasist` are refused at start.
- The API adds `request_id` and `notice` to the outcome and returns it as `AnalysisDetail` (section 5).
- The analyzer runs in a pool of K worker processes (`api/pool.py`, D53 (2)), started with the spawn
  method when the API starts. Each worker builds its analyzer once, at start, and reuses it for every
  job; workers never touch the database (the API stores the record). If any worker cannot build its
  analyzer, the API does not start. A worker that times out or dies is replaced; if a replacement
  cannot build its analyzer, the pool stops taking work (`503`, `GET /status` analysis unavailable)
  until the API is restarted. A full pool is not "unavailable" in `GET /status`. Risk: the pool needs a
  selector event loop (Linux or macOS), so on Windows the API refuses to start; run it in Docker or WSL2.
- Analyzer not ready → `503 analysis_unavailable`; `NoSpeech` → `422 no_speech` (the worker stays in the
  pool, no traceback is logged); over `analysis_timeout_s` → `504`; any other exception → `500 internal_error`.
- **Live windows (L1).** A window job travels to a worker in memory, never on disk: `run_window()` in
  `api/pool.py`, with the same timeout, kill and replace path as `run()`. `BundleAnalyzer.window_p()`
  decodes the s16 samples as `soundfile` decodes a PCM_16 file and shares `_kept_logit()` with `analyze()`,
  so a live window and the same window of an upload get the same `p`, bit for bit
  (`tests/api/test_api_bundle_live.py`). `MockAnalyzer.window_p()` raises `AnalyzerUnavailable`. A live
  window may wait for a worker: `slot(wait_s)` waits up to `wait_s` (`analysis_timeout_s`) for a freed one,
  with no reservation; uploads never wait (`slot()`). `info()` carries the deployed policy's values, which a
  live session copies once into its `LivePolicy`.
- **The API process** never imports torch, librosa, numba or safetensors; of `src/` it may import only
  `src.risk` (numpy only: the live aggregation, `label_windows` and `file_decision`, the functions uploads
  use). `tests/api/test_api_bundle_analyzer.py` checks the exact module list.

## 9. Configuration

All values come from config (`configs/api.yaml`, written in Stage 17), never from code.

| Key | Meaning | Value now | Status |
|---|---|---|---|
| `formats` | Accepted extensions | `wav`, `flac`, `mp3` | Mock; **open decision 2** |
| `max_size_bytes` | Upload size cap | 20,971,520 (20 MB) | Mock; **open decision 2** |
| `max_duration_s` | Recording duration cap | 60 | Mock; **open decision 2**. Above 61 the API refuses to start (D63: at most 30 stored windows, section 7) |
| `max_decoded_samples` | Decoded-size cap (channels × frames) | 10,485,760 | = `max_size_bytes` / 2 at 20 MB; set by the Q1 decision (P4); D71 (8), proposed |
| `audio_deletion` | Deletion statement shown on S2 | "Deleted when processing finishes" | Depends on **open decision 4** |
| `analysis_timeout_s` | How long the API waits for the analyzer | 30 | Proposal |
| `analysis_workers` | K: analysis worker processes per API process | 2 | Mock, not measured; replaced by the P4 load-test decision on the production host, before production acceptance (D70), with the real bundle (D53 (3)) |
| `analysis_retry_after_s` | `Retry-After` on a full pool; at most `analysis_timeout_s` | 30 | Mock, not measured; replaced by the P4 load-test decision on the production host, before production acceptance (D70), with the real bundle (D53 (3)) |
| `analysis_worker_start_timeout_s` | How long one worker may take to build its analyzer | 20 | Measured in P1 (see the P1 log entry) |
| `live_sessions_max` | L: concurrent live sessions (section 4.9, D53 (2)) | 1 | Mock, not measured; P4 part 2 decision (D53 (3), NFR-15) |
| `live_max_message_bytes` | Largest binary audio message on `/live` (D53 (6)) | 65,536 | Proposed; P4 decision (D53 (3), NFR-15) |
| `live_window_backlog` | Complete windows a live session may have waiting for a worker | 2 | Proposed until the P4 decision (D53 (3), NFR-15) |
| `live_idle_timeout_s` | Time without audio before a live session ends | 30 | Proposed until the P4 decision (D53 (3), NFR-15) |
| `live_max_session_s` | Longest live session, in stream time | 600 (the longest DEEP-VOICE file) | Proposed until the P4 decision (D53 (3), NFR-15) |
| `live_sample_rate_min` / `live_sample_rate_max` | Accepted `sample_rate` range in the `start` message | 8,000 / 192,000 | Proposed until the P4 decision (D53 (3), NFR-15) |
| `page_size_max` | Largest `page_size` | 50 | Proposal |
| `note_max_chars` | Longest note | 2,000 | Proposal |
| `stats_time_zone` | Time zone for counting days | `UTC` | **Open decision 6** |
| `notice_text` | The §11 `notice` text | prototype wording | Proposal |
| `analyzer` | `mock` or `bundle` (section 8); any other value is refused | `mock`; `bundle` in `configs/api.bundle.yaml`, the only difference | Deployment setting |
| `bundle_dir` | Absolute folder of the ModelBundle in the container, mounted read-only | `/app/bundle/bundle-v2` | Deployment setting |
| `bundle_manifest_sha256` | The only manifest SHA-256 a worker accepts | `64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484` | F5 (D66); rollback: F4 (D60) `edf4a205e12fc948a68575ebaa929145481aaa535d34e3353ef9535f92840efc` at `/app/bundle/bundle-v1`; changes only with a new bundle decision |
| `mock_deferral_on_fit` | Monitoring marker for the MockAnalyzer only | 0.0993 | Mock; replaced by the bundle's value |
| `temp_dir` | Folder for temp uploads | — | Deployment setting |
| `database_host`, `database_port`, `database_name`, `database_user` | The PostgreSQL database and role holding the section 7 tables; the password is never in the file (`VSD_DB_APP_PASSWORD`) | `db`, 5432, `vsd`, `vsd_app` | Deployment setting |
| `database_pool_max`, `database_timeout_s` | Connections per API process; wait for one | 4, 5 s | Deployment setting |
| `session_idle_minutes` | Idle limit of a session | 30 | **Proposed, team to confirm in review** |
| `session_absolute_hours` | Absolute limit, from sign-in | 12 | **Proposed, team to confirm in review** |
| `lockout_threshold` | Consecutive failed sign-ins before a lock | 5 | **Proposed, team to confirm in review** |
| `lockout_minutes` | Lock length, and how long a failure counts | 15 | **Proposed, team to confirm in review** |
| `password_min_chars` | Shortest password | 15 | **Proposed, team to confirm in review** |
| `password_max_chars` | Longest password | 128 | **Proposed, team to confirm in review** |
| `allowed_origins` | Origins accepted on requests that change data and on the `/live` handshake (§4.9) | — | Deployment setting |
| `signin_rate_per_minute` / `signin_burst` | nginx `limit_req` on `POST /api/session`, per client IP, `nodelay` (nginx config, not `api.yaml`) | 10 / 5 | **Proposed, team to confirm in review** |
| session ID length | Random bytes per session ID (fixed in code, not a config key) | 32 | **Proposed, team to confirm in review** |

`analysis_timeout_s` is not a latency target: **open decision 5** (latency target) stays open.

- `session_idle_minutes`: a shorter limit closes an unattended console sooner. But an analyst away on a call
  for longer than the limit loses the session before saving a note, and must sign in again before the
  save works. A longer limit avoids that and leaves an unattended signed-in console open longer.
- `password_min_chars`: 15 follows NIST SP 800-63B-4 §3.1.1.2 (Password Verifiers): "Verifiers and
  CSPs SHALL require passwords that are used as a single-factor authentication mechanism to be a
  minimum of 15 characters in length". Here the password is the only factor. The same section asks for a
  maximum of at least 64 (128 meets it) and no composition rules (none here). It also requires a
  check against a blocklist of common or compromised passwords. That check is not in this contract;
  it is an open item for the team.
- `VSD_SIGNIN_HMAC_KEY` is a secret, not a config value: environment only (section 4.8).

## 10. Open decisions and questions

From HANDOFF §11, as they touch the API:

1. Authentication and access control: **decided** (D47,
   [ADR 0011](decisions/0011-analyst-sign-in-sessions.md), 2026-11-01); see section 4.8.
2. Real upload limits (section 9).
3. Recordings longer than 2 s: **decided** (D63, [ADR 0016](decisions/0016-calibrated-spoof-probability.md)):
   every complete 2 s window, D17 filter, mean of the kept windows; see section 4.3.
4. Fallback if temp-file deletion fails.
5. Latency target.
6. Time zone for statistics.
7. Definition of "Degraded" (section 4.1).
9. Cancel analysis: no API change. Cancel stops the browser waiting; a request already accepted
   may still finish and be stored, and then shows in History.

For the reviewers of this note:

- **`invalid_request` (400)** is added beyond the agreed error list, for bad queries and bodies.
- **Decision record:** once approved, does this contract need a D-ID in `docs/decisions/README.md`
  (HANDOFF §11 item 10)? This note does not add one.
- **A. Busy pool during a live session.** This contract lets a window wait for a worker up to
  `analysis_timeout_s`, then ends the session. The alternative is to refuse the session at `start`
  when no worker is free. P4 part 2 then sets L so that L sessions and the upload load fit K.
- **B. Stop with one or two kept windows.** D52 (5) says the result at Stop equals D34's for the
  whole recording, and D34 gives a result for one or two kept windows (uploads do, D63); D52 (6)
  says no verdict before 3 kept windows. This contract applies D52 (6): `final.running_result` is
  `null` below 3 kept windows. Khalil's D52 warm-up analysis is the evidence for either reading.
- **C. Trend before 5 kept windows.** D52 (7) defines the trend as the mean of the last 5 kept windows;
  this contract sends `null` until 5 windows are kept, rather than a mean of fewer.
