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

# Installed package list, used to build the offline bundle
if sys.platform == "emscripten":
    import micropip

    pkgs = {name: [p.version, p.source] for name, p in micropip.list().items()}
    print("FEASIBILITY PACKAGES", json.dumps(pkgs))

# Check 1: imports
try:
    import jsonschema
    import yaml
    from pyld import jsonld
    from panelini.panels.visnetwork import GraphDetailTool
    from playground_widgets import DecoratedMonacoEditor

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
editor = DecoratedMonacoEditor(value=INSTANCE_YAML, language="yaml", height=250, sizing_mode="stretch_width")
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

# Check 5: colored snippet blocks
SNIPPETS = {
    "context": ("#d00000", "# JSON-LD context snippet\nknows: https://example.org/person/bob\n"),
    "schema": ("#008000", "# JSON Schema snippet\nage: 42\n"),
}


def insert_snippet(kind):
    color, text = SNIPPETS[kind]
    base = editor.value if editor.value.endswith("\n") else editor.value + "\n"
    start = base.count("\n") + 1
    end = start + text.count("\n") - 1
    editor.param.update(
        value=base + text,
        decorations=editor.decorations + [{"start_line": start, "end_line": end, "color": color}],
    )


def on_decorations(event):
    report("decorations", True, json.dumps(event.new))


editor.param.watch(on_decorations, "decorations")

context_button = pn.widgets.Button(name="Insert context snippet", button_type="danger")
context_button.on_click(lambda e: insert_snippet("context"))
schema_button = pn.widgets.Button(name="Insert schema snippet", button_type="success")
schema_button.on_click(lambda e: insert_snippet("schema"))

pn.Row(
    pn.Column(
        "## Instance editor", editor, pn.Row(add_button, context_button, schema_button),
        "## Results", status, width=600,
    ),
    pn.Column("## Graph", graph, sizing_mode="stretch_width"),
).servable(title="OO-LD feasibility test")
