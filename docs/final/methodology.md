# Methodology: how the team planned and delivered

**Snapshot:** 2026-12-18 · **Sources:** [Execution Plan v3.0](../reference/Execution_Plan_v3.0.md) §5–§7,
[CONTRIBUTING.md](../../CONTRIBUTING.md), the [decision register](../decisions/README.md) and the
[project log](../project_log.md).

## Choice: stage-gated delivery with a Kanban flow

The team used an **Agile, Kanban-style flow inside a stage-gated research plan**. Work was split into
stages (0–19) and, after the midterm, into tracks with one owner each: R (model v1 to its freeze),
V (model v2), D (external run and analyses), L (live analysis) and P (platform and production). Each
track pulled small step cards one at a time, each with a status in the plan (planned, in progress, in
review, done), with no fixed sprint length.
A card closed only at its **gate**: merged through a reviewed PR with green CI, review recorded, a log
entry written, and, for a stage, a brief accepted after an independent teach-back (Execution Plan §5.5,
D32).

### Why Kanban and not Scrum

| Factor | Effect on the choice |
|---|---|
| **Team of four, part-time**, alongside other courses | Fixed two-week sprints with planning and retrospective ceremonies would have cost time the team did not have; a weekly 30-minute sync was enough. |
| **One-time research steps** (a single FoR test run per model set, a single external run) | These are gates, not sprint stories: they happen once, after their preconditions, and cannot be split or repeated. A flow with explicit gates fits them better than a time box. |
| **Fixed rule dates** (the 4 Dec model cut-off D48 (4), the 18 Dec freeze D69 (4), the 23 Dec delivery) | Work was planned backwards from these dates; everything else was a target the owner committed to at the Monday sync (Execution Plan §7). |
| **Frequent scope changes after the midterm** (live analysis D51, model v2 D49, a new UI direction D67, staging removed D70) | Kanban absorbs re-prioritisation at any time; each change came in as a decision and new cards. |
| **Parallel tracks with hand-overs** | Each track had one owner and a named reviewer; hand-over tables fixed what passed between people (Execution Plan §6). |

## Rhythm

| When | What |
|---|---|
| Monday | 30-minute sync: last week's gates, this week's cards, blockers, critical path. |
| Every day | Small PRs; reviews within 24 hours; a blocked card is said the same day. |
| Friday | Each owner updates the project log for their track; the plan's status changes by PR when a gate passes. |

## Planning and estimation

- **Step cards** in the Execution Plan: goal, tasks, outputs, gate, dates, decisions that apply.
- **Estimates in working days per owner**, revised when scope changed. Examples: the Enterprise UI build
  was estimated at 16.5–21 working days plus 3 days of corrections (owners, 25 Nov); D68 (email sign-in
  and roles) at 6.5–9.5 working days, which is why it was designed but not shipped (D69 (2)); the plan's
  risk table recorded one owner's load at 20–27 days against 20 available (Execution Plan §13).
- **A pre-agreed cut line**: what to cut first if a week slipped (the Chrome extension, a third model
  candidate, roles and accounts, then the usability scope) and what is never cut (the real model in the
  product, the single-run rules, augmentation). The extension and D68 were cut by D69 using this order.
- **AI in planning**: Claude (chat) drafted plan revisions, step cards and risk tables from the team's
  inputs and checked dates against the decisions; every estimate and date was set or confirmed by its
  owner at the Monday sync. AI never committed a date or an estimate on its own.

## Workflow rules

- `main` protected: pull request, one non-author approval, required checks `checks`, `web`, `e2e`, branch
  up to date (Execution Plan §5.1; CONTRIBUTING.md).
- One unit of work = one branch = one PR; branch names `<type>/stage<N>-<name>` (D23); Conventional
  Commits.
- Decisions by PR: all four approve, recorded in the decision register; architecture-level decisions as
  ADRs.
- Log entries, decision numbers and ADR numbers are taken at merge, in merge order.

## What worked and what did not

- **Worked:** the gates kept every result valid; the cut line made cuts quick; hand-over tables
  prevented integration surprises (the F5 swap changed no endpoint).
- **Did not work as planned:** dates that depended on infrastructure slipped (the `v0.2.0` deploy moved
  from 7 to 12 Dec); the load fell unevenly on one owner; report writing was left too late for part of
  Part E; manual entry numbering created extra PRs (Entry 352).
