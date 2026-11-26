# OO-LD Playground: Requirements and Software Components

Version 0.1, 2026-11-19. Derived from [SPEC.md](SPEC.md). Section references (§) point to SPEC.md.

## 1. Functional requirements

Each requirement has an ID, its source in the spec, and the acceptance criterion (AC, SPEC.md
section 11) that checks it.

### Layout and state

| ID | Requirement | Source | AC |
|---|---|---|---|
| F-01 | The page shows a documents section (left) and a graph section (right). | §4 | 1 |
| F-02 | The initial state matches the table in §5. | §5 | 1 |
| F-03 | Each step control shows its step number. | §4 | 1 |
| F-04 | Each editor header shows the document title in the document color. | §4, §6.4 | 1 |

### Steps

| ID | Requirement | Source | AC |
|---|---|---|---|
| F-10 | Step 1 inserts `$schema` into the Person instance as a blue block, expands the schema editor, adds the schema node and the `HasSchema` edge. | §6.1 | 2 |
| F-11 | Step 3 inserts the `@context` block into the Person schema as a red block. | §6.3 | 3 |
| F-12 | Step 2 inserts `properties` and `required` into the Person schema as a green block. | §6.2 | 4 |
| F-13 | "Add a second node" shows the Organisation editors and adds their nodes and `HasSchema` edge. | §6.4 | 5 |
| F-14 | "Link both" inserts `works_for` into Person schema (property and context mapping) and Person instance, colored by building block. | §6.4a | 6 |
| F-15 | A step repeated does not change the document. | §7.4 | 8 |
| F-16 | "Add more Persons" and "Add more Organisations" (step 6, with badge and check mark) add one example per click, up to five, and are disabled before step 5 and after five clicks. A new Person works for the newest added Organisation (ACME without one). A click collapses the four document boxes. | §6.5 | 9 |

### Editors

| ID | Requirement | Source | AC |
|---|---|---|---|
| F-20 | Editors show YAML by default. A switch converts to JSON and back without data loss. | §7.1 | 12 |
| F-21 | The switch is disabled while the document has a syntax error. The switch removes the color blocks of that editor. | §7.1 | 12 |
| F-22 | All editors accept keyboard input at any time. Typed text has the default color. | §7.2 | 7 |
| F-23 | An edit that touches a color block removes that block only. Other blocks move with the text. | §7.2 | 7 |
| F-24 | The validation line shows one of four results, with line number and path for errors. Only the first error. | §7.3 | 4 |
| F-25 | Snippet insertion works on the parsed document. The button is disabled while the target has a syntax error. | §7.4 | 2, 3, 4 |

### Undo and Reset

| ID | Requirement | Source | AC |
|---|---|---|---|
| F-30 | The playground stores the state before each change listed in §7.5. | §7.5 | 13 |
| F-31 | "Undo" restores the previous state, including color blocks and editor visibility. Up to 50 steps. Disabled when the history is empty. | §7.5 | 13 |
| F-32 | "Reset" restores the initial state and clears the history. | §7.5 | 13 |

### Graph

| ID | Requirement | Source | AC |
|---|---|---|---|
| F-40 | The graph is built from the expanded JSON-LD of all valid documents, with contexts resolved in memory. | §9.1 | 2, 3, 6 |
| F-41 | One node per instance and per referenced schema. Label from `schema:name`, else the last part of `id`. Color by document. | §9.2 | 1, 5 |
| F-42 | `HasSchema` edges, and one edge per mapped property whose value is the IRI of another entity. Literal values only in node details. | §9.3 | 2, 3, 6 |
| F-43 | Graph edits change the documents as listed in §9.4. | §9.4 | 10, 11 |
| F-44 | A graph edit that would make a document invalid is rejected, with the reason shown. | §9.4 | none (add test) |
| F-45 | Schema nodes and `HasSchema` edges cannot be edited in the graph. A click on a schema node binds the "Schema editor" card (format switch, validation line, no color blocks, left blocks kept) to its document. A click on an instance node shows that instance nodes are edited in the form editor. | §9.4 | none (add test) |
| F-47 | Node details label a field with the `title` of the property in the schema, else with the document key. Each link property of the schema context (a `@type: @id` term whose schema property has no `format` keyword) has a select ("(none)" and the other entity nodes, or only the entity nodes whose `$schema` is in the `x-oold-range` of the schema property, with a current value outside the range kept as an option) that "Apply" writes to the document. There is no "Add link" form. | §9.4 | none (add test) |
| F-48 | The Employee schema maps `employed_at` to `foaf:member` (`@reverse`, primary) and lists `schema:worksFor` as `closeMatch` synonym in `x-oold-context` (`x-oold-sssom` block, OO-LD 1.0.1). `email` has `format: iri`. Each schema document starts with `$id`, its schema IRI. The Organisation schema gives `url` `format: uri`. The graph has the edges `foaf:member` (Organisation to Employee) and `schema:worksFor` (Employee to Organisation, dashed, marked as closeMatch). | §9.3 | none (add test) |
| F-46 | A change in an editor updates the graph. | §9.1 | 10 |

## 2. Non-functional requirements

| ID | Requirement | Check |
|---|---|---|
| N-01 | The app runs completely in the browser (Pyodide). No server logic. | Build output contains only static files |
| N-02 | The local build runs without internet access when served from `localhost`. | AC 14 |
| N-03 | The same build runs on GitHub Pages. | AC 15 |
| N-04 | Supported browser: Chromium-based (Chrome, Edge). | E2E tests in Chromium |
| N-05 | The app is ready for input within 20 seconds on first load from the local bundle. | Measured in E2E test (feasibility test: 9 s) |
| N-06 | An action (button, edit) updates editors and graph within 1 second. | Measured in E2E test |
| N-07 | Controls are usable by a visitor without training: one click per step, disabled buttons for unavailable actions. | Manual review on the demo day rehearsal |
| N-08 | The core logic (documents, snippets, validation, graph model, history) has no Panel dependency and runs under plain CPython. | Unit tests run without a browser |
| N-09 | Technical writing (README, comments) follows the rules in the user's CLAUDE.md: no em dashes, no figurative language. | Review |

## 3. Software components

### 3.1 Overview

```
demoday-playground/
├── src/oold_playground/          Python package, the app
│   ├── core/                     Pure Python logic (N-08), no Panel import
│   │   ├── documents.py
│   │   ├── snippets.py
│   │   ├── validation.py
│   │   ├── linked_data.py
│   │   ├── graph_model.py
│   │   ├── state.py
│   │   └── history.py
│   ├── data/                     Initial documents, snippets, examples (JSON/YAML)
│   ├── ui/                       Panel components
│   │   ├── editor_card.py
│   │   ├── snippet_card.py
│   │   ├── graph_pane.py
│   │   └── layout.py
│   └── app.py                    Entry point for `panel convert`
├── widgets/                      Package playground-widgets (DecoratedMonacoEditor)
├── monaco_patch/                 Patched Monaco component source and build
├── build/                        Build scripts: convert, offline bundle
├── tests/
│   ├── unit/                     pytest, CPython
│   └── e2e/                      Playwright, one test per acceptance criterion
└── .github/workflows/pages.yml   GitHub Pages deployment
```

The `widgets/`, `monaco_patch/` and `bundle_offline.py` parts move from `feasibility/` to their
final place. `feasibility/` stays as a record of the test.

### 3.2 Core components (pure Python)

| Component | Responsibility | Main interface | Requirements |
|---|---|---|---|
| `documents.py` | Parse and serialize YAML and JSON. Keep key order. Find the line of a key path through the YAML node marks (`yaml.compose`). | `parse(text, fmt) -> dict`, `dump(data, fmt) -> str`, `line_of(text, fmt, path) -> int` | F-20, F-24 |
| `snippets.py` | Snippet definitions. Insert a snippet into a parsed document at its defined place. Report the inserted keys, so that the caller can compute the color block lines. | `insert(doc, snippet) -> (doc, inserted_paths)`, `is_present(doc, snippet) -> bool` | F-10 to F-15, F-25 |
| `validation.py` | Syntax check and JSON Schema check. Return the first error with line and path. | `validate(text, fmt, schema) -> Result` | F-24 |
| `linked_data.py` | In-memory document loader that maps schema IRIs to the current schema documents. Expand an instance with the context of its schema (`pyld`). | `expand(instance, schemas) -> list` | F-40 |
| `graph_model.py` | Build nodes and edges from expanded documents (F-41, F-42). Translate a graph edit into a document change, and reject edits that make a document invalid. | `build(state) -> (nodes, edges)`, `apply_graph_edit(state, edit) -> state or error` | F-40 to F-45 |
| `state.py` | Immutable playground state: documents, formats, color blocks, visible editors, completed steps, added examples. Initial state from `data/`. | `PlaygroundState`, `initial_state()` | F-02 |
| `history.py` | Undo stack with a limit of 50. | `push(state)`, `undo() -> state`, `clear()`, `can_undo` | F-30 to F-32 |

### 3.3 UI components (Panel)

| Component | Responsibility | Requirements |
|---|---|---|
| `editor_card.py` | Collapsible card: header with title and color, `DecoratedMonacoEditor`, YAML/JSON switch, validation line. Sends edits to the controller, receives text and color blocks. | F-04, F-20 to F-24 |
| `snippet_card.py` | Collapsible card with step number, colored header, read-only snippet text, "Insert snippet to schema" button, fixed note. | F-03, F-11, F-12 |
| `graph_pane.py` | Wraps the panelini `GraphDetailTool`. Sets nodes and edges from `graph_model`. Converts its events (node edit, edge add and delete, node delete) into graph edits. Shows rejected edits. Shows the link selects of the node details and binds the schema editor to the clicked schema node. | F-41 to F-46 |
| `layout.py` | Builds the page, step controls, "Add more ...", "Undo" and "Reset" buttons. | F-01, F-03, F-16, F-31, F-32 |
| Controller (in `app.py` or `controller.py`) | Holds the current state and the history. Each action: push state, compute new state with core functions, render editors and graph from the new state. | All |

Data flow: every action produces a new `PlaygroundState`. The UI renders the state. Undo replaces
the state with the previous one and renders it. This gives one code path for all actions and makes
Undo complete by construction.

### 3.4 Editor widget

| Component | Responsibility | Status |
|---|---|---|
| `playground-widgets` package | `DecoratedMonacoEditor` with the `decorations` property. | Working in feasibility test |
| `monaco_patch/` | Patched panelini Monaco component source (from panelini branch `feat/monaco-schema-store-and-languages`, commit `b299390`), built with Vite. | Working in feasibility test |

### 3.5 Data files

| File | Content |
|---|---|
| `data/person_instance.yaml` | Initial Person instance (§8.1) |
| `data/person_schema.yaml` | Initial Person schema (title and type only) |
| `data/organisation_instance.yaml`, `data/organisation_schema.yaml` | Complete Organisation documents (§8.2) |
| `data/snippets.yaml` | Snippet content and colors: schema reference, context, JSON Schema, `works_for` link parts |
| `data/notes.yaml` | Fixed notes on vocabularies and schemas |
| `data/examples/persons.json` | Up to five Person examples |
| `data/examples/organisations.json` | Up to five Organisation examples |

### 3.6 Build and deployment

| Component | Responsibility |
|---|---|
| `build/build.py` | Build `playground-widgets`, run `panel convert --to pyodide-worker`, copy the output to `dist/`. |
| `build/bundle_offline.py` | From the feasibility test. Adds vendor files, service worker and `index.html` for offline use. Extension: copy only the requested files to reduce the size. |
| `.github/workflows/pages.yml` | Build and publish `dist/` to GitHub Pages. |

### 3.7 Tests

| Component | Scope |
|---|---|
| `tests/unit/` | pytest for all core components, under CPython. Covers F-10 to F-15, F-20, F-24, F-30 to F-32, F-40 to F-45 at logic level. |
| `tests/e2e/` | Playwright (Python), against the built page served from `localhost`. One test per acceptance criterion. The offline test blocks all requests to hosts other than `localhost`. |

## 4. Dependencies

| Package | Version | Use | Where |
|---|---|---|---|
| panel | 1.10.0 | UI framework, Pyodide conversion | Pyodide and build |
| bokeh | 3.10.2 | Required by Panel | Pyodide and build |
| panelini | 1.3.1 | GraphDetailTool, MonacoEditor base class | Pyodide |
| pyyaml | 6.0.x | YAML | Pyodide (built in) |
| jsonschema | 4.x | Validation | Pyodide (built in) |
| pyld | 3.3.0 | JSON-LD expansion | Pyodide |
| Pyodide | 314.0.7 (Python 3.14) | Python in the browser | Browser |
| monaco-editor, monaco-yaml, vite | 0.52.2, 5.5.x, 5.x | Patched editor bundle | Build (Node.js) |
| pytest, playwright | current | Tests | Development |
| uv | current | Python environments and wheel build | Development |

The versions are the ones used in the feasibility test. The build pins them.

## 5. Open technical points

These points are not verified yet. The implementation plan must handle them early.

1. **GraphDetailTool events.** The feasibility test only set nodes and edges from Python. It did not
   check which events the tool sends for node edits, edge creation and deletion, or how to reject
   an edit. The GraphDetailTool has `network_event_callback` and `update_node`. A short test is
   needed before `graph_pane.py` is built.
2. **Property selection on edge creation.** The GraphDetailTool has no built-in dialog for this.
   `graph_pane.py` needs a small selection widget.
3. **YAML line lookup for JSON format.** `line_of` uses YAML node marks. JSON is a subset of YAML,
   so the same method should work for JSON text. Not tested.
4. **Bundle size.** Copying only the requested files instead of whole folders. The list of requested
   files comes from the E2E test run.
5. **Panel console error** `TypeError: e is not a function`. No visible effect so far. Investigate
   only if a test shows an effect.
