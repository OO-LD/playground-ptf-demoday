# OO-LD Playground

An interactive browser page that explains Object Oriented Linked Data (OO-LD) in six steps.
A visitor adds a schema reference, a JSON-LD context and a JSON Schema to a small YAML document,
and a graph shows how the data becomes linked. The page runs completely in the browser with
Pyodide and works without internet access.

Documents: [SPEC.md](SPEC.md) (behaviour), [REQUIREMENTS.md](REQUIREMENTS.md),
[PLAN.md](PLAN.md), [PROGRESS.md](PROGRESS.md), [feasibility/RESULTS.md](feasibility/RESULTS.md).

## Run locally

Requirements: [uv](https://docs.astral.sh/uv/), Node.js (only to build the editor bundle), and
internet access for the first build.

```
uv sync
uv run python build/build.py --offline --keep-list build/vendor_keep.txt
uv run python build/static_server.py
```

Then open `http://localhost:8000/demoday-playground/index.html` in Chrome, Edge or Firefox.

- The first load takes about 10 seconds, until Python runs in the browser.
- After the build, the page needs no internet access. A service worker serves all library files
  from `dist/vendor/`.
- The page must be served over `http://localhost` or HTTPS. Opening `dist/app.html` from the file
  system does not work.
- Use `--port` to choose another port.

## Use

The guide panel at the top shows the next step and what to look at. The next control has an
orange outline.

1. Insert schema reference: the instance references its schema.
2. JSON Schema snippet: properties get a structure, and the instance is validated.
3. JSON-LD context snippet: properties get a meaning (`name` becomes `schema:name`).
4. Add a second node: the Organisation ACME appears with its schema.
5. Link both: Alice works for ACME, and the graph shows the link.
6. Add more: add at least one more Person, then one more Organisation, then at least one more
   Person. A new Person works for the newest added Organisation, or for ACME when there is none,
   and uses the Employee schema once an Organisation was added. "Add more Organisations" is enabled
   after the first example Person. The four main documents collapse.

After step 6: add more examples, click a node to edit its values, right-click
a link to delete it, or change a link with the select of its property in the node details.
Every change in the graph changes the documents, and every change in an editor changes the graph.
Undo reverses the last change, Reset restores the start.

The node details label each field with the `title` of the property in the schema, or with the
document key when the schema has no title. Click a schema node to edit that schema in the
"Schema editor" next to the node details. The Schema editor shows no color blocks, and the
boxes on the left keep theirs. Persons that "Add more Persons" creates after an example
Organisation use the Employee schema (FOAF `foaf:member` as primary mapping, `schema:worksFor`
as closeMatch and `schema:name` as exactMatch `x-oold-context` mappings). The graph shows both
edges and draws the closeMatch edge `schema:worksFor` solid like other edges.

## Project structure

| Path | Content |
|---|---|
| `src/oold_playground/core/` | Pure Python logic: documents, validation, snippets, JSON-LD, graph model, state, history, actions, guide |
| `src/oold_playground/ui/` | Panel components: editor and snippet cards, graph pane, guide panel, layout |
| `src/oold_playground/data/` | Initial documents, snippets, notes, guide texts, examples |
| `src/oold_playground/controller.py`, `app.py` | Controller and app entry point |
| `widgets/` | Package `playground-widgets`: Monaco editor with colored line blocks |
| `monaco_patch/` | Source of the patched panelini Monaco component |
| `build/` | Build script, offline bundling, static server |
| `tests/unit/`, `tests/e2e/` | Unit tests (CPython) and browser tests (Playwright) |
| `feasibility/` | Feasibility tests and their results |

## Tests

```
uv run pytest tests/unit -q
uv run playwright install chromium
uv run pytest tests/e2e -q
```

The browser tests use the built `dist/` folder and take about 8 minutes. They serve the page
under the sub-path `/demoday-playground/` and include a run with all external requests blocked.

## Development notes

- `uv run panel serve src/oold_playground/app.py` runs the app with a Python server, without the
  Pyodide build. This is faster for UI changes.
- `uv run python build/build.py --offline --keep-list build/vendor_keep.txt` rebuilds `dist/`. Run
  it after each source change, because `build/static_server.py` serves only the built files.
- `uv run python build/static_server.py` serves `dist/` at
  `http://localhost:8000/demoday-playground/index.html`.
- The browser can keep an old `app.resources.zip` in its HTTP cache, and a hard reload does not
  replace it. After a rebuild, enable "Disable cache" in the DevTools Network tab or clear the site
  data of `localhost:8000`.
- The editor bundle is built from `monaco_patch/` with `npm ci && npm run build`. `build.py` does
  this when the bundle is missing.
- `build/vendor_keep.txt` lists the library files that the page requests. To record it again, run
  the browser tests on a build without `--keep-list` and with
  `PLAYGROUND_RECORD_VENDOR=build/vendor_keep.txt`.
- Deployment to GitHub Pages is planned for later (PLAN.md Task 15).
