# Canonical UML package

**Snapshot:** 2026-10-31, prepared from `main` at `023bfa4` (PR #69); the four
post-report alignment updates below follow D48, D69, D70, D71 and built L1.

This folder is the single editable UML package for the midterm submission. It reconstructs the
approved figures already published in the SRS and SDD; it does not define a second model and does
not add requirements.

## Canonical source figures

| Repository diagram | Canonical report figure | Editable source | SVG export |
|---|---|---|---|
| Merged use-case model | SRS v3.0, Figure 1 | [`use-case.drawio`](use-case.drawio) | [`use-case.svg`](use-case.svg) |
| SRS v4 use-case model | SRS v4.0, Figure 1 | [`use-case-v4.drawio`](use-case-v4.drawio) | [`use-case-v4.svg`](use-case-v4.svg) |
| Online component view | SDD v1.0, Figure 1 | [`component-online.puml`](component-online.puml) | [`component-online.svg`](component-online.svg) |
| Research component view | SDD v1.0, Figure 2 | [`component-research.puml`](component-research.puml) | [`component-research.svg`](component-research.svg) |
| Analysis-domain classes | SDD v1.0, Figure 3 | [`class-analysis.puml`](class-analysis.puml) | [`class-analysis.svg`](class-analysis.svg) |
| Evaluation/governance classes | SDD v1.0, Figure 4 | [`class-evaluation.puml`](class-evaluation.puml) | [`class-evaluation.svg`](class-evaluation.svg) |
| UC-01 Analyze Audio | SDD v1.0, Figure 5 | [`sequence-uc01-analysis.puml`](sequence-uc01-analysis.puml) | [`sequence-uc01-analysis.svg`](sequence-uc01-analysis.svg) |
| UC-08 External Generalization Test | SDD v1.0, Figure 6 | [`sequence-uc08-external-test.puml`](sequence-uc08-external-test.puml) | [`sequence-uc08-external-test.svg`](sequence-uc08-external-test.svg) |

The detailed use-case descriptions, responsibility tables, class-design table, interface contracts,
logical data model and sequence-message lists remain in the source reports under `docs/reference/`.

## SDD v2 additions

SDD v2.0 reuses all six canonical SDD figures above. Three added views document the approved or
proposed v2 scope that did not exist in SDD v1.0; they do not replace or redefine the original
component, class or sequence models.

| Repository diagram | SDD v2 purpose | Editable source | SVG export |
|---|---|---|---|
| Live-analysis sequence | built L1 `/api/live` admission, two-second windows and D52 aggregation | [`sequence-live-analysis.puml`](sequence-live-analysis.puml) | [`sequence-live-analysis.svg`](sequence-live-analysis.svg) |
| Operational data classes | account/session, immutable analysis, note and metadata-only live records | [`class-operational-data.puml`](class-operational-data.puml) | [`class-operational-data.svg`](class-operational-data.svg) |
| Runtime deployment | dev and production (no staging, D70), exact-SHA release; the D71 host (approved 8 Dec; the figure still labels it proposed) | [`deployment-runtime.puml`](deployment-runtime.puml) | [`deployment-runtime.svg`](deployment-runtime.svg) |

The Chrome extension was cut from delivery by D69 (1). Its earlier proposed relay remains in the
package **only as future work**, outside the delivered figure set:
[`sequence-extension-relay.puml`](sequence-extension-relay.puml) and
[`sequence-extension-relay.svg`](sequence-extension-relay.svg). It describes no built feature.

These additions use the same white background, blue grouping, pale-blue UML elements, explicit
multiplicities, labelled messages and legend conventions as the canonical package.

## Controlled post-report updates

The diagrams preserve the report's actors, use-case IDs, components, classes, relationships,
participants and message order. Only these approved later decisions are reflected:

1. **D38 / ADR 0008:** the generic Analyst Dashboard is labelled as the React analyst web app.
   Its responsibility and dependency direction do not change.
2. **Approved API contract (PR #65):** UC-01 submits to `POST /api/analyses` and receives `201` with
   the frozen eight-field response, replacing the older `/analyze-audio` label. This is a contract
   rename, not a new use case.
3. **D41 / ADR 0010:** the evaluation class diagram keeps the SDD's specification-level
   `RunRegistry` relationship and records the later purpose-key refinement in a note. It does not
   create a second registry class.
4. **D48 / D49 / D60 / D66 (PC-08):** `class-analysis` adds `CrnnDetector` realizing `Detector`.
   `MfccBaselineDetector` remains evaluation-only; exactly one detector is deployed at a time, in
   the frozen bundle: F4 `CnnDetector`, then F5 `CrnnDetector` by the D48 rule.
5. **D69 (1):** the extension relay is explicitly marked *not built / future work* and moved out of
   the delivered figure list.
6. **D70 / D71:** `deployment-runtime` removes staging. It shows the reviewed release gate and one
   production Compose project; Khalil's PC is labelled as the proposed D71 host. D71 was approved on
   8 Dec 2026 (Entry 309); the figure's label predates that approval. The dev `vsd-real` stack checks the real model before the release tag.
7. **D51 / D52 / D63 and built L1 (#227):** `sequence-live-analysis` follows
   `docs/api_design.md` §4.9: Origin and session checks before upgrade; `start` and `ready`;
   ordered `window_update` and `trend`; `final` after Stop; one metadata record after `ready`.
   The figure also shows a mock analyzer refused at start (L1-R2); that was a proposal, never
   confirmed (Entry 296), so the built endpoint is described by `docs/api_design.md` §4.9, not by that
   branch of the figure.

The original SDD v1 figures remain specification-level. These controlled updates identify only the
delivery boundary needed to keep readers from treating the cut extension, removed staging or old
live protocol as built. Detailed implementation status remains in `docs/project_log.md`.

## Consistency rules

- UML names match the SRS/SDD names unless a controlled update is listed above.
- Both submission channels include the same `Validate & Analyze Audio` use case.
- `Annotate Result` extends `Review Analysis History`; annotation never changes the analysis result.
- The dashboard/web app and API client reach detector logic only through the API Gateway.
- The online and research tiers reuse the same preprocessing, detector, risk and model-registry
  boundaries.
- The baseline detector is evaluation-only; one detector is deployed at a time in the frozen
  ModelBundle: F4 CNN, then F5 CRNN by D48 (PC-08 as amended by D48).
- No online component reads DEEP-VOICE. UC-08 is controlled by the External Test Guard and
  RunRegistry/Experiment Tracker.
- Audio is temporary; `AnalysisRecord` stores result metadata and annotations, never raw audio.

## Render and validate

The use-case model uses draw.io XML so its actor and use-case positions remain faithful to the
approved SRS figure. The v4 source extends that same fixed layout with the six approved v4 use cases;
the v3 source/export remain unchanged history. The PlantUML diagrams retain the SDD's figure-level
grouping: online versus research components, analysis versus evaluation classes, and one sequence
per named flow. Every diagram has editable source and a matching SVG committed beside it.

```powershell
java -Djava.awt.headless=true -jar plantuml.jar -checkonly docs/uml/*.puml
java -Djava.awt.headless=true -jar plantuml.jar -tsvg docs/uml/*.puml
```

Open `use-case.drawio` in diagrams.net to edit or re-export the use-case SVG. Any source change must
regenerate and review the matching `.svg`. A semantic change to a canonical figure requires an
approved requirement or decision; layout-only corrections do not.

## Review ownership

- Iheb validates the React/API/online-component and UC-01 flow against Part E.
- Donia validates the preprocessing, detector, risk, bundle and evaluation boundaries.
- Khalil validates the External Test Guard, UC-08 and reporting/governance view.
- Malak owns the editable UML package and verifies that it remains aligned with the reports.

## Merged use-case model

![Merged use-case model](use-case.svg)

## SRS v4 use-case model

![SRS v4 use-case model](use-case-v4.svg)

## Online component view

![Online component view](component-online.svg)

## Research component view

![Research component view](component-research.svg)

## Analysis-domain class diagram

![Analysis-domain class diagram](class-analysis.svg)

## Evaluation and research-governance class diagram

![Evaluation and research-governance class diagram](class-evaluation.svg)

## UC-01 sequence

![UC-01 Analyze Audio sequence](sequence-uc01-analysis.svg)

## UC-08 sequence

![UC-08 External Generalization Test sequence](sequence-uc08-external-test.svg)

## SDD v2 live-analysis sequence

![SDD v2 live-analysis sequence](sequence-live-analysis.svg)

## Future work — extension-relay sequence (not built, D69 (1))

![Future-work extension-relay sequence, not built](sequence-extension-relay.svg)

## SDD v2 operational data classes

![SDD v2 operational data class model](class-operational-data.svg)

## SDD v2 deployment model

![SDD v2 deployment model](deployment-runtime.svg)
