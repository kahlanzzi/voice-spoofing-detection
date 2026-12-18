# Part E — Product: API, dashboard and production (Stages 17–18)

**Author:** Iheb Zemzemi (Part E owner, D26), who assembles the file · **Section writers:** each
screen's builder writes its own subsection (owners from `docs/design/HANDOFF-v3.md` §1); E.0, E.1,
E.2.1, E.2.7, E.4 and E.5 written by Donia Mabrouk from the repository, by agreement with Iheb on
18 Dec 2026, with Iheb as their reviewer · **Reviewers:** Donia Mabrouk, Malak Ben Salem, Khalil Dridi
· **Status:** drafted, 18 Dec 2026 · **Sources:** D47, D51–D55, D63, D66–D72 in
`docs/decisions/README.md`; ADRs 0014–0020; `docs/api_design.md`; `docs/design/HANDOFF-v3.md`;
`docs/threat_model.md`; the production runbook (shared document, Parts A–E); the project log (entries
cited where used). Stages 17 and 18 have no stage brief: these files are the sources.

The load test and the limits it sets are in their own file, [p4.md](p4.md) (P4 owner: Donia). This part
cites it and does not repeat it.

| § | Content | Writer | Source |
|---|---|---|---|
| E.0 | Introduction: what Part E delivers and the rules fixed first | Donia, for Iheb | D26, D51–D55, D69, D70 |
| E.1 | Stage 17 — API | Donia, for Iheb | `docs/api_design.md` |
| E.2 | Stage 18 — Dashboard | screen owners | D55, D67; `docs/design/HANDOFF-v3.md` |
| E.3 | Usability test | Malak | D55 (4), D72 |
| E.4 | Production | Donia, for Iheb | D70, D71, ADR 0020; the production runbook |
| E.5 | Security and data handling | Donia, for Iheb | `docs/threat_model.md`; D47, D68, D69 (2) |
| E.6 | Limitations | Iheb | the sections above |

> Writing rules: [README.md](README.md) "Writing rules" (every number has a source; every choice has its
> reason and decision number; past tense; terms defined at first use). Each writer replaces the
> *To be written* line of their subsection, by PR.

---

## E.0 Introduction

Part E delivered the product side of the project: an API that served the frozen model bundle (Stage 17),
a web dashboard for analysts (Stage 18), live analysis from the browser's microphone, and a production
deployment on which the load test (P4), the usability test (E.3) and production acceptance ran. The
API only loaded a bundle that the research side had frozen and verified (F4, then F5); it never trained
or chose a model, and v2 replaced v1 whatever its test results (D48 (5)).

The rules were fixed before the build. D47 set username sign-in with server-side sessions. D51 set
the live scope: a microphone mode and a `/api/live` endpoint were Must; a Chrome extension was Should
and was not built (D69 (1)). D52 fixed the live decision rule, D53 the inference infrastructure (CPU,
a bounded process pool, limits set by a load test), D55 the interface and its usability evidence, and
D63 the calibrated probability and windows that every result returns. D69 fixed the delivery scope:
no extension, analyst roles (D68) designed but not shipped, and a feature freeze on Fri 18 Dec 2026.
D70 kept two environments (dev and production) and a data rule for production; D71 chose the host.

E.0, E.1, E.2.1, E.2.7, E.4 and E.5 were written by Donia from the repository, by agreement with Iheb
on 18 Dec 2026, and reviewed by Iheb for the facts of his work.

---

## E.1 Stage 17 — API

### E.1.1 Contract and upload intake

The API was specified before it was built, in [`docs/api_design.md`](../api_design.md). Its principles
were that the API was the only source of verdicts, limits and statistics (the web app computed none);
that every result carried a decision-support notice; that errors never carried a verdict; and that no
audio, original file name or IP address was stored (§1).

An upload was one `multipart/form-data` part to `POST /api/analyses`; the server read only the file
extension and discarded the name (§4.3). The `Origin` and session checks ran first. The upload then
received its request ID and took one of the K analysis workers before its body was read; if all K
were busy the answer was `503 analysis_unavailable` with `Retry-After`, and there was no queue. The
checks then ran in a fixed order: extension (`415`), size streamed to a temporary file (`413`), empty
file (`422`), decoding with `soundfile` (`422 corrupt_audio`), duration (`422 recording_too_long`),
decoded size of channels × frames against `max_decoded_samples` (`422 recording_too_large`), and finite
samples (`422 corrupt_audio`). The last two checks came from D71 (8) and the fix PR (Entry 320): they
stopped a compressed file that decoded to an oversized array, or one that carried NaN or infinite
values, before any inference. Production ran with WAV, FLAC and MP3, at most 20 MB and 60 s, and a
bound of 10,485,760 decoded samples (Entry 342; `configs/api.bundle.yaml`). Size protection had two
lines: nginx's body limit with a `Content-Length` check, then the streamed check in the handler,
because the web framework read the whole body before the handler ran (§4.3). Every error used one shape,
`{error: {code, message, request_id}}`, with a closed list of codes (§6).

### E.1.2 PostgreSQL and the analysis process pool

PostgreSQL replaced SQLite for analyses, notes and sessions behind the same repository interface
(D53 (4); Entry 207, PR #155). The database image was pinned by digest, the API connected as the
non-superuser `vsd_app`, and the API tests ran against PostgreSQL locally and in CI. Six tables held
the records, among them `analysis_record`, `analysis_note`, `account` and, with L1, `live_session`
(§7). Schema files were forward-only and applied at API start under an advisory lock; an API that did
not know a schema version refused to start (§7).

Analyses ran in a bounded pool of K spawned worker processes (D53 (2); Entry 214, PR #162). A process
pool, unlike the earlier worker thread, let a timed-out analysis be terminated and its worker replaced
(Entry 116). The API's temporary storage was sized from K. No message broker was added while one API
host served the load (D53 (5)). K, the live-session limit L and the timeouts were set by the load test
and decision D75: K = 2, L = 3, timeouts of 10, 5 and 40 s ([p4.md](p4.md), P4.9).

### E.1.3 Windowed results (D63)

Every upload was cut into non-overlapping 2 s windows. Windows that the frozen speech filter dropped
(D17) kept `p: null` and the label `no_speech` and did not count. The verdict was the frozen threshold
and uncertain band applied to the unrounded mean of the calibrated probability `p` over the kept
windows (D34), and the response returned that mean as `spoof_probability`, the threshold, the band,
the policy provenance and the ordered windows (D63, [ADR 0016](../decisions/0016-calibrated-spoof-probability.md)).
The rounded `confidence` stayed a separate field. A recording with no kept window returned
`422 no_speech` and stored nothing. Up to 30 windows were stored per record as JSON (schema 0002), a
limit that followed from the 60 s maximum (§7). The mock analyzer returned the same keys with these
values set to `null` (§4.3). D63 reached the API in PR #202 (Entry 256).

### E.1.4 The deployed model: F5 swap

Under D48 (5), the v2 bundle replaced v1 once F5 was frozen and verified. F5 (`bundle-v2`, a `crnn`
model, manifest SHA-256 `64d7464e…ba484`) was frozen under D66 on 1 Dec 2026. The swap (Entry 261, PR
#207) let the API serve both `cnn` and `crnn` bundles behind the same analyzer interface, checked that
the API's `crnn` scores equalled the research scoring function, ran the D63 window tests on both
architectures, and pinned F5 in the configuration. No endpoint changed. D69 (6) placed the swap before
live analysis. `v0.2.0` (merge of #207) carried F5 to production on Sat 12 Dec [stated]
([releases](../releases.md)), and `/api/status` on `v0.3.1` reported `model-v2`, `risk-v2` and the F5
manifest (Entry 342).

### E.1.5 Live analysis backend (`/api/live`, L1)

Live analysis used a WebSocket, `GET /api/live`, through nginx (D51 (b), [ADR 0014](../decisions/0014-live-analysis.md);
§4.9; Entry 296, PR #236). The `Origin` and session checks ran on the handshake, before the connection
was accepted. The browser sent mono 16-bit PCM at its native sample rate; the server applied the frozen
preprocessing profile, including its resampling, so live audio was prepared as in training (D52 (1)).
Windows of 2 s were scored in the same worker pool as uploads. The running verdict applied the frozen
threshold and band to the mean `p` of all kept windows since Start, with no verdict before three kept
windows (D52 (5), (6)). Audio was processed in memory and never stored or logged; each session left one
`live_session` record (schema 0003). At most L sessions ran at once, and each message had a size limit
(D53 (2), (6)). `v0.3.0` carried L1 to production on Sun 13 Dec ([releases](../releases.md)). The
proposal that a mock analyzer be refused at session start (L1-R2) was not confirmed by Khalil, so it is
not claimed here (Entry 296 gate; `docs/live_contract_review.md`).

### E.1.6 Limitations

- **One host, one API process.** L was counted per process and the stack ran one uvicorn process; more
  processes would each admit L sessions (open item, Entry 296).
- **The full pool was not observed in production.** The load test did not show both workers busy at
  once, so the `503` path rested on the automated tests ([p4.md](p4.md), P4.11).
- **Slow clients.** On a slow link, an upload could hold one of nginx's four slots until the body
  timeout (F11b (3), Entry 342); a live client sending a few bytes just inside the idle timeout could
  hold a session slot (open item, Entry 296).
- **The analyzer reported what it saw.** The API returned the bundle's verdict for any decodable speech;
  it had no check for inputs far from the training data (E.6).

---

## E.2 Stage 18 — Dashboard

### E.2.1 Design direction and shared rules

D55 required three design directions, a choice in one meeting, a decision board (the calibrated `p`
on a 0–1 scale with the frozen threshold and band), a per-window timeline, the live screen, and kept
the accessibility scans (axe, WCAG 2.0–2.2 A and AA, light and dark) and the 390 px layout checks. The
team first chose Direction D, a mix of two mockups (D65, [ADR 0017](../decisions/0017-ui-direction-d.md)),
which set the rule that a verdict colour is never the only signal. On 25 Nov D67 replaced it with Malak's
VoiceCheck Enterprise prototype, with seven corrections before the build ([ADR 0018](../decisions/0018-ui-direction-enterprise.md)).
HANDOFF-v3 (#182) assigned each screen to a builder. The shell (#190) provided the design tokens,
self-hosted fonts, the navigation rail, the breadcrumb and the mobile drawer; at 1440, 1024 and 390 px
it showed no horizontal scroll, and axe found zero WCAG 2.0/2.1 A/AA and 2.2 AA violations in light and dark (Entry 246). On production, the acceptance checklist recorded the navigation,
theme, 390 px, zoom, keyboard and screen-reader rows as passed (Entry 359); several were reported by the
tester rather than captured, and the starred rows awaited a second teammate's confirmation.

### E.2.2 Overview

**What it is for.** The Overview is the first screen a supervisor sees (S9, one of the seven screens of the
VoiceCheck Enterprise direction, D67, ADR 0018). For a period, it answers four questions: how many recordings
were analysed, how the verdicts split, which results still need a reviewer's note, and how long an analysis
takes. It says **nothing about model quality**: no accuracy, EER or per-analyst figure and nothing from
DEEP-VOICE (ADR 0008 §8; `docs/api_design.md` §4.7). The service cannot know whether a verdict was right, so
a quality figure computed from production traffic would be invented; model quality is reported from the
evaluation stages.

**What it shows.** Every figure comes from one endpoint, `GET /api/stats` (`docs/api_design.md` §4.7), over a
period of the last 7 days by default, today included: a heading line (today's total, the period's median
processing time, when the figures were generated); verdict cards and their distribution; an activity chart
with one bar per day, zeros for empty days and today marked; a Needs review block (synthetic or uncertain
results without a note, the six newest, and "View all in History" with the same filters); and a rate card
that sets the period's uncertain share beside the previous period's and beside the share the risk policy
deferred on its fit split (`monitoring_marker.deferral_on_fit`, supplied by the analyzer, never a constant
in the code).

**Design decisions** (thirteen, recorded in Entry 287; Donia, 5–6 Dec 2026):
- *The figures cannot contradict each other.* The page asks the API for the default period and the period of
  the same length before it, so the browser never decides what "today" is (decision 1). The response is
  checked strictly: if its parts do not add up (for example, the days do not sum to the total), the block
  shows as unavailable instead of a chart that disagrees with its cards (decision 3). No share is computed in
  the browser (decisions 6, 10), which is why the prototype's rolling line was dropped.
- *The page claims only what it can check.* It loads once per visit and never polls, so it has no "stale data"
  banner: it could never know its data had gone stale (decision 2; a deviation from the HANDOFF-v3 S9 state
  list). The failure message says only "The service did not return the statistics. No results were changed."
  (decision 4). Days are counted in UTC and the page says so, because the time zone that defines a day is still
  open (`docs/api_design.md` open decision 6; decision 12).
- *One vocabulary.* The shipped verdict words and colour tokens (decision 8), History's state styles (decision 5)
  and History's filters for "View all in History" (decision 13).
- *Accessibility.* Today's bar differs by colour **and** by a label (WCAG 1.4.11; decision 9).

Malak, whose prototype D67 adopted, accepted the deviations from the preview and HANDOFF-v3, the dropped stale
banner and the time-zone note on 6 Dec (Entry 292).

**How it was built and checked.** New code under `web/src/overview/` and `web/src/pages/Overview*.tsx`, with
unit tests and a browser test (`web/e2e/overview.spec.ts`); no API, model, data or decision change. Merged in
PR #228 by its reviewer, Malak (Entries 287, 292).
- Unit tests on Donia's Windows PC at `c43519a`: typecheck and lint clean, 55 test files and 1,677 tests passed
  (Entry 287).
- Browser test with an axe scan in Claude's sandbox (not the real stack): 0 violations in light and dark mode;
  the real-stack run is the PR's CI `web` job (Entry 287). The tests found and fixed two defects before merge:
  a link whose accessible name lost a space ("Reviewresult req_…"), and verdict-card headings with too little
  contrast on their tint (axe, serious).
- 390 px review in light and dark mode and keyboard review: no horizontal overflow; Tab reached every control,
  including the chart's 14 individually named days and the Needs review links (Entry 308, local fixtures).
- Spoken screen-reader pass: Malak reported that Narrator "sounded correct" on a 390 px sample-data view
  [stated by Malak] (Entry 312).
- 200% zoom and an isolated running stack (mock analyzer): found nginx returning 404 for the bundled fonts,
  fixed with a `/fonts/` route (Entry 313).

**Limitations.**
- **Acceptance is not complete.** Entries 312 and 313 wait for team review; the spoken pass is Malak's report,
  not a captured transcript, and was run on sample data, not the production stack (Entries 312, 313).
- **Counts, not quality.** A low uncertain share means fewer deferrals, not better detection.
- **Days in UTC.** Until open decision 6 is settled, "today" ends at 01:00 Tunis time, so a result from 00:30
  Tunis counts on the previous day.
- **Snapshot per visit.** The page does not refresh itself; a supervisor reloads to see new results.
- **Mock and real results are counted alike** (`docs/api_design.md` §4.7); a store holds one kind only, so
  the two are never mixed in one store.

### E.2.3 Analyse and Result

The Analyze screen used the authenticated upload path and showed the server's notice. It identified a
recording by request ID and displayed the selected-file state before submission. The interface did not
offer a simulated success path. The Result screen used a shared decision board for authentic, uncertain
and synthetic verdicts. It displayed the server's risk and explanation, recommended actions and
request metadata. Confidence stayed in Technical details. The score board used the returned
`spoof_probability`, threshold, uncertain band and policy provenance; it did not infer probability
from confidence. The nonlinear scale was labelled and had a text equivalent. Ordered windows came
from the detail response. No-speech windows contributed no score, and unavailable legacy fields were
shown as unavailable. These choices followed D63 and D67 and kept the result a decision aid without
asserting identity or fraud. Sources were [HANDOFF-v3 §3](../design/HANDOFF-v3.md),
[API design §5](../api_design.md) and project log Entry 280. The real-stack browser run used a mock
analyzer for interface fixtures and passed 80 checks (Entry 282); those checks did not measure accuracy.

### E.2.4 History

History used the paged `GET /api/analyses` response for rows, counts and totals. It supported
request-ID search, verdict and date filters, and note presence. The URL retained the filters and page;
Back restored the scroll position. Rows showed the request ID, timestamp with its timezone, verdict,
risk and note presence. Narrow layouts retained the fields in labelled rows. A result link loaded
the detail view for windows and note controls. The existing note endpoint handled changes and
unsaved edits retained a leave warning. D67 and ADR 0018 selected this design; the note-presence
filter was added to support the review workflow. Sources were [HANDOFF-v3 §3.3](../design/HANDOFF-v3.md),
[API design §4.4–4.6](../api_design.md) and project log Entries 280 and 282. The real-stack checks
covered note saving and URL and scroll restoration with fixture results.

### E.2.5 Flagged reviews

Flagged reviews gave the analyst a queue for results labelled synthetic or uncertain. It reused
the paged `GET /api/analyses` contract: Pending requested `note=missing`, and Reviewed requested
`note=present`. The request-ID search, UTC date range, status and page stayed in the URL so a
reload or Back could restore the view. A row opened the existing result detail by request ID and
returned to the same queue. The existing single-note editor saved or removed a review note; it
warned about unsaved edits. This used the D67 review workflow without adding an endpoint, note
history, audio storage or original-filename display. Sources were
[HANDOFF-v3 §4](../design/HANDOFF-v3.md), [API design §4.4–4.6](../api_design.md) and
project log Entry 297.

The local checks covered the narrow layout, keyboard path, spoken Narrator pass and browser zoom;
the spoken pass was reported by Malak, not independently recorded (Entries 308 and 312–313).
An isolated running stack showed the empty queue, request-ID filtering and one generated mock
result moving from Pending to Reviewed after a note was saved (Entry 313). Those checks did not
exercise the production model. Malak's later production checklist found the queue and filters
usable, but only one page of flagged results existed, so page-2 persistence was not tested (F2);
its starred rows still needed teammate confirmation (Entry 359 and
[acceptance evidence](../audit_evidence/v031_acceptance/checklist.md), under review). D55 (4)
had no usable moderated-task results (E.3), so this screen was not claimed as usability-validated.

### E.2.6 Live check (L2)

Live Check required an explicit consent acknowledgement before microphone capture. It streamed
mono PCM to the L1 WebSocket and displayed the server's ordered window updates and final result.
The client read limits from the ready message. Under D52, no-speech windows remained visible and
did not contribute to the running mean; the server withheld a verdict until enough speech windows
had been kept. Stop ended capture and displayed the final server response or an error. The interface
used D67 verdict words and icons and kept scores visible in narrow panels. The notice explained
that the result could not establish identity or prove fraud. Sources were [API design §4.9](../api_design.md),
[HANDOFF-v3 §3.4](../design/HANDOFF-v3.md) and project log Entries 332 and 351.

The isolated local check used the verified F5 bundle with a generated microphone signal (Entry 332).
The later manual record qualified the permission-denial, zoom, keyboard, spoken-result and
unplug/reconnect observations. Exact spoken wording and automatic phase announcements were not
independently captured. [Local acceptance evidence](../audit_evidence/stage18_manual_acceptance/README.md)
records the limits. Production/Funnel verification and team acceptance remained open. The live
screen had no usability evidence under D72 (3); the usability script excluded the live task.

### E.2.7 Administration

The System status page (`/status`) read the shared status store and showed whether the service was
ready for analysis, the state of the analysis and history/statistics checks, and the model, policy and
preprocessing versions with the full bundle manifest; the acceptance checklist recorded it as passed
on `v0.3.1` (Entry 359). The page did not poll in the background, so it showed the status as last
checked. Accounts were created only on the server with `python -m api.admin` (D47). D69 (2) also
required an informational Members tab stating this; it was not built on `v0.3.1` (checklist row Y2,
Entry 359).

### E.2.8 Sign-in

The sign-in screen kept D47's username-and-password `POST /api/session` and session guard while
adopting the D67 Enterprise layout. On a wide screen it paired an introduction with the form;
on a narrow screen it showed a compact brand and form. It offered no demo entry. The guard
returned a signed-in analyst to the checked local destination, including a requested History
page. Missing-field, invalid-credential, expired-session and unavailable-service states retained
their error, retry and focus behavior. Passwords remained in component state for the request and
were cleared after a failed server answer. Email sign-in, client-managed accounts and the D68
roles were designed but not shipped under D69. Sources were
[HANDOFF-v3 §1](../design/HANDOFF-v3.md), [API design §4.8](../api_design.md),
D47/ADR 0011 and project log Entry 328.

Focused local tests covered the layout, keyboard order, errors and safe return path (Entry 328).
Malak's production checklist recorded the sign-in route and states, desktop and narrow layouts,
keyboard path, session handling and sign-out as passes; the manual portions were user-reported
([acceptance evidence](../audit_evidence/v031_acceptance/checklist.md), under review). The
separate F11b sign-in checks found that the per-visitor limit and forged-header protection
passed on production (Entry 342). The moderated usability requirement remained unmet because no
reliable task or SUS record was kept
(E.3); the sign-in screen was not claimed as usability-validated.

---

## E.3 Usability test

### E.3.1 What the test had to show

D55 (4) asked for usability evidence rather than a judgement of taste: the interface was redesigned around
the analyst's decision (D67, ADR 0018), and a moderated test with people outside the team was to measure whether
that decision could be read. D72 removed the live task from the script, because the live screen (L2) could
not be ready on the tested stack in time; the live screen therefore has no usability evidence, and this part
says so (D72 (3)).

### E.3.2 What was prepared

- **Plan:** 3–5 participants outside the team, moderated, about 20 minutes each, on Mon 14 Dec 2026 on the
  production stack (`v0.3.0` = `b1164e3`, F5 bundle `64d7464e…8ba484`); three tasks (D72 (1)): analyse a
  recording, read the verdict, explain an uncertain result; then the standard ten-item System Usability Scale
  (Brooke, 1996), target mean ≥ 68 (D55 (4)). Success rules were fixed before the sessions (kit §4).
- **Demo files:** no demo audio set existed (it was a P3 hand-over item), so two files were made as synthetic
  speech with eSpeak NG 1.51, offline (D70 (4): synthetic audio only; commands recorded). Pre-tested once on
  the production stack on 14 Dec, 11:13–11:16 UTC: file A → "Likely authentic voice" (LOW), file C →
  "Cannot decide" (MEDIUM). No tested file gave "Likely synthetic voice", so task 2 was to use file A's
  result screen. Three more files were tested and not used (one eSpeak clip "Cannot decide"; two tone files
  "Likely authentic voice").
- **Account and materials:** a `usability` test account (password reset on 14 Dec); the moderator pack
  (script, success rules, SUS form, session log).

### E.3.3 Results

Malak, the note-taker, reports that four participants took part on Mon 14 Dec [stated by Malak]. **No session
record was kept** (no task outcomes, hints, times or SUS answers), so **no task results or SUS score are
reported, and the D55 (4) target (mean SUS ≥ 68) is not met.** On 14 Dec the team decided not to repeat the
sessions before the feature freeze (all four: Malak, Donia, Iheb, Khalil; Entry 337).

### E.3.4 Limitations

- **The usability requirement is not met:** D55 (4) (and the usability condition of D67, ADR 0018 §6) has no
  recorded evidence in this project.
- No natural-voice demo audio: the pre-tested files were synthetic speech and tone mixes.
- Pre-test observations, descriptive only: the deployed model labelled synthetic speech "Likely authentic
  voice" once and "Cannot decide" twice, and labelled tone mixes (no voice) "Likely authentic voice"; these
  are five single uploads, not an evaluation.
- No live task (D72 (3)): the live screen has no usability evidence.

---

## E.4 Production

Production ran on one host with one Compose project (D70, D71, [ADR 0020](../decisions/0020-hosting-production-host.md)).
D70 removed staging: two environments remained, dev and production. The host was Khalil's PC (Windows 11
Pro, i5-1235U, 8 GB; WSL2 with 3.8 GiB and no swap) [stated by Khalil, D71 (1)], reached through a
Tailscale Funnel sidecar on one `*.ts.net` hostname, with no inbound port (D71 (3)). CI built the `api`
and `web` images once per `main` commit and pushed them to GHCR; production took only a release tag,
through the GitHub Environment `production` with a required reviewer (D70 (2)). Deploys ran by hand
from the runbook (Khalil on the host, Iheb's steps); the SSH deploy job of D71 (4) was not built.

| Tag | Content | Deployed (Tunis) | Checks |
|---|---|---|---|
| `v0.1.0` | first stack, mock analyzer | not recorded | runbook Parts A–C |
| `v0.2.0` | F5 served (Entry 261) | Sat 12 Dec [stated] | runbook Part D [stated] |
| `v0.3.0` | L1 live analysis; decoded-size bound | Sun 13 Dec | runbook Part E, E1–E12 |
| `v0.3.1` | nginx upload slots and per-visitor sign-in limit; D75 values | Mon 14 Dec | F1–F12; F11b (1)–(2) passed, (3) not |

Source: [releases](../releases.md), which also records the image digests and the rollback rule. The
deploy check compared the running image digests with the release (F8b) and read the D75 values in the
running configuration (F8c) (Entry 342). Backups were encrypted `pg_dump` files stored on the team
Drive, taken around deploys; the one after `v0.3.1` was 19,697 bytes [stated by Khalil, Entry 342].
Iheb ran a restore test on Sat 12 Dec (Entry 334). The containers restarted on their own after a host
restart, but the site stayed down until the host's Windows session started (D71 (5)). The host started
cleanly before both P4 windows, and on 13–14 Dec it was shut down overnight, leaving production
unavailable for about 12 hours; the cause was not established (Entry 359).

---

## E.5 Security and data handling

Sign-in followed D47 ([ADR 0011](../decisions/0011-analyst-sign-in-sessions.md)): usernames and argon2id
password hashes, accounts created only by an administrator, server-side sessions with idle and absolute
limits and hashed session IDs, an `HttpOnly; Secure; SameSite=Strict; Path=/api` cookie, an `Origin`
check on every request that changed data, and a per-username lockout. Unknown usernames and wrong
passwords received the same answer. The accepted risk was that anyone who knew a username could lock that
analyst out for the lockout period (D47).

Behind Funnel every request reached nginx from the sidecar, so a per-IP limit would have been shared by
all visitors. #280 (ADR 0020 points 7 and 12, Entry 331) took the client address from `X-Forwarded-For`
only when it came from the sidecar's fixed address, added a global backstop and limited nginx to four
buffered uploads. On production, the per-visitor limit and a forged header behaved as designed; the
five-parallel-upload check did not pass on a slow link and was recorded as a known limitation (F11b,
Entry 342). nginx added a same-origin Content-Security-Policy, `X-Content-Type-Options: nosniff` and a
referrer policy, and the framework's documentation pages were not reachable (§2).

No audio, file name or IP address was stored, and live audio stayed in memory (§1, D51). The host
kept its secrets (the session key and database passwords) in its own `.env`, none in the repository
(D71 (2)). Until submission, production accepted only synthetic or demo audio and test accounts
(D70 (4)); two uploads of real voices during checks were recorded and decided by the team (Entries
343, 359). Analyst roles and email sign-in (D68, [ADR 0019](../decisions/0019-analyst-identity-and-roles.md))
were designed, not shipped (D69 (2)). The "D68: designed, not shipped" subsection that D69 (2) assigned
to `docs/threat_model.md` was not written by the freeze, and the threat model's §10 table still
described sign-in and upload limits as open; the controls above superseded it. The residual risk of
§10.1 remained: a signed-in user could submit audio repeatedly and read the result, so the detector
could serve as an oracle for tuning a fake; authentication and rate limits reduced, but did not remove,
that risk.

---

## E.6 Limitations

The detector has in-domain FoR test evidence only (Stage 11,
[Part C §C.5](part-c.md#c5-stage-11--the-for-test-run-v1) and [Track V](track-v.md)). There is no
accepted external result: D74 / [ADR 0021](../decisions/0021-stage13-invalid-run-disposition.md)
declared the Stage 13 DEEP-VOICE run invalid, so H2 and H8 are not established. Performance on unseen
speech generators is therefore unknown. Informal observations illustrate this limit without measuring
it: an eSpeak NG synthetic clip received "Likely authentic voice" in the usability pre-test (project
log Entry 337), and Donia reported that her own phone recording and a voice made using Claude both
received "Likely authentic voice" in an informal production check on 15 Dec (project log Entry 350).
These individual observations are not an accuracy evaluation. The personal-voice upload departed
from D70 (4); its record disposition remains a separate team decision. The product must not be
presented as detecting AI-generated voices in general. Evaluation on modern generators and training
data that represents them are future work under a separately approved protocol.

*Iheb to complete the remaining Part E limitations.*
