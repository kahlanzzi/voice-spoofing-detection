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
| E.3 | Usability test | writer to confirm | D55 (4), D72 |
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

*To be written by Donia.*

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

*Writer to confirm* (D55 (4) as amended by D72: no live task; participants, task success, SUS; the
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
