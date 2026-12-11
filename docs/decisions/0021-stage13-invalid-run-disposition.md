# 0021. Stage 13 invalid-run disposition

- **Status:** Proposed; Donia and Malak approved by review and Khalil explicitly approved by author comment on #259; no direct approval from Iheb is recorded. The original all-four condition remains unresolved; no closure is asserted.
- **Date:** 2026-12-10
- **Register:** D74 (assigned when #259 merged on 2026-12-11; status remains Proposed)
- **Deciders:** Donia Mabrouk, Iheb Zemzemi, Malak Ben Salem, Khalil Dridi

## Context

The 8 December Stage 13 session created claim/run ID
`00e15c3e29cd499fa1bf38371039bb20` and preserved outputs. The saved invocation records
`official_run_approved: false`; the complete code entered after preflight was not preserved.
The exact scoring command and its bootstrap arguments cannot be verified. A succeeded claim
does not establish acceptance of an experiment.

The incident and available artifact identities are recorded in
[the incident record](../audit_evidence/stage13/20261208-run-incident.md).
[The vote record](../audit_evidence/stage13/20261209-incident-vote-status.md) and
[PR #249](https://github.com/kahlanzzi/voice-spoofing-detection/pull/249) contain three direct
written dispositions. Khalil reports the same answers from Iheb face to face; that report
is not Iheb's direct written approval. These facts do not justify reconstructing the command.

## Proposed decision

1. Declare the 8 December run invalid as external evaluation evidence. Stage 13 has no accepted
   external result. H2 and H8 are not established; neither is reported as supported or refuted
   from this run. External RQ2/RQ4 and end-of-call conclusions are unavailable.
2. No rerun, additional DEEP-VOICE audio access, or further analysis of the preserved scores.
   No new run ID, account, runtime or output path makes another run permissible.
3. Preserve the original claim, registry, configuration, invocation, preflight, report and
   outputs unchanged as incident evidence. Do not delete, rewrite or finalize them differently.
   Do not commit score CSVs, audio, model files or secrets.
4. Report the procedural deviation and missing evidence plainly. Do not use saved numerical
   results to establish hypotheses, compare models, tune anything or select this disposition.
   The decision rests on unverifiable procedure, independently of result direction.
5. After all four approve this decision on the PR, add the approval/status commit before a
   reviewer merges. Then complete the Stage 13 disposition brief review and D32 teach-back,
   record their actual evidence, and close the stage administratively with no accepted result.
   Administrative closure never means successful external evaluation.
6. F5 deployment remains governed by D48 (5). Accepted FoR evidence and independent FoR-only
   Stage 15/16 work are unaffected. External analyses remain unavailable.

## Approval record

Approval positions on #259 were submitted on the PR. Any status change after its merge must be
recorded in a follow-up PR. A past session approval or approval of #249 alone does not change
D74's status.

| Decider | Direct approval position on #259 | Link / revision |
|---|---|---|
| Donia Mabrouk | Approved by review | [Review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/259#pullrequestreview-6289556700) (1eea703) |
| Iheb Zemzemi | No direct approval recorded | — |
| Malak Ben Salem | Approved by review | [Review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/259#pullrequestreview-6288296575) (1eea703) |
| Khalil Dridi | Explicit approval comment (PR author) | [Comment](https://github.com/kahlanzzi/voice-spoofing-detection/pull/259#pullrequestreview-6288232209) (1eea703) |

The decision text was unchanged by the conflict-resolution merge. Since the proposal requires
all four and no direct Iheb approval is recorded, D74 remains Proposed; merging #259 alone did
not approve the decision.

## Consequences and closure evidence

- D74/ADR 0021 numbering was assigned when #259 merged; D74 remains Proposed and the required
  approval/status record is still absent.
- Resolve the unsatisfied approval condition through a team-recorded follow-up before changing
  status. Do not infer approval from the merge.
- Once the decision status is validly recorded, cite the follow-up PR, approval commit and
  direct approval links in the brief.
- Record the brief review and actual D32 teach-back (date, participants, corrections and acceptance).
- Update the roadmap, current plan status and report to "closed without accepted external result"
  only after those gates pass. Preserve historical entries and frozen hypothesis wording.
- No new inference, audio access or score analysis is required to complete this disposition.

## Links

- [Stage 13 brief](../stages/stage13-external-run.md)
- [D35 reporting/access](0007-stage13-reporting-and-access.md)
- [D48 joint external run](0012-model-v2-track-and-joint-external-run.md)
