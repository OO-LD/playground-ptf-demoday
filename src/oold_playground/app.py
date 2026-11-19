"""OO-LD playground. Run with `panel serve src/oold_playground/app.py`."""

import panel as pn

from oold_playground.controller import Controller

pn.extension()

controller = Controller()
controller.view.servable(title="OO-LD playground")
