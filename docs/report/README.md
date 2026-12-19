# Final report — sections (Stage 19)

The final report is assembled from the stage briefs (`docs/stages/README.md`, "Process" step 4;
Execution Plan v3.0 §12, Stage 19: "each owner writes their stages"). Each owner writes the report
text for their stages here, in Markdown, reviewed by PR like any other document. The files are
converted to the final format at Stage 19.

| File | Sections | Owner | Source briefs | Status |
|---|---|---|---|---|
| [stage13.md](stage13.md) | Stage 13 — invalid-run disposition | Khalil | [Stage 13](../stages/stage13-external-run.md) | D74 invalid-run disposition; independent D32 and administrative closeout recorded in #296 |
| [stage16.md](stage16.md) | Stage 16 — FoR subgroup, confidence and deferral errors | Khalil | [stage16-error-analysis.md](../stages/stage16-error-analysis.md) | FoR H5/H7 and descriptive D43 reported; Donia review and D32 recorded in #277 |
| [stage15.md](stage15.md) | Stage 15 — FoR calibration and descriptive deferral | Khalil | [stage15-calibration.md](../stages/stage15-calibration.md) | FoR calibration reviewed and merged in #276; independent D32 recorded; H3 not established (D74) |
| [part-b.md](part-b.md) | Part B — FoR split, F2 manifests, F3 preprocessing (Stages 4–6) | Malak | [stage04](../stages/stage04-split.md) … [stage06](../stages/stage06-preprocessing.md) | B.0–B.4 drafted; review pending |
| [stage14.md](stage14.md) | Stage 14 — FoR robustness (v1 and v2/H9) | Malak | [stage14-v1](../stages/stage14-v1-robustness.md), [stage14-v2](../stages/stage14-v2-robustness.md) | v1 drafted from accepted results; v2 drafted from computed H9 pending review and D32 |
| [part-c.md](part-c.md) | Part C — v1 model pipeline (Stages 7–12, F4) | Donia | [stage07](../stages/stage07-baseline.md) … [stage12](../stages/stage12-bundle-freeze.md) | C.0–C.7 drafted |
| [track-v.md](track-v.md) | Track V — model v2 (V1–V5, F5) | Donia (V1 with Malak) | [trackV-model-v2.md](../stages/trackV-model-v2.md); Stage 11 §9 | V.0–V.6 drafted |
| [p4.md](p4.md) | P4 — load test and limits (D53 (3)) | Donia | Execution Plan v3.0 §12 P4; [`tools/loadtest/README.md`](../../tools/loadtest/README.md) | P4.0–P4.11 drafted: method before the runs, results, D75, production `v0.3.1` and limitations of the results |
| [part-e.md](part-e.md) | Part E — API, dashboard and production (Stages 17–18) | Iheb (assembles); screen owners write their subsections | [`api_design.md`](../api_design.md); [`HANDOFF-v3.md`](../design/HANDOFF-v3.md) | E.2.3–E.2.6 and E.2.8 drafted; other sections and review pending |
| [cpu-pilot.md](cpu-pilot.md) | D76 exploratory CPU pilot addendum | Khalil | [Protocol](../cpu-detector-proposal.md), [preparation evidence](../audit_evidence/cpu_pilot/README.md) | Preparation drafted; no verified eligible data or detection result; review pending |

## Writing rules

1. **Every number has a source.** Cite the evidence file (path under `docs/audit_evidence/` unless
   stated), the results page, or the log entry. No number from memory. A log entry is cited by
   number and title where the number is used twice (Entries 59, 236, 250, 254).
2. **Every choice has its reason and its decision number** (D-number or ADR).
3. **Say what kind of result it is.** Validation, FoR test (in-domain) or external. Hypotheses and
   inferences are labelled as such in the text.
4. **Separation.** No Stage 13 (DEEP-VOICE) or Stage 14 result appears in Part C or Track V: those
   are other owners' stages and the external test is kept apart from model building (Execution Plan
   v3.0 §6, "Separation that protects the result").
5. **Brief → report.** Brief §1–6 become the section text; §7 (professor questions) stays in the
   brief for the defence; §8 (re-run commands) goes to a reproducibility appendix.
6. **Language and style:** English, past tense for what was done, short sentences, the terms used in
   the briefs (val-A, val-B, F4, M, …) defined at first use.
