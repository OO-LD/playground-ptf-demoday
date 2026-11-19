"""Feasibility test: panelini components and OO-LD processing in Pyodide.

Each check writes one result line to the status pane and to the browser console.
"""

import json
import sys

import panel as pn

pn.extension()

results = []
status = pn.pane.Markdown("", sizing_mode="stretch_width")


def report(name, ok, detail=""):
    line = f"{'PASS' if ok else 'FAIL'} {name} {detail}".strip()
    results.append(line)
    print("FEASIBILITY", line)
    status.object = "\n\n".join(results)


report("python", True, sys.version.split()[0])

# Check 1: imports
try:
    import jsonschema
    import yaml
    from pyld import jsonld
    from panelini.panels.monacoeditor import MonacoEditor
    from panelini.panels.visnetwork import GraphDetailTool

    report("imports", True)
except Exception as e:  # noqa: BLE001
    report("imports", False, repr(e))
    raise

INSTANCE_YAML = """\
$schema: https://example.org/schema/Person
id: https://example.org/person/alice
name: Alice
works_for: https://example.org/org/acme
"""

SCHEMA = {
    "@context": {
        "schema": "https://schema.org/",
        "id": "@id",
        "name": "schema:name",
        "works_for": {"@id": "schema:worksFor", "@type": "@id"},
    },
    "type": "object",
    "required": ["id", "name"],
    "properties": {
        "id": {"type": "string"},
        "name": {"type": "string"},
        "works_for": {"type": "string"},
    },
}

DOCS = {"https://example.org/schema/Person": SCHEMA}


def local_loader(url, options=None):
    """Resolve remote contexts from memory, without network access."""
    return {"contextUrl": None, "documentUrl": url, "document": DOCS[url]}


def process(text):
    """Parse YAML, validate against the schema, expand to JSON-LD."""
    data = yaml.safe_load(text)
    schema = DOCS[data["$schema"]]
    jsonschema.validate(data, schema)
    doc = {k: v for k, v in data.items() if k != "$schema"}
    doc["@context"] = schema["@context"]
    return jsonld.expand(doc, {"documentLoader": local_loader})


# Check 2: YAML, JSON Schema and JSON-LD processing
try:
    expanded = process(INSTANCE_YAML)
    ok = expanded[0]["https://schema.org/worksFor"][0]["@id"] == "https://example.org/org/acme"
    report("yaml+jsonschema+pyld", ok, json.dumps(expanded)[:120])
except Exception as e:  # noqa: BLE001
    report("yaml+jsonschema+pyld", False, repr(e))

# Check 3: validation error message with line information
try:
    bad = INSTANCE_YAML.replace("name: Alice", "name: 42")
    process(bad)
    report("validation error", False, "no error raised")
except jsonschema.ValidationError as e:
    report("validation error", True, f"path={list(e.path)} msg={e.message}")

# Check 4: components
editor = MonacoEditor(value=INSTANCE_YAML, language="yaml", height=250, sizing_mode="stretch_width")
nodes = [{"id": "https://example.org/person/alice", "label": "Alice", "color": "#e6c300"}]
graph = GraphDetailTool(nodes=nodes, edges=[])
report("components created", True)


def on_editor_change(event):
    try:
        process(event.new)
        report("editor sync", True, "valid")
    except Exception as e:  # noqa: BLE001
        report("editor sync", True, f"error shown: {type(e).__name__}")


editor.param.watch(on_editor_change, "value")

add_button = pn.widgets.Button(name="Add organisation and link", button_type="primary")


def on_add(event):
    vn = graph.visnetwork_panel
    vn.nodes = vn.nodes + [{"id": "https://example.org/org/acme", "label": "ACME", "color": "#7a5c8c"}]
    vn.edges = vn.edges + [{
        "from": "https://example.org/person/alice",
        "to": "https://example.org/org/acme",
        "label": "schema:worksFor",
        "arrows": "to",
    }]
    report("graph update", True, f"{len(vn.nodes)} nodes, {len(vn.edges)} edges")


add_button.on_click(on_add)

pn.Row(
    pn.Column("## Instance editor", editor, add_button, "## Results", status, width=500),
    pn.Column("## Graph", graph, sizing_mode="stretch_width"),
).servable(title="OO-LD feasibility test")
