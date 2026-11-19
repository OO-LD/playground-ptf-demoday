# Pyodide Feasibility Test: Results

Date: 2026-11-19. Test page: [app.py](app.py).

## Setup

- panelini 1.3.1, Panel 1.10.0, Bokeh 3.10.2, Pyodide 314.0.7 (Python 3.14.2)
- Browser: Chromium via Playwright, page served with `python -m http.server`

## Test 1: Core functions (online)

Built with `panel convert app.py --to pyodide-worker --out build --requirements panelini pyyaml jsonschema pyld`.

| Check | Result | Evidence |
|---|---|---|
| Imports of panelini, pyyaml, jsonschema, pyld in Pyodide | ✅ | Console `FEASIBILITY PASS imports` |
| YAML parsing, JSON Schema validation, JSON-LD expansion with an in-memory remote context loader | ✅ | `schema:worksFor` expanded to `https://schema.org/worksFor` |
| Validation error with path and message | ✅ | `path=['name'] msg=42 is not of type 'string'` |
| MonacoEditor (YAML) and GraphDetailTool render | ✅ | [screenshot-1-loaded.png](screenshot-1-loaded.png) |
| Button adds a node and a labelled edge to the graph | ✅ | [screenshot-2-interaction.png](screenshot-2-interaction.png) |
| Keyboard edit in Monaco reaches the Python callback | ✅ | Console `FEASIBILITY PASS editor sync valid` |

## Test 2: Colored snippet blocks

Implementation:

- [monaco_patch/src/monacoeditor_component.js](monaco_patch/src/monacoeditor_component.js): the
  panelini Monaco component source from branch `feat/monaco-schema-store-and-languages` (commit
  `b299390`), with a new `decorations` model property. The released panelini 1.3.1 bundle was built
  from the same source.
- [widgets/](widgets/): package `playground-widgets` with `DecoratedMonacoEditor`, a subclass of the
  panelini `MonacoEditor` that loads the patched bundle. The installed panelini stays unchanged.
- Build: `cd monaco_patch && npm ci && npm run build`, copy `dist/monacoeditor.mjs` to
  `widgets/src/playground_widgets/monacoeditor_decorated.mjs`, then `uv build --wheel -o wheels` in
  `widgets/`.

Behaviour: Python sets `decorations` as a list of `{start_line, end_line, color}`. The browser
colors these lines. An edit that touches a block removes that block only. The browser writes the
remaining blocks back to Python, with line numbers adjusted to the edit.

| Check | Result | Evidence |
|---|---|---|
| Inserted context snippet is red, schema snippet is green | ✅ | [screenshot-3-markers-inserted.png](screenshot-3-markers-inserted.png) |
| Typing inside the red block removes only the red color | ✅ | Python receives `[{"start_line": 7, "end_line": 8, "color": "#008000"}]` |
| A new line above the green block moves it from lines 7-8 to 8-9 | ✅ | Python receives `[{"start_line": 8, "end_line": 9, ...}]`, [screenshot-4-markers-after-edit.png](screenshot-4-markers-after-edit.png) |

## Test 3: Offline bundle

[bundle_offline.py](bundle_offline.py) post-processes the build:

- Downloads the Pyodide core files and the 30 Pyodide packages that the app uses.
- Downloads 13 wheels (PyPI packages, Bokeh and Panel) into `vendor/wheels`.
- Copies the Panel and Bokeh static files from the local Python environment.
- Writes a service worker `sw.js`. It answers requests for the Pyodide, Panel and Bokeh CDN URLs with
  the local copies. Panel creates CDN URLs in 41 modules, so a service worker is more reliable than
  rewriting URLs.
- Writes `index.html`, which registers the service worker and then opens `app.html`.
- Rewrites the installation in `app.js` to local wheels with `deps=False`.

The package list comes from [packages.json](packages.json), which the test page logged in Pyodide
(`micropip.list()`).

Test: new browser context with an empty cache. Every request to a host other than `localhost` was
aborted.

| Check | Result | Evidence |
|---|---|---|
| Service worker controls the page | ✅ | `navigator.serviceWorker.controller` set |
| No request to an external host | ✅ | Blocked list empty, failed request list empty |
| All Python checks, color blocks and graph update | ✅ | [screenshot-5-offline.png](screenshot-5-offline.png) |
| Time until the Python code ran | 9 s | Local files, empty cache |

Bundle size: 114.8 MB in total. Pyodide 26 MB, wheels 8 MB, Bokeh 21 MB, Panel 60 MB (48 MB of it is
`panel/bundled`, mostly not used by this page). Copying only the requested files would reduce the size.

## Findings

- `panelini` core needs only `panel` and `param`. Its JavaScript bundles ship inside the wheel.
- Pyodide also installs pandas, numpy, lxml and Pillow, because Panel and pyld depend on them.
- The browser shows one error from Panel in every run: `TypeError: e is not a function`
  (panel.min.js). I did not investigate it. It had no visible effect.
- The pre-rendered `app.html` is 8 MB, because the Monaco bundle (6.6 MB) is embedded inline.

## Limits of these tests

- The offline test blocked requests in Playwright. I did not disconnect the machine from the network.
  I did not verify that Playwright's request blocking also covers requests from the web worker.
  However, the browser loaded all Pyodide packages and wheels, and the server only has local files.
- The service worker needs `http://localhost` or HTTPS. Opening `app.html` from the file system
  (`file://`) does not work.
- GitHub Pages hosting is not tested. Expected to work, because the build is static files only.
- Only Chromium was tested.

## Conclusion

The technical base works for all tested functions: panelini in Pyodide, colored snippet blocks with
a small patch to the Monaco component, and operation without internet access.

## Test 4: GraphDetailTool events (PLAN.md Task 0)

Spike page: [graph_events.py](graph_events.py). Tested in Chromium, 2026-11-19.

| Action in the browser | What Python receives | Result |
|---|---|---|
| Click on a node | `click` event with `nodes: ["alice"]` | ✅ |
| Click on an edge | `selectEdge` event with the edge id | ✅ |
| Draw an edge in "Add Edge" mode | `edgeCreated` event and a new `edges` list | ✅ |
| Right-click on a node or edge with `callback_name_dict` | A menu with the given entries. Choosing one calls the context menu callback with `(element_type, element_id, action_id)`, for example `node acme rename` | ✅ |
| Delete a node with the keyboard | Nothing. The component has no keyboard delete. Deletion exists only through the vis-network manipulation toolbar. | ❌ |
| Python sets `nodes`/`edges` back after a browser change (reject) | Not verified. Drawing edges with the mouse in Playwright was unreliable, because the graph layout and size changed after each action. | not tested |

### Answers to the Task 0 questions

1. Events: see the table. Node edits from the detail JSON editor of the GraphDetailTool change
   `nodes` from Python (`update_node`), so Python can watch them.
2. Reject: not needed with the chosen design (below), because Python validates an edit before
   it changes the graph.
3. Read-only schema nodes: schema nodes get no `callback_name_dict`, and the detail form shows
   them as read-only.
4. Property selection: option A, as planned: a form outside the canvas.

### Decision

The graph has no drawing mode (no "Add Node", "Add Edge" toolbar). Graph edits use:

- Click on a node: a detail form in the playground with editable values and name (rename).
- Right-click menu (`callback_name_dict`): "Delete link" on property edges, "Delete" on example
  nodes.
- An "Add link" form: source node, property (from the context mappings with `@id` values),
  target node.

Reasons: drawing an edge needs precise mouse movement on a moving graph, which is hard for
visitors and was unreliable in automated tests. With forms, Python checks every edit before it
applies it, so no graph state has to be reset.

### Observation

The graph area changed its size during the test (the canvas height collapsed after content in the
side panel changed). The final layout must give the graph a fixed height.
