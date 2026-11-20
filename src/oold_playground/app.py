"""OO-LD playground. Run with `panel serve src/oold_playground/app.py`."""

import panel as pn

from oold_playground.controller import Controller

pn.extension()

READY_HTML = '<span id="pl-ready" data-state="{}" style="display:none"></span>'

controller = Controller()
ready_marker = pn.pane.HTML(READY_HTML.format("loading"), height=0, margin=0)


def _mark_ready() -> None:
    ready_marker.object = READY_HTML.format("ready")


pn.state.onload(_mark_ready)
controller.view.servable(title="OO-LD playground")
ready_marker.servable()
