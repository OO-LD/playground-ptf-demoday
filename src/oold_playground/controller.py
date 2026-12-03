"""Controller: holds the state and the history and connects every UI callback to the core actions.

One code path for all actions: compute the new state with a core action. If it equals the old
state, do nothing (a repeated step button). Otherwise push the old state to the history and
render. A rejected graph edit sets the message in the state but does not enter the history.
"""

from . import data
from .core import actions, graph_model, snippets
from .core.history import History
from .core.state import PlaygroundState, initial_state
from .ui.editor_card import SCHEMA_EDITOR_COLOR, SCHEMA_EDITOR_TITLE, EditorCard
from .ui.graph_pane import GraphPane
from .ui.layout import Page
from .ui.snippet_card import SnippetCard


class Controller:
    def __init__(self):
        self.state: PlaygroundState = initial_state()
        self.history = History()
        self.editor_cards = {
            doc_id: EditorCard(doc_id, self.on_edit, self.on_format, self.on_toggle) for doc_id in data.DOC_IDS
        }
        self.snippet_cards = {
            snippet_id: SnippetCard(snippet_id, self.on_insert_snippet, self.on_toggle_snippet) for snippet_id in ("context", "json_schema")
        }
        self.schema_editor = EditorCard(
            None,
            self.on_schema_edit,
            self.on_format,
            self.on_toggle,
            standalone=True,
            title=SCHEMA_EDITOR_TITLE,
            header_color=SCHEMA_EDITOR_COLOR,
        )
        self.graph = GraphPane(self.on_graph_edits, self.schema_editor)
        self.page = Page(
            self.editor_cards,
            self.snippet_cards,
            self.graph,
            on_schema_reference=lambda: self.apply(actions.insert_schema_reference),
            on_second_node=lambda: self.apply(actions.add_second_node),
            on_link_both=lambda: self.apply(actions.link_both),
            on_undo=self.undo,
            on_reset=self.reset,
            on_add_example=lambda kind: self.apply(actions.add_example, kind),
        )
        self.view = self.page.view
        self.render()

    # state changes

    def _commit(self, new: PlaygroundState) -> None:
        new = actions.with_age_fixed(new)
        if new == self.state:
            return
        self.history.push(self.state)
        self.state = new
        self.render()

    def apply(self, action, *args) -> None:
        self._commit(action(self.state, *args))

    def on_insert_snippet(self, snippet_id: str) -> None:
        self.apply(actions.insert_snippet, snippet_id)

    def on_edit(self, doc_id: str, text: str, decorations) -> None:
        self.apply(actions.edit_text, doc_id, text, decorations)

    def on_schema_edit(self, doc_id: str, text: str, decorations) -> None:
        """Edit from the schema editor: it has no color blocks, so the blocks of the document are
        kept and moved to their lines in the new text."""
        blocks = snippets.remap_blocks(self.state.text(doc_id), text, self.state.blocks(doc_id))
        self.apply(actions.edit_text, doc_id, text, blocks)

    def on_format(self, doc_id: str, fmt: str) -> None:
        self.apply(actions.switch_format, doc_id, fmt)

    def on_toggle(self, doc_id: str, expanded: bool) -> None:
        """Expanding or collapsing a card is not a change for Undo."""
        current = self.state.expanded_editors
        new = current + (doc_id,) if expanded and doc_id not in current else current
        if not expanded:
            new = tuple(i for i in current if i != doc_id)
        if new != current:
            self.state = self.state.evolve(expanded_editors=new)

    def on_toggle_snippet(self, snippet_id: str, expanded: bool) -> None:
        """Expanding or collapsing a snippet card is not a change for Undo."""
        current = self.state.expanded_snippets
        new = tuple(i for i in current if i != snippet_id)
        if expanded:
            new += (snippet_id,)
        if set(new) != set(current):
            self.state = self.state.evolve(expanded_snippets=new)

    def on_graph_edits(self, edits: list[dict]) -> None:
        """Apply the edits one after another. One history entry for all, none when one is rejected."""
        new = self.state
        for edit in edits:
            new, error = graph_model.apply_graph_edit(new, edit)
            if error:
                self.state = self.state.evolve(graph_message=error)
                self.render()
                return
        self._commit(new)

    def undo(self) -> None:
        if not self.history.can_undo:
            return
        self.state = self.history.undo().evolve(graph_message=None)
        self.render()

    def reset(self) -> None:
        self.state = initial_state()
        self.history.clear()
        self.graph.clear_selection()
        self.render()

    def render(self) -> None:
        for card in self.editor_cards.values():
            card.render(self.state)
        self.schema_editor.render(self.state)
        for card in self.snippet_cards.values():
            card.render(self.state)
        self.graph.render(self.state)
        self.page.render(self.state, self.history.can_undo)
