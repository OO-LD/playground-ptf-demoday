"""Panel widgets for the OO-LD playground."""

from pathlib import Path

import param
from panelini.panels.monacoeditor import MonacoEditor

_HERE = Path(__file__).parent


class DecoratedMonacoEditor(MonacoEditor):
    """MonacoEditor with colored line blocks.

    `decorations` is a list of {"start_line", "end_line", "color"} (1-based, inclusive).
    A user edit that touches a block removes that block. The browser writes the
    remaining blocks back, with line numbers adjusted to the edit.
    """

    _esm = (_HERE / "monacoeditor_decorated.mjs").read_text(encoding="utf-8")
    _importmap = {}

    decorations = param.List(default=[], doc="Colored line blocks.")
