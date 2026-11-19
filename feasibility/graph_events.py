"""Spike (PLAN.md Task 0): which events does the GraphDetailTool send for graph edits?

Every event and every change of `nodes`/`edges` from the browser is logged with the prefix SPIKE.
The checkbox "Reject changes" makes Python set the previous lists back after each change.
"""

import json

import panel as pn
from panelini.panels.visnetwork import GraphDetailTool

pn.extension()

NODES = [
    {"id": "alice", "label": "Alice", "color": "#e6c300"},
    {"id": "acme", "label": "ACME", "color": "#7a5c8c", "callback_name_dict": {"delete": "Delete", "rename": "Rename"}},
    {"id": "schema", "label": "Person schema", "color": "#1f5fd6"},
]
EDGES = [{"id": "e1", "from": "alice", "to": "schema", "label": "HasSchema", "arrows": "to", "callback_name_dict": {"delete": "Delete link"}}]

log = pn.pane.Markdown("", sizing_mode="stretch_width")
lines = []
reject = pn.widgets.Checkbox(name="Reject changes")
accepted = {"nodes": list(NODES), "edges": list(EDGES)}
resetting = {"on": False}


def out(text):
    print("SPIKE", text)
    lines.append(text)
    log.object = "\n\n".join(lines[-15:])


def on_event(name, params):
    if name in ("hoverNode", "hoverEdge", "zoom", "dragStart"):
        return
    out(f"event {name} {json.dumps(params, default=str)[:300]}")


def on_created(kind):
    return lambda data: out(f"{kind} {json.dumps(data, default=str)[:300]}")


tool = GraphDetailTool(nodes=list(NODES), edges=list(EDGES))
vn = tool.visnetwork_panel
vn._network_event_callback = lambda n, p: (on_event(n, p), tool.network_event_callback(n, p))
vn._node_created_callback = on_created("nodeCreated")
vn._edge_created_callback = on_created("edgeCreated")
vn._context_menu_callback = lambda t, i, a: out(f"contextmenu {t} {i} {a}")


def on_list(event):
    if resetting["on"]:
        return
    out(f"param {event.name}: {len(event.old)} -> {len(event.new)} {json.dumps(event.new, default=str)[:300]}")
    if reject.value:
        resetting["on"] = True
        vn.nodes = list(accepted["nodes"])
        vn.edges = list(accepted["edges"])
        resetting["on"] = False
        out("rejected, lists set back")
    else:
        accepted[event.name] = list(event.new)


vn.param.watch(on_list, ["nodes", "edges"])

pn.Row(
    pn.Column(tool, sizing_mode="stretch_both", min_height=600),
    pn.Column("## Spike log", reject, log, width=450),
).servable(title="Graph events spike")
