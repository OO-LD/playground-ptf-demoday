# Pyodide Feasibility Test: Results

Date: 2026-11-19. Test page: [app.py](app.py).

## Setup

- panelini 1.3.1, Panel 1.10.0, Bokeh 3.10.2
- Converted with `panel convert app.py --to pyodide-worker --out build --requirements panelini pyyaml jsonschema pyld`
- Served with `python -m http.server`, opened in Chromium via Playwright
- Pyodide 314.0.7 (Python 3.14.2), loaded from the jsDelivr CDN

## Results

| Check | Result | Evidence |
|---|---|---|
| Imports of panelini, pyyaml, jsonschema, pyld in Pyodide | ✅ | Console `FEASIBILITY PASS imports` |
| YAML parsing, JSON Schema validation, JSON-LD expansion with an in-memory remote context loader | ✅ | `schema:worksFor` expanded to `https://schema.org/worksFor` |
| Validation error with path and message | ✅ | `path=['name'] msg=42 is not of type 'string'` |
| MonacoEditor (YAML) and GraphDetailTool render | ✅ | [screenshot-1-loaded.png](screenshot-1-loaded.png) |
| Button adds a node and a labelled edge to the graph | ✅ | [screenshot-2-interaction.png](screenshot-2-interaction.png) |
| Keyboard edit in Monaco reaches the Python callback | ✅ | Console `FEASIBILITY PASS editor sync valid` |

Load time: about 20 seconds until the Python code ran (first load, no browser cache).

## Findings

- `panelini` core needs only `panel` and `param`. It is a pure Python wheel.
- The vis-network and Monaco JavaScript bundles ship inside the panelini wheel. They need no CDN.
- Pyodide also installed pandas, numpy, lxml and Pillow, because Panel and pyld depend on them. This
  increases the download size and the load time.
- The browser console shows one error from Panel: `Uncaught (in promise) TypeError: e is not a
  function` (panel.min.js). I did not investigate it. No visible effect in this test.

## Not tested

- **Offline operation.** The page loads Pyodide, Bokeh and Panel from CDNs (`cdn.jsdelivr.net`,
  `cdn.bokeh.org`, `cdn.holoviz.org`). A local bundle is still needed for the first iteration.
- **Colored text markers.** The Monaco bundle contains the decoration API
  (`createDecorationsCollection`), but the panelini `MonacoEditor` Python class does not expose it.
  The colored snippet blocks need an extension of the editor component. Not yet tried.
- GitHub Pages hosting. Expected to work, because the build is static files only.

## Conclusion

The technical base (panelini in Pyodide) works for the core functions. Two open items remain before
the spec is final: the offline bundle and the colored text markers in Monaco.
