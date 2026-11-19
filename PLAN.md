# OO-LD Playground: Implementation Plan

Version 0.1, 2026-11-19. Implements [SPEC.md](SPEC.md) and [REQUIREMENTS.md](REQUIREMENTS.md).
IDs F-xx and N-xx refer to REQUIREMENTS.md, AC n to SPEC.md section 11.

## 1. Approach

- **Spike first.** Task 0 clears the largest open point (GraphDetailTool events) before the graph
  code exists. If it fails, the plan changes before most code is written.
- **Core before UI.** All logic lives in `core/` as pure functions on an immutable
  `PlaygroundState` (N-08). Unit tests check it under CPython without a browser.
- **One code path for every action.** Each user action is a function
  `action(state, ...) -> state` in `core/actions.py`. The controller pushes the old state onto the
  history, calls the action, and renders the new state. Undo renders the previous state.
  Change against REQUIREMENTS.md: the actions move from the controller into `core/actions.py`, so
  that they are testable without Panel.
- **E2E tests last, one per acceptance criterion.** They run against the built page.

## 2. Tasks

Each task lists its files, its content, and a check that can fail. "Depends on" lists the tasks
that must be complete first.

### Task 0: Spike on GraphDetailTool events

- Depends on: none
- Files: `feasibility/graph_events.py`, `feasibility/RESULTS.md` (new section)
- Content: a Pyodide page with the GraphDetailTool and two nodes. Log every event from
  `network_event_callback` and from the node detail JSON editor. In the browser: edit a node value,
  rename a node, add an edge, delete an edge, delete a node.
- Questions to answer:
  1. Which event and payload does each action produce?
  2. Can Python reject an edit by setting `nodes` and `edges` back, without a visible conflict?
  3. Can a node be made read-only (schema nodes, F-45)?
  4. How does the visitor choose a property when adding an edge? Option A: a select widget above
     the graph sets the property before "Add Edge". Option B: a dialog after the edge is drawn.
- Check: RESULTS.md lists each action with its event and payload, and answers questions 2 to 4
  with evidence from the browser console.
- If an action produces no usable event: stop and report. The spec (§9.4) then needs a change.
- Fallbacks for questions 2 to 4:
  - Question 2: if Python cannot reset the graph without a conflict, stop and report, as for a
    missing event. A visible flicker alone is accepted (see section 5).
  - Question 3: if a node cannot be made read-only, `graph_model` rejects every edit of a schema
    node with the same reject mechanism as in question 2.
  - Question 4: option A (select widget before "Add Edge") is the default. Option B only if Task 0
    shows that it works.

### Task 1: Project structure

- Depends on: none (parallel to Task 0)
- Files:
  - `pyproject.toml` (package `oold-playground`, src layout, dependencies from REQUIREMENTS.md §4,
    dev dependencies pytest and playwright)
  - `src/oold_playground/__init__.py`, `core/__init__.py`, `ui/__init__.py`
  - Move `feasibility/widgets/` to `widgets/`, `feasibility/monaco_patch/` to `monaco_patch/`,
    `feasibility/bundle_offline.py` to `build/bundle_offline.py` (with `git mv`, so `feasibility/`
    keeps its RESULTS.md and screenshots, and the history stays)
  - `.gitignore`: update the paths of the moved build artifacts
- Check: `uv sync` succeeds, `uv run pytest` runs (no tests yet, exit code 5 accepted),
  `uv run python -c "import oold_playground, playground_widgets"` succeeds.

### Task 2: Data files

- Depends on: Task 1
- Files: `src/oold_playground/data/` as listed in REQUIREMENTS.md §3.5
- Content:
  - Person and Organisation documents from SPEC.md §8.
  - `snippets.yaml`: one entry per snippet with `id`, `step`, `target` (document id), `color`,
    `content` (the keys to insert), and `place` (top level key order).
  - Five Person examples: different names and properties, all with
    `works_for: https://example.org/org/acme`.
  - Five Organisation examples.
- Check: a unit test loads every file, and every example validates against the complete schema of
  its type.

### Task 3: `core/documents.py`

- Depends on: Task 1
- Content: `parse`, `dump`, `line_of` (REQUIREMENTS.md §3.2). YAML dump with `sort_keys=False`,
  JSON dump with indent 2. `line_of` uses `yaml.compose` node marks for both formats.
- Check: unit tests for round trip YAML -> JSON -> YAML without data loss (F-20, AC 12), and
  `line_of` returns the correct line for a nested path in YAML and in JSON text (open point 3).

### Task 4: `core/validation.py`

- Depends on: Task 3
- Content: `validate(text, fmt, schema) -> Result` with the four result types of SPEC.md §7.3.
- Check: unit tests for each result type. The schema error for `name: 42` names line 3 and path
  `name` (AC 4).

### Task 5: `core/snippets.py`

- Depends on: Tasks 2, 3
- Content: `insert(doc, snippet) -> (doc, inserted_paths)` and `is_present`. A helper computes the
  color block line ranges from the dumped text and the inserted paths (with `line_of`).
- Check: unit tests for each snippet: correct place in the document, correct line range, and a
  second insert changes nothing (F-15, AC 8).

### Task 6: `core/linked_data.py`

- Depends on: Task 3
- Content: in-memory document loader, `expand(instance, schemas)`. An unknown IRI raises an error
  that the validation line can show. No network access.
- Check: unit tests: `name` expands to `https://schema.org/name`, `works_for` to an `@id` value
  of `https://schema.org/worksFor`. A test with the loader asserts that no network function is
  called.

### Task 7: `core/state.py` and `core/history.py`

- Depends on: Task 2
- Content: frozen dataclass `PlaygroundState` with documents, formats, color blocks, visible
  editors, completed steps, added examples. `initial_state()` from `data/`. `History` with a
  limit of 50.
- Check: unit tests: `initial_state()` matches SPEC.md §5. History: push 51 states, undo 50 times,
  `can_undo` is false afterwards. `clear()` empties it.

### Task 8: `core/graph_model.py`

- Depends on: Tasks 0, 4, 6, 7
- Content: `build(state) -> (nodes, edges)` (F-40 to F-42). `apply_graph_edit(state, edit)` for
  the edit types found in Task 0 (F-43 to F-45). Uses `validate` from Task 4 for the reject rule.
- Check: unit tests:
  - Initial state: 1 node, 0 edges.
  - After steps 1 to 4: 4 nodes, 2 `HasSchema` edges, 1 `schema:worksFor` edge.
  - After steps 1 to 4 and two Person examples: each example node has a `schema:worksFor` edge to
    ACME (AC 9).
  - A property that the context does not map produces no edge.
  - Rename of the Alice node changes `name` in the Person instance (AC 10).
  - A value change in node details changes that property in the document.
  - Adding a `schema:worksFor` edge sets `works_for` in the source document. Deleting it removes
    `works_for` (AC 11).
  - Deleting an example node removes its document.
  - An edit of a schema node is rejected (F-45).
  - An edit that makes a document invalid is rejected and returns the reason (F-44).

### Task 9: `core/actions.py`

- Depends on: Tasks 4, 5, 7, 8
- Content: one function per action: `insert_schema_reference`, `insert_snippet`,
  `add_second_node`, `link_both`, `add_example`, `edit_text`, `switch_format`, `graph_edit`. Each
  returns a new state. `switch_format` removes the color blocks of that editor (F-21).
  `edit_text(state, doc_id, text, decorations)` takes the color blocks that the browser sends
  back. The patched Monaco JavaScript removes touched blocks and moves the others (F-22, F-23,
  verified in feasibility/RESULTS.md Test 2). Python stores the result and does not recompute it.
- Rule for the controller: if the new state equals the old state (for example a repeated step
  button, F-15), the controller does not push to the history and does not render.
- Check: unit tests for each action and for the full sequence of steps 1 to 4. A test performs
  steps 1 to 4 with a `History` and undoes them in reverse order back to `initial_state()` (F-31,
  logic part of AC 13). A test repeats step 1 and asserts that the history length stays the same.
  A test calls `edit_text` with changed decorations and asserts that the state contains them.

### Task 10: UI cards

- Depends on: Tasks 1, 9
- Files: `ui/editor_card.py`, `ui/snippet_card.py`
- Content: as in REQUIREMENTS.md §3.3. The editor card renders `text`, `decorations`, format and
  validation result from the state. It reports keyboard edits and switch clicks as callbacks.
  Rendering sets `value` and `decorations` only when they differ from the current editor values.
  The patched JavaScript also skips `setValue` for an unchanged text, so the cursor does not move
  while the visitor types.
- Check: unit tests with Panel under CPython: rendering a state sets the editor value and
  decorations, and a simulated value change calls the callback once. Rendering the state that
  results from that edit calls the callback zero more times (one edit gives one history entry).

### Task 11: `ui/graph_pane.py`

- Depends on: Tasks 0, 8
- Content: wraps the GraphDetailTool. Renders nodes and edges. Converts events into graph edits as
  found in Task 0. Shows rejected edits. Property selection as decided in Task 0.
- Check: unit test with simulated event payloads from Task 0: each payload produces the correct
  graph edit.

### Task 12: Layout, controller and app

- Depends on: Tasks 10, 11
- Files: `ui/layout.py`, `src/oold_playground/controller.py`, `src/oold_playground/app.py`
- Content: page layout of SPEC.md §4. The controller holds state and history and connects all
  callbacks to `core/actions.py`. Buttons are disabled according to the state (F-16, F-25, F-31).
- Check: `panel serve src/oold_playground/app.py` starts, and a manual walk through steps 1 to 4
  in the browser shows no Python error in the console.

### Task 13: Build

- Depends on: Task 12
- Files: `build/build.py`, `build/bundle_offline.py` (extended)
- Content: `build.py` builds the widget wheel, runs `panel convert --to pyodide-worker` with the
  app, the `oold-playground` wheel and the widget wheel, and writes `dist/`. Option `--offline`
  runs `bundle_offline.py` with the full copy of the vendor folders. Trimming happens in Task 14.
- Check: `uv run python build/build.py --offline` produces `dist/index.html`, `dist/app.html` and
  `dist/sw.js`. The size of `dist/` is reported. The page loads when `dist/` is served under a
  sub-path (for example `http://localhost:<port>/demoday-playground/`), as on GitHub Pages.

### Task 14: E2E tests

- Depends on: Task 13
- Files: `tests/e2e/conftest.py` (serve `dist/` on a free port, Chromium, optional request
  blocking), `tests/e2e/test_ac_*.py`
- Content: one test per acceptance criterion AC 1 to AC 14, plus tests for F-44 and F-45, plus
  timing for N-05 and N-06. AC 14 runs the tests of AC 1 to 6 with all requests to hosts other
  than `localhost` blocked. The fixture serves `dist/` under a sub-path, as on GitHub Pages.
- These tests are also the check that `pyld`, `jsonschema` and `core/` behave under Pyodide as in
  the CPython unit tests: AC 2 to 6 run that code in the built page.
- Bundle trimming (open point 4), after the full suite passes:
  1. Run the full suite once on the full bundle and record every file the server delivers from
     `vendor/`.
  2. `bundle_offline.py --keep-list <file>` copies only those files.
  3. Rebuild and run the full suite again, including AC 14. If it fails, keep the full copy.
- Check: `uv run pytest tests/e2e` passes on the final bundle.

### Task 15: GitHub Pages

- Depends on: Task 13
- Files: `.github/workflows/pages.yml`
- Content: build without `--offline` and publish `dist/`.
- Check: AC 15 can only be checked after the repository has a GitHub remote. Until then the
  workflow is checked with `actionlint` if available. This is noted as unverified.

### Task 16: README

- Depends on: Tasks 13, 14
- Files: `README.md`
- Content: purpose, how to run locally (offline build and a static server), how to build, how to
  run the tests, project structure. Follows the writing rules of N-09.
- Check: every command in the README runs as written.

## 3. Order and parallel work

```
Task 0 ──────────────────────────┐
Task 1 ─┬─ Task 2 ─┬─ Task 5 ─┐  │
        ├─ Task 3 ─┼─ Task 4 ─┤  │
        │          └─ Task 6 ─┼─ Task 8 ─ Task 9 ─ Task 10 ─┐
        │   Task 2 ─ Task 7 ──┘        Task 0, 8 ─ Task 11 ─┴─ Task 12 ─ Task 13 ─┬─ Task 14 ─ Task 16
        │                                                                         └─ Task 15
```

- Tasks 0 and 1 run in parallel.
- Tasks 3 to 7 can run in parallel once their inputs exist.
- Everything from Task 12 on is sequential.

## 4. Execution

- Substantial tasks go to the `executor` agent with the task text, the file paths and the check
  command. Small single-file tasks are done directly.
- After all tasks: the `verifier` agent checks the result against REQUIREMENTS.md and SPEC.md
  section 11, with the command `uv run pytest`.
- One commit per task. Commit messages follow the user's CLAUDE.md rules.
- The visual result is then reviewed with the Annotate plugin (PROGRESS.md phase 9).

## 5. Risks

| Risk | Effect | Handling |
|---|---|---|
| GraphDetailTool does not report an action (Task 0) | §9.4 cannot be fully implemented | Stop after Task 0 and decide with the author: reduce the graph edits, or patch panelini |
| Rejecting a graph edit causes visible flicker | Visitor confusion | Accept for the demo, or show the reason prominently |
| Color block line ranges are wrong after dump (key order, multi-line values) | Wrong colors | Unit tests in Task 5 with multi-line snippets |
| Bundle file trimming misses a file that only one action requests | Offline failure on the demo day | AC 14 runs all steps offline; keep the full copy as fallback |
| `TypeError: e is not a function` from Panel gets a visible effect | Broken UI part | Investigate only when an E2E test fails because of it |
| Pyodide load time on the demo machine | Slow start | Open the page before visitors arrive; N-05 measures it |
