"""Graph pane: the panelini VisNetwork component with a playground-owned side panel.

The side panel has a detail form for the clicked node (text fields and one select for each link
property), the "Schema editor" card for a clicked schema node and a message line.
Every graph action is reported as a list of graph edits (see core/graph_model.py) to
`on_edits(edits)`. The controller applies them and renders the new state, so this class never
changes the graph itself except through `render(state)`.
"""

import html
import json

import panel as pn
from panelini.panels.visnetwork import VisNetwork

from .. import data
from ..core import documents, graph_model
from ..core.state import PlaygroundState
from .editor_card import EditorCard
from .style import text_color

GRAPH_HEIGHT = 600
OPTIONS = {
    "manipulation": {"enabled": False},
    "nodes": {"shape": "box", "margin": 14, "font": {"size": 22}, "borderWidth": 2},
    "edges": {
        "font": {"size": 18, "align": "top", "strokeWidth": 4, "strokeColor": "#ffffff"},
        # "curvedCW" needs no physics. The default type "dynamic" places an invisible support point
        # with physics, so without physics its curve and label sit in a wrong place. Two edges in
        # opposite directions between the same nodes curve to different sides.
        "smooth": {"type": "curvedCW", "roundness": 0.2},
        "width": 2,
        "arrows": {"to": {"scaleFactor": 1.2}},
    },
    "physics": {"enabled": False},
    "layout": {"randomSeed": 1},
}

# Fixed layout (no physics). Rows from top to bottom: Employees; Employee schema and example
# Organisations; Person schema and Organisation schema; Persons and the main Organisation.
# The Person group is on the left, the Organisation group on the right. A node that the visitor
# drags keeps the position where it was dropped (GraphPane._dragged).
ROW_HEIGHT = 260
NODE_SPACING = 280
GROUP_GAP = 200


def _group(node: dict) -> str:
    return "person" if node["doc_id"].startswith("person") else "organisation"


def _row(nodes: list[dict], center: int, y: int, positions: dict) -> None:
    """Place the nodes in one row, centered at x = center."""
    left = center - (len(nodes) - 1) * NODE_SPACING // 2
    for i, node in enumerate(nodes):
        positions[node["id"]] = (left + i * NODE_SPACING, y)


def layout_positions(nodes: list[dict]) -> dict[str, tuple[int, int]]:
    """Fixed x and y for each node id. The same nodes always get the same positions."""
    from oold_playground import data

    instances = [n for n in nodes if n["kind"] != "schema"]
    employees = [n for n in instances if n.get("schema") == data.EMPLOYEE_SCHEMA_IRI]
    persons = [n for n in instances if _group(n) == "person" and n not in employees]
    organisations = [n for n in instances if _group(n) == "organisation"]
    # Main instances first, then examples, so the main Person is next to the Organisations.
    persons = sorted(persons, key=lambda n: n["kind"] == "example", reverse=True)
    main_organisations = [n for n in organisations if n["kind"] != "example"]
    example_organisations = [n for n in organisations if n["kind"] == "example"]
    positions = {}
    person_width = max(len(persons), 1) * NODE_SPACING
    for i, node in enumerate(persons):
        positions[node["id"]] = (i * NODE_SPACING - person_width + NODE_SPACING // 2, ROW_HEIGHT)
    person_x = -person_width // 2
    organisation_x = GROUP_GAP + NODE_SPACING // 2
    # The main Organisation below its schema, example Organisations in the row above the schema,
    # starting at the same x (mirrored at the schema row), then to the right.
    for i, node in enumerate(main_organisations):
        positions[node["id"]] = (organisation_x + i * NODE_SPACING, ROW_HEIGHT)
    for i, node in enumerate(example_organisations):
        positions[node["id"]] = (organisation_x + i * NODE_SPACING, -ROW_HEIGHT)
    # Employees in the row above the Employee schema, which is above the Person schema.
    _row(sorted(employees, key=lambda n: n["id"]), person_x, -2 * ROW_HEIGHT, positions)
    schema_positions = {
        data.PERSON_SCHEMA_IRI: (person_x, 0),
        data.EMPLOYEE_SCHEMA_IRI: (person_x, -ROW_HEIGHT),
        data.ORGANISATION_SCHEMA_IRI: (organisation_x, 0),
    }
    for node in nodes:
        if node["kind"] == "schema":
            default = (person_x if _group(node) == "person" else organisation_x, 0)
            positions[node["id"]] = schema_positions.get(node["id"], default)
    return positions


# The panelini component never fits the view after a change of nodes or edges. This patch of its
# JavaScript fits the view once, without animation, after each change.
_FIT = "r.network && r.network.fit({maxZoomLevel: 1.5})"
_PATCHES = (
    ('r.setNodes(t.get("nodes"))', f'r.setNodes(t.get("nodes")), {_FIT}'),
    ('r.setEdges(t.get("edges"))', f'r.setEdges(t.get("edges")), {_FIT}'),
)


def _patched_esm(esm: str) -> str:
    for old, new in _PATCHES:
        if esm.count(old) != 1:
            raise RuntimeError(f"VisNetwork JavaScript changed, cannot add the fit patch: {old}")
        esm = esm.replace(old, new)
    return esm


class FitVisNetwork(VisNetwork):
    """VisNetwork that fits the view after each change of nodes or edges."""

    _esm = _patched_esm(VisNetwork._esm)
NAME_KEY = "schema:name"
_UNSET = object()  # no detail rendered yet, so that the first render shows the hint


def summary_text(nodes: int, edges: int) -> str:
    """The summary line of the graph with singular and plural."""
    return f"Graph: {nodes} node{'' if nodes == 1 else 's'}, {edges} edge{'' if edges == 1 else 's'}"


LEGEND_DOCUMENTS = (
    ("Person instance", "person_instance"),
    ("Person schema", "person_schema"),
    ("Organisation instance", "organisation_instance"),
    ("Organisation schema", "organisation_schema"),
    ("Employee schema", "employee_schema"),
)


def _legend_doc_ids(nodes: list[dict]) -> set[str]:
    """Legend document ids of the kinds of nodes in the graph."""
    present = set()
    for node in nodes:
        if node["kind"] == "schema":
            present.add(node["doc_id"])
        else:
            present.add(f"{_group(node)}_instance")
    return present


def legend_html(nodes: list[dict], edges: list[dict]) -> str:
    """Small legend: the document colors and edge types that occur in the graph."""
    present = _legend_doc_ids(nodes)
    swatches = "".join(
        f'<span style="margin-right:14px;white-space:nowrap"><span style="display:inline-block;width:12px;'
        f"height:12px;border-radius:2px;vertical-align:-1px;margin-right:4px;background:{data.DOC_COLORS[doc_id]}"
        f'"></span>{title}</span>'
        for title, doc_id in LEGEND_DOCUMENTS
        if doc_id in present
    )
    kinds = {edge["kind"] for edge in edges}
    edge_entries = ""
    if "has_schema" in kinds:
        edge_entries += (
            '<span style="margin-right:14px;white-space:nowrap">'
            '<span style="display:inline-block;width:24px;border-top:2px dashed #555;vertical-align:3px;'
            'margin-right:4px"></span>HasSchema (instance to its schema)</span>'
        )
    if "property" in kinds:
        edge_entries += (
            '<span style="white-space:nowrap">'
            '<span style="display:inline-block;width:24px;border-top:2px solid #555;vertical-align:3px;'
            'margin-right:4px"></span>Property link, for example schema:worksFor</span>'
        )
    return (
        '<div id="pl-legend" style="font:13px sans-serif;line-height:1.6;color:#333">'
        f"<div>{swatches}</div><div>{edge_entries}</div></div>"
    )


def graph_data_html(nodes: list[dict], edges: list[dict]) -> str:
    """Hidden element with the graph content as JSON, a hook for the E2E tests (the canvas does not
    expose it)."""
    graph = {
        "nodes": [{k: n[k] for k in ("id", "label", "kind", "color")} for n in nodes],
        "edges": [{k: e[k] for k in ("from", "to", "label", "kind")} for e in edges],
    }
    payload = html.escape(json.dumps(graph, sort_keys=True), quote=True)
    return f'<div id="pl-graph-data" style="display:none" data-graph="{payload}"></div>'


def vis_node(node: dict) -> dict:
    return {**node, "font": {"color": text_color(node["color"])}}


def vis_edge(edge: dict) -> dict:
    if edge["kind"] == "has_schema":
        return {**edge, "dashes": True}
    # Instances share one row, so a straight link would cross the nodes between its ends.
    return {**edge, "smooth": {"type": "curvedCW", "roundness": 0.3}}


NONE_OPTION = "(none)"
SCHEMA_NODE_TEXT = "Schema nodes can be edited in the schema editor on the right."
INSTANCE_NODE_TEXT = "Instance nodes can only be edited through the form editor to the left."
NO_SELECTION_TEXT = "Select a node in the graph."


def property_label(state: PlaygroundState, doc, key: str) -> str:
    """Label of a document key in the node details: the `title` of the property in the schema of
    the document, or the key itself when there is none."""
    try:
        schema = graph_model.schema_for(state, doc)
        title = schema["properties"][key]["title"]
    except (AttributeError, KeyError, TypeError):
        return key
    return title if isinstance(title, str) and title else key


def convert_like(original, text: str):
    """Text from a form field as the type of the original value, or the text when it does not fit."""
    try:
        if isinstance(original, bool):
            return {"true": True, "false": False}[text.strip().lower()]
        if isinstance(original, int):
            return int(text)
        if isinstance(original, float):
            return float(text)
    except (KeyError, ValueError):
        pass
    return text


def _unique_labels(nodes: list[dict]) -> dict[str, object]:
    """Select options label -> node. Duplicate labels get the document id appended."""
    labels = [n["label"] for n in nodes]
    return {
        (n["label"] if labels.count(n["label"]) == 1 else f"{n['label']} ({n['doc_id']})"): n for n in nodes
    }


class GraphPane:
    def __init__(self, on_edits, schema_editor: EditorCard):
        self._on_edits = on_edits
        self.schema_editor = schema_editor
        self._state: PlaygroundState | None = None
        self._nodes: list[dict] = []
        self._edges: list[dict] = []
        self._selected: str | None = None
        # node id -> position where the visitor dropped it; kept across renders until Reset
        self._dragged: dict[str, tuple[int, int]] = {}
        self._positions: dict[str, tuple[int, int]] = {}
        self._drag_start: tuple | None = None
        self._detail_signature = _UNSET
        self._fields: dict[str, tuple[pn.widgets.TextInput, object]] = {}
        self._links: dict[str, tuple[pn.widgets.Select, str | None]] = {}

        self.network = FitVisNetwork(
            nodes=[],
            edges=[],
            options=OPTIONS,
            network_event_callback=self.on_network_event,
            context_menu_callback=self.on_context_menu,
            height=GRAPH_HEIGHT,
            sizing_mode="stretch_width",
        )
        self.summary = pn.pane.Markdown(summary_text(0, 0), margin=(0, 10))
        self.message = pn.pane.Markdown("", margin=(0, 10))
        self.legend = pn.pane.HTML(legend_html([], []), margin=(0, 10, 5, 10), sizing_mode="stretch_width")
        self.graph_data = pn.pane.HTML(graph_data_html([], []), height=0, margin=0)
        self.detail = pn.Column(sizing_mode="stretch_width", margin=0)
        # Node details and Schema editor share the width 1:2 (flex factors of the two cards).
        self.schema_editor.view.styles = {**self.schema_editor.view.styles, "flex": "2 1 0"}
        self.forms = pn.Row(
            pn.Card(self.detail, title="Node details", sizing_mode="stretch_width", margin=(5, 5), styles={"flex": "1 1 0"}),
            self.schema_editor.view,
            sizing_mode="stretch_width",
            margin=0,
        )
        self.view = pn.Column(
            self.summary, self.message, self.network, self.legend, self.forms, self.graph_data, sizing_mode="stretch_width", margin=0
        )

    # events from the graph

    def on_network_event(self, name: str, params: dict) -> None:
        if name in ("dragStart", "dragEnd"):
            self._on_drag(name, params)
            return
        if name != "click":
            return
        nodes = params.get("nodes") or []
        self._selected = nodes[0] if nodes else None
        if self._state is not None:
            self._render_detail(self._state)

    def _on_drag(self, name: str, params: dict) -> None:
        """Remember where dragged nodes were dropped: start position plus the pointer movement."""
        nodes = params.get("nodes") or []
        pointer = (params.get("pointer") or {}).get("canvas") or {}
        if not nodes or "x" not in pointer or "y" not in pointer:
            self._drag_start = None
            return
        if name == "dragStart":
            self._drag_start = (pointer["x"], pointer["y"], tuple(nodes))
            return
        if self._drag_start is None or self._drag_start[2] != tuple(nodes):
            return
        dx, dy = pointer["x"] - self._drag_start[0], pointer["y"] - self._drag_start[1]
        for node_id in nodes:
            if node_id in self._positions:
                x, y = self._positions[node_id]
                self._positions[node_id] = self._dragged[node_id] = (round(x + dx), round(y + dy))
        self._drag_start = None

    def on_context_menu(self, element_type: str, element_id: str, action_id: str) -> None:
        if action_id != "delete":
            return
        if element_type == "node":
            node = next((n for n in self._nodes if n["id"] == element_id), None)
            if node is not None and node["kind"] == "example":
                self._on_edits([{"type": "delete_example", "doc_id": node["doc_id"]}])
        elif element_type == "edge":
            edge = next((e for e in self._edges if e["id"] == element_id), None)
            source = next((n for n in self._nodes if edge and n["id"] == edge["from"]), None)
            if edge is not None and edge.get("kind") == "property" and source is not None:
                self._on_edits(
                    [{"type": "delete_link", "source_doc_id": source["doc_id"], "property_key": edge["property"]}]
                )

    def set_height(self, height: int) -> None:
        if self.network.height != height:
            self.network.height = height

    def clear_selection(self) -> None:
        """Forget the clicked node and the dragged positions (used by Reset)."""
        self._selected = None
        self._dragged = {}

    # forms

    def _apply_clicked(self, event=None) -> None:
        state, node = self._state, self._selected_node()
        if state is None or node is None:
            return
        edits = []
        for key, (select, original) in self._links.items():
            if select.value == original:
                continue
            if select.value is None:
                edits.append({"type": "delete_link", "source_doc_id": node["doc_id"], "property_key": key})
            else:
                edits.append({"type": "set_value", "doc_id": node["doc_id"], "key": key, "value": select.value})
        for compact, (field, original) in self._fields.items():
            if field.value == str(original):
                continue
            if compact == NAME_KEY:
                edits.append({"type": "rename", "doc_id": node["doc_id"], "name": field.value})
                continue
            key = node["detail_keys"].get(compact)
            if key is not None:
                edits.append(
                    {
                        "type": "set_value",
                        "doc_id": node["doc_id"],
                        "key": key,
                        "value": convert_like(original, field.value),
                    }
                )
        if edits:
            self._on_edits(edits)

    def _selected_node(self) -> dict | None:
        return next((n for n in self._nodes if n["id"] == self._selected), None)

    # rendering

    def _link_specs(self, state: PlaygroundState, doc: dict) -> list[tuple[str, str, str | None, frozenset | None]]:
        """(key, label, current value, allowed schema IRIs or None) for each link property of the schema context of the document.
        A key with a value that is not the id of an entity stays a text field. So does a term whose
        property has a `format` keyword in the schema: it holds a literal IRI (a mailto IRI, for
        example), not the id of an entity. The allowed schema IRIs come from `x-oold-range` of the
        property (None means no restriction)."""
        context = graph_model.context_of(state, doc)
        schema = graph_model.schema_for(state, doc)
        properties = schema.get("properties") if schema else None
        properties = properties if isinstance(properties, dict) else {}
        entities = {n["id"] for n in self._nodes if n["kind"] in graph_model.ROOT_NODE_KINDS}
        specs = []
        for key in context:
            value = doc.get(key)
            prop = properties.get(key)
            if isinstance(prop, dict) and "format" in prop:
                continue
            if graph_model.is_link_term(context, key) and (value is None or value in entities):
                allowed = graph_model.allowed_schema_iris(prop)
                specs.append((key, property_label(state, doc, key), value, frozenset(allowed) if allowed else None))
        return specs

    def _bind_schema_editor(self, state: PlaygroundState, node: dict | None) -> None:
        if node is not None and node["kind"] == "schema":
            self.schema_editor.bind(node["doc_id"])
        else:
            self.schema_editor.bind(None, INSTANCE_NODE_TEXT if node is not None else NO_SELECTION_TEXT)
        self.schema_editor.render(state)

    def _render_detail(self, state: PlaygroundState) -> None:
        node = self._selected_node()
        if node is None:
            self._selected = None
        self._bind_schema_editor(state, node)
        labels, links = {}, []
        if node is not None and node["kind"] != "schema":
            try:
                doc = documents.parse(state.text(node["doc_id"]), state.fmt(node["doc_id"]))
            except documents.DocumentError:
                doc = {}
            doc = doc if isinstance(doc, dict) else {}
            labels = {c: property_label(state, doc, node["detail_keys"].get(c, c)) for c in node["details"]}
            links = self._link_specs(state, doc)
        others = [n for n in self._nodes if n["kind"] in graph_model.ROOT_NODE_KINDS and n is not node]
        link_options = {}
        for key, _label, value, allowed in links:
            candidates = [n for n in others if allowed is None or n.get("schema") in allowed or n["id"] == value]
            link_options[key] = {NONE_OPTION: None, **{lb: n["id"] for lb, n in _unique_labels(candidates).items()}}
        signature = (
            (
                node["id"],
                node["label"],
                tuple(node["details"].items()),
                tuple(labels.items()),
                tuple(links),
                tuple((k, tuple(o.items())) for k, o in link_options.items()),
            )
            if node
            else None
        )
        if signature == self._detail_signature:
            return
        self._detail_signature = signature
        self._fields, self._links = {}, {}
        if node is None:
            self.detail[:] = [pn.pane.Markdown("Click a node to show its details.", margin=(0, 10))]
            return
        if node["kind"] == "schema":
            self.detail[:] = [
                pn.pane.Markdown(f"**{node['label']}** (schema)", margin=(0, 10)),
                pn.pane.Markdown(SCHEMA_NODE_TEXT, margin=(0, 10)),
            ]
            return
        body = [pn.pane.Markdown(f"**{node['label']}** ({node['kind']})", margin=(0, 10))]
        for compact, value in node["details"].items():
            field = pn.widgets.TextInput(name=labels[compact], value=str(value), sizing_mode="stretch_width")
            self._fields[compact] = (field, value)
            body.append(field)
        for key, label, value, _allowed in links:
            options = link_options[key]
            select = pn.widgets.Select(
                name=label, options=options, value=value if value in options.values() else None, sizing_mode="stretch_width"
            )
            self._links[key] = (select, select.value)
            body.append(select)
        apply_button = pn.widgets.Button(name="Apply", button_type="primary")
        apply_button.on_click(self._apply_clicked)
        body.append(apply_button)
        self.detail[:] = body

    def render(self, state: PlaygroundState) -> None:
        self._state = state
        nodes, edges = graph_model.build(state)
        self._nodes, self._edges = nodes, edges
        positions = layout_positions(nodes)
        positions.update({i: xy for i, xy in self._dragged.items() if i in positions})
        self._positions = positions
        vis_nodes = [{**vis_node(n), "x": positions[n["id"]][0], "y": positions[n["id"]][1]} for n in nodes]
        if self.network.nodes != vis_nodes:
            self.network.nodes = vis_nodes
        vis_edges = [vis_edge(e) for e in edges]
        if self.network.edges != vis_edges:
            self.network.edges = vis_edges
        self.summary.object = summary_text(len(nodes), len(edges))
        self.graph_data.object = graph_data_html(nodes, edges)
        legend = legend_html(nodes, edges)
        if self.legend.object != legend:
            self.legend.object = legend
        self.message.object = f"⚠️ {state.graph_message}" if state.graph_message else ""
        self._render_detail(state)
