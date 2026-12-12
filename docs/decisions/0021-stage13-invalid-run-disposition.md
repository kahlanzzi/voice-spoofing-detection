# 0021. Stage 13 invalid-run disposition

- **Status:** Proposed; all four direct approval positions are recorded on #259, including Iheb's comment after it merged as a proposal. The approval/status update is pending this follow-up PR; Stage 13 closure is not asserted.
- **Date:** 2026-12-10
- **Register:** D74 (assigned when #259 merged on 2026-12-11; status remains Proposed pending the approval/status follow-up)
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
written incident dispositions. Iheb's direct approval of D74 / ADR 0021 was later posted on
[#259](https://github.com/kahlanzzi/voice-spoofing-detection/pull/259#issuecomment-7652543501),
after that PR merged as a proposal. These facts do not justify reconstructing the command.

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
5. All four direct approval positions are now recorded on #259; Iheb's was posted after it
   merged as a proposal. Record the approval/status update in this follow-up PR and have a
   reviewer merge it. Then complete the Stage 13 disposition brief review and D32 teach-back,
   record their actual evidence, and close the stage administratively with no accepted result.
   Administrative closure never means successful external evaluation.
6. F5 deployment remains governed by D48 (5). Accepted FoR evidence and independent FoR-only
   Stage 15/16 work are unaffected. External analyses remain unavailable.

## Approval record

All four direct approvals are recorded on #259. Iheb's approval was posted after #259 merged;
the decision text was unchanged, and this follow-up PR records the approval/status update. A
past session approval or approval of #249 alone does not change D74's status.

| Decider | Direct approval position on #259 | Link / revision |
|---|---|---|
| Donia Mabrouk | Approved by review | [Review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/259#pullrequestreview-6289556700) (1eea703) |
| Iheb Zemzemi (`kahlanzzi`) | Explicit approval comment (after #259 merged) | [Comment](https://github.com/kahlanzzi/voice-spoofing-detection/pull/259#issuecomment-7652543501) |
| Malak Ben Salem | Approved by review | [Review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/259#pullrequestreview-6288296575) (1eea703) |
| Khalil Dridi | Explicit approval comment (PR author) | [Comment](https://github.com/kahlanzzi/voice-spoofing-detection/pull/259#pullrequestreview-6288232209) (1eea703) |

The decision text was unchanged by the conflict-resolution merge. Donia and Malak approved by
review, Khalil approved in an explicit author comment, and Iheb explicitly approved in a comment
after #259 merged as a proposal. The original pre-merge all-four sequence was therefore not met
on #259; this follow-up records the later approval and the proposed status change. D74 remains
Proposed on `main` until a reviewer merges the approval/status PR.

## Consequences and closure evidence

- D74/ADR 0021 numbering was assigned when #259 merged. All four direct approval positions are
  now recorded on #259; this PR is the required approval/status follow-up before D74 changes from
  Proposed.
- D74 does not close Stage 13. The disposition brief review and D32 teach-back still need actual
  review evidence before administrative closure.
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
