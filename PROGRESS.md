# OO-LD Playground: Progress Overview

This document tracks the process from the first idea to the finished playground.

Status values: ✅ done, 🔄 in progress, ⏳ waiting for input, ⬜ open

## Documents

| Document | Purpose |
|---|---|
| [idea.md](idea.md) | Textual description of the idea |
| [Idea.png](Idea.png) | Sketch of the layout and the steps (draw.io embedded PNG) |
| [RECOMMENDATIONS.md](RECOMMENDATIONS.md) | General recommendations for teaching OO-LD |
| [IDEA_REVIEW.md](IDEA_REVIEW.md) | Review of the idea and the sketch, with open questions |
| PROGRESS.md | This document |

## Phases

| # | Phase | Status | Result | Notes |
|---|---|---|---|---|
| 1 | Create progress overview | ✅ | PROGRESS.md | |
| 2 | Review idea and sketch | ✅ | [IDEA_REVIEW.md](IDEA_REVIEW.md) | Decisions in section 6 |
| 2a | Pyodide feasibility test | ✅ | [feasibility/RESULTS.md](feasibility/RESULTS.md) | Core functions, colored markers (Monaco patch) and offline bundle work |
| 3 | Revise idea (by author) | ✅ | idea.md, Idea.png | |
| 4 | Write spec | ✅ | [SPEC.md](SPEC.md) | Assumptions confirmed, Undo added |
| 5 | Write requirements and software components | ✅ | [REQUIREMENTS.md](REQUIREMENTS.md) | 5 open technical points in section 5 |
| 6 | Write implementation plan | ✅ | [PLAN.md](PLAN.md) | 17 tasks, Task 0 is a spike on graph events |
| 7 | Review implementation plan | ✅ | [PLAN.md](PLAN.md) | Challenger: 8 questions, 7 led to plan changes |
| 8 | Implement | ✅ | Source code, tags v0.1 to v0.8 | Task 15 (GitHub Pages) postponed |
| 9 | Annotate result and adjust | ⏳ | | With the Annotate Claude Code plugin |

## Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-11-19 | Review answered, see [IDEA_REVIEW.md](IDEA_REVIEW.md) section 6 | Author annotations |
| 2026-11-19 | Part 2 (interoperability) postponed | Focus on demo day scope |
| 2026-11-19 | Bundle Pyodide locally for the first iteration | Offline local deployment first |
| 2026-11-19 | Graph and documents synchronize in both directions | Author annotation |
| 2026-11-19 | Graph shows HasSchema edges besides context-mapped properties | Author confirmation |
| 2026-11-19 | Patch panelini MonacoEditor for colored blocks, as subclass in own package | Author approved a small patch |
| 2026-11-19 | Serve CDN files offline through a service worker | Panel creates CDN URLs in 41 modules |
| 2026-11-19 | Spec assumptions confirmed, Undo button added | Author answers |
| 2026-11-22 | Walkthrough steps 2 and 3 swapped: step 2 JSON Schema snippet, step 3 JSON-LD context snippet | Author request |
| 2026-11-23 | "Link both" is step 5, separate from step 4 "Add a second node"; the walkthrough has 5 steps | Author request |
| 2026-11-23 | "Copy & insert" collapses its snippet card (state `expanded_snippets`); Organisation schema shows red `@context` and green schema blocks | Author request |
| 2026-11-23 | "Add more ..." is step 6 (6 steps in total) and collapses the four document boxes; new Persons link to the newest added Organisation; gaps of 62 px and 31 px in the left column; graph height follows the expanded boxes | Author request |
| 2026-11-24 | Snippet button label "Copy & insert" is now "Insert snippet to schema" (width 200 px) | Author request |
| 2026-11-24 | Gap between the Organisation editors equals the gap between the Person editors (51 px) | Author request |
| 2026-11-24 | Organisation schema: `title` and `type` have no color block, as in the Person schema; green covers `required` and `properties` | Author request |
| 2026-11-26 | Employee schema (FOAF primary mapping, schema.org `x-oold-context` mappings, two edges); "Add link" form replaced by link selects in the node details and a "Schema editor" card; node detail labels are property titles or keys | Author request |
| 2026-11-26 | Node details and Schema editor share the width 1:2 | Author request |
| 2026-11-26 | Organisation schema `url` has `format: uri`, so it is never a link select | Author request |
| 2026-11-26 | Link selects offer only the entities in the `x-oold-range` of the schema property (Organisations for `works_for` and `employed_at`) | Author request |
| 2026-11-26 | Schema nodes sit above their own instances without overlap; edges use curvedCW so labels stay on edges without physics | Author request |
| 2026-11-26 | Layout rows: Employees above the Employee schema above the Person schema; example Organisations above the Organisation schema; dropped nodes keep their position until Reset | Author request |
| 2026-11-26 | Node details show the document value, not the IRI that JSON-LD resolves against the pyld base | Author request |
| 2026-11-27 | Left section (editors) and right section (graph) have 50 % width each | Author request |
| 2026-11-30 | Step 6 has three sub-tasks (Person, Organisation, Employee) and turns green when all are done; explore text on Person and Employee schemas; concept sentences on ids, links and triples in steps 4 and 5 | Author request |
| 2026-11-30 | Legend shows only entries for nodes and edges that are in the graph | Author request |
| 2026-11-30 | closeMatch edges are drawn solid like other edges | Author request |
| 2026-11-30 | Guide card has < and > buttons to browse the cards of the steps and the final card | Author request |
| 2026-11-30 | Draggable splitter between the editor and graph sections (default 50/50, double click resets) | Author request |
