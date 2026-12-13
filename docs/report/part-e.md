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
| E.3 | Usability test | Donia | D55 (4), D72 |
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

*To be written by Khalil.*

### E.2.4 History

*To be written by Khalil.*

### E.2.5 Flagged reviews

*To be written by Malak.*

### E.2.6 Live check (L2)

*To be written by Khalil.*

### E.2.7 Administration

*To be written by Iheb* (System tab; Members note, D69 (2)).

### E.2.8 Sign-in

*Writer to confirm* (D47 username sign-in in the Enterprise shell; D68 designed, not shipped).

---

## E.3 Usability test

*To be written by Donia* (D55 (4) as amended by D72: no live task; participants, task success, SUS; the
tested stack, image tag or commit and bundle hash).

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

*To be written by Iheb.*
