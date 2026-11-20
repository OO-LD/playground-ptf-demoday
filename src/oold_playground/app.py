"""OO-LD playground. Run with `panel serve src/oold_playground/app.py`."""

import sys

import panel as pn

from oold_playground.controller import Controller

pn.extension()

READY_HTML = '<span id="pl-ready" data-state="{}" style="display:none"></span>'

controller = Controller()
ready_marker = pn.pane.HTML(READY_HTML.format("loading"), height=0, margin=0)


def _mark_ready() -> None:
    ready_marker.object = READY_HTML.format("ready")


# Only the browser (Pyodide) marks the page as ready. `panel convert` executes this file once in
# CPython to pre-render the page, and onload callbacks would run at once there and bake "ready"
# into the pre-rendered HTML.
if sys.platform == "emscripten":
    pn.state.onload(_mark_ready)
controller.view.servable(title="OO-LD playground")
ready_marker.servable()
