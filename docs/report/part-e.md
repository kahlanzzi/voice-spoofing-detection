# Part E — Product: API, dashboard and production (Stages 17–18)

**Author:** Iheb Zemzemi (Part E owner, D26), who assembles the file · **Section writers:** each
screen's builder writes its own subsection (owners from `docs/design/HANDOFF-v3.md` §1) ·
**Reviewers:** Donia Mabrouk, Malak Ben Salem, Khalil Dridi · **Status:** skeleton (headings only),
12 Dec 2026; sections due Thu 17 Dec · **Sources:** D47, D51–D55, D63, D66–D72 in
`docs/decisions/README.md`; ADRs 0014–0020; `docs/api_design.md`; `docs/design/HANDOFF-v3.md`;
`docs/threat_model.md`; the production runbook (shared document, Parts A–E); the project log (entries
cited where used). Stages 17 and 18 have no stage brief: these files are the sources.

The load test and the limits it sets are in their own file, [p4.md](p4.md) (P4 owner: Donia). This part
cites it and does not repeat it.

| § | Content | Writer | Source |
|---|---|---|---|
| E.0 | Introduction: what Part E delivers and the rules fixed first | Iheb | D26, D51–D55, D69, D70 |
| E.1 | Stage 17 — API | Iheb | `docs/api_design.md` |
| E.2 | Stage 18 — Dashboard | screen owners | D55, D67; `docs/design/HANDOFF-v3.md` |
| E.3 | Usability test | Malak | D55 (4), D72 |
| E.4 | Production | Iheb | D70, D71, ADR 0020; the production runbook |
| E.5 | Security and data handling | Iheb | `docs/threat_model.md`; D47, D68, D69 (2) |
| E.6 | Limitations | Iheb | the sections above |

> Writing rules: [README.md](README.md) "Writing rules" (every number has a source; every choice has its
> reason and decision number; past tense; terms defined at first use). Each writer replaces the
> *To be written* line of their subsection, by PR.

---

## E.0 Introduction

*To be written by Iheb.*

---

## E.1 Stage 17 — API

### E.1.1 Contract and upload intake

*To be written by Iheb* (§4.2–4.3, §6; the decoded-size bound and non-finite samples, D71 (8)).

### E.1.2 PostgreSQL and the analysis process pool

*To be written by Iheb* (D53 (2), (4); K and the limits are reported in [p4.md](p4.md)).

### E.1.3 Windowed results (D63)

*To be written by Iheb.*

### E.1.4 The deployed model: F5 swap

*To be written by Iheb* (D66, D69 (6)).

### E.1.5 Live analysis backend (`/api/live`, L1)

*To be written by Iheb* (D51 (b), D52, D53 (2), (6), D63; §4.9; L1-R2 status).

### E.1.6 Limitations

*To be written by Iheb.*

---

## E.2 Stage 18 — Dashboard

### E.2.1 Design direction and shared rules

*To be written by Iheb* (D55, D65, D67; tokens, accessibility scans, 390 px checks).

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

*To be written by Iheb* (System tab; Members note, D69 (2)).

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

*To be written by Iheb* (D70, D71: the host, the releases `v0.1.0`–`v0.3.x`, the runbook, backups and
the restore test, availability; P4 results by reference to [p4.md](p4.md)).

---

## E.5 Security and data handling

*To be written by Iheb* (threat model; sign-in and sessions, D47; "D68: designed, not shipped"; data
rule D70 (4); nginx buffering and the sign-in limit behind Funnel, ADR 0020 points 7 and 12).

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
