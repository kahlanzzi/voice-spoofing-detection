# Final submission: course deliverables

**Snapshot:** 2026-12-18, at the feature freeze (D69 (4)); submission Wed 23 Dec 2026 ·
**Team:** Donia Mabrouk, Iheb Zemzemi, Malak Ben Salem, Khalil Dridi · **Repository:**
`github.com/kahlanzzi/voice-spoofing-detection` · **Midterm equivalent:** [`../midterm/`](../midterm/)

This folder maps each course requirement for the final submission to the evidence in the repository. It
adds no requirement and changes no decision: the decision register
([`../decisions/README.md`](../decisions/README.md)) and the SRS v4.1 remain the sources of truth
(`AGENTS.md`). Where a requirement is only partly met, the file says so and why.

## Requirement map

| Course requirement | Where it is met | Status at delivery |
|---|---|---|
| **A. Requirements elicitation** (user stories, acceptance criteria, non-functional requirements, priorities) | [backlog.md](backlog.md): every SRS v4.1 requirement with its MoSCoW priority, user story, acceptance criterion and final status; how AI was used and validated | Met |
| **B. Methodology** (Agile flavour and why; planning and estimation) | [methodology.md](methodology.md) | Met |
| **C. Design (UML)**: use-case, class, at least two sequence diagrams, component, deployment; images and source text | [design-uml.md](design-uml.md) → [`../uml/`](../uml/) | Met |
| **D. Implementation**: style guide, unit and integration tests, coverage, CI on every PR, AI-assisted coding | [implementation.md](implementation.md) | Met; 88% line coverage in CI |
| **E. Refactoring and optimization** with before/after metrics | [refactoring.md](refactoring.md) → [`../refactor-optimization-report.md`](../refactor-optimization-report.md) and P4 | Met |
| **F. Documentation**: README, API docs, developer docs, user guide, AI ethics reflection | [documentation.md](documentation.md) | Met |

## Submission checklist

| Item | Where |
|---|---|
| Git repository with commit and PR history | `github.com/kahlanzzi/voice-spoofing-detection` |
| Project proposal PDF and backlog | [Proposal (PDF)](../reference/Voice_Spoofing_Detection_Project_Proposal.pdf); [final backlog](backlog.md) |
| UML diagrams, images and sources | [design-uml.md](design-uml.md) |
| Working code with tests and CI passing | [implementation.md](implementation.md); the CI runs of `main` |
| Refactor and optimization report with metrics | [refactoring.md](refactoring.md) |
| Documentation (README, API, developer) | [documentation.md](documentation.md) |
| AI usage log | [ai-usage-log.md](ai-usage-log.md) |
| Final presentation slides and recorded demo | Submitted separately by the team |
| Signed academic honesty statement | [academic-honesty-statement.md](academic-honesty-statement.md) (signed copy submitted separately) |

## Files in this folder

| File | Content |
|---|---|
| [backlog.md](backlog.md) | Final requirement backlog: SRS v4.1 FR, NFR, PC and WH items with status and evidence |
| [methodology.md](methodology.md) | How the team planned and delivered: stage gates, tracks, weekly sync, estimates, cut line |
| [design-uml.md](design-uml.md) | Index of the UML diagrams by type, with sources and exports |
| [implementation.md](implementation.md) | Code style, test layers, coverage, CI, AI-assisted implementation rules |
| [refactoring.md](refactoring.md) | Refactoring and optimization work with before/after numbers |
| [documentation.md](documentation.md) | Index of the project documentation by audience |
| [openapi.json](openapi.json) | OpenAPI 3 description of the HTTP API, generated from the FastAPI app |
| [ai-usage-log.md](ai-usage-log.md) | AI usage log: tools, counts per month, standing instructions, how AI outputs are flagged |
| [academic-honesty-statement.md](academic-honesty-statement.md) | The statement each member signs; the signed copy is submitted with the project |

## What a reviewer should know first

- **The product is decision support, not proof of fraud or identity** (NFR-05). Every result says so.
- **Results are in-domain only.** The models were validated on the FoR dataset. The single external run
  (Stage 13) was declared invalid (D74), so no external generalisation result exists. The system must
  not be presented as detecting AI voices in general (report Part E §E.6).
- **Production** runs `v0.3.1` (Entry 342). Some acceptance-checklist fixes were merged to `main` after
  the freeze without a new release; production keeps `v0.3.1` (Entry 359).
- The full engineering record is the [project log](../project_log.md); the report is in
  [`../report/`](../report/).
