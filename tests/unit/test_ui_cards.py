"""Task 10: editor card and snippet card under CPython (no browser)."""

from oold_playground.core import actions
from oold_playground.core.state import initial_state
from oold_playground.ui.editor_card import EditorCard
from oold_playground.ui.snippet_card import SnippetCard


def make_card(doc_id="person_instance"):
    calls = {"edit": [], "format": [], "toggle": []}
    card = EditorCard(
        doc_id,
        on_edit=lambda *a: calls["edit"].append(a),
        on_format=lambda *a: calls["format"].append(a),
        on_toggle=lambda *a: calls["toggle"].append(a),
    )
    return card, calls


def test_render_sets_editor_values_and_calls_no_callback():
    state = actions.insert_schema_reference(initial_state())
    card, calls = make_card()
    card.render(state)
    assert card.editor.value == state.text("person_instance")
    assert card.editor.decorations == [{"start_line": 1, "end_line": 1, "color": "#1f5fd6"}]
    assert card.card.collapsed is False
    assert "Valid" in card.validation_line.object
    assert calls == {"edit": [], "format": [], "toggle": []}


def test_collapsed_and_visibility_follow_state():
    card, _ = make_card("organisation_schema")
    card.render(initial_state())
    assert card.card.collapsed is True and card.card.visible is False
    card.render(actions.add_second_node(initial_state()))
    assert card.card.collapsed is False and card.card.visible is True


def test_one_edit_calls_callback_once_and_render_of_result_none():
    state = initial_state()
    card, calls = make_card()
    card.render(state)
    card.editor.param.update(value="id: x\nname: Bob\n", decorations=[])
    assert len(calls["edit"]) == 1
    doc_id, text, blocks = calls["edit"][0]
    assert (doc_id, text, blocks) == ("person_instance", "id: x\nname: Bob\n", ())
    new = actions.edit_text(state, doc_id, text, blocks)
    card.render(new)
    assert len(calls["edit"]) == 1
    assert card.editor.value == "id: x\nname: Bob\n"


def test_edit_reports_decorations_as_tuples():
    card, calls = make_card()
    card.render(initial_state())
    card.editor.param.update(
        value="a: 1\n", decorations=[{"start_line": 1, "end_line": 1, "color": "#d00000"}]
    )
    assert calls["edit"][-1][2] == ((1, 1, "#d00000"),)


def test_render_same_state_twice_sets_nothing():
    state = actions.insert_schema_reference(initial_state())
    card, calls = make_card()
    card.render(state)
    seen = []
    card.editor.param.watch(lambda e: seen.append(e.name), ["value", "decorations", "language"])
    card.render(state)
    assert seen == []


def test_format_switch_click_calls_callback_and_render_follows_state():
    state = initial_state()
    card, calls = make_card()
    card.render(state)
    card.format_switch.value = "JSON"
    assert calls["format"] == [("person_instance", "json")]
    new = actions.switch_format(state, "person_instance", "json")
    card.render(new)
    assert card.editor.language == "json"
    assert card.editor.value == new.text("person_instance")
    assert len(calls["format"]) == 1
    # Undo to the old state: switch shows YAML again without a callback
    card.render(state)
    assert card.format_switch.value == "YAML" and len(calls["format"]) == 1


def test_format_switch_disabled_on_syntax_error():
    state = actions.edit_text(initial_state(), "person_instance", "a: [1\n", ())
    card, _ = make_card()
    card.render(state)
    assert card.format_switch.disabled is True
    assert "Syntax error" in card.validation_line.object


def test_toggle_calls_callback_and_render_does_not():
    state = initial_state()
    card, calls = make_card("person_schema")
    card.render(state)
    card.card.collapsed = False
    assert calls["toggle"] == [("person_schema", True)]
    card.render(state)  # state says collapsed
    assert card.card.collapsed is True
    assert len(calls["toggle"]) == 1


def test_schema_error_shown_for_instance():
    state = initial_state()
    for step in (actions.insert_schema_reference, actions.insert_context, actions.insert_json_schema):
        state = step(state)
    state = actions.edit_text(state, "person_instance", "$schema: https://example.org/schema/Person\nid: x\n", ())
    card, _ = make_card()
    card.render(state)
    assert "Schema error" in card.validation_line.object


def test_snippet_card_button_calls_insert_and_disables_on_syntax_error():
    inserted = []
    card = SnippetCard("context", inserted.append)
    card.render(initial_state())
    assert card.card.collapsed is True and card.button.disabled is False
    card.button.clicks += 1
    assert inserted == ["context"]
    broken = actions.edit_text(initial_state(), "person_schema", "a: [1\n", ())
    card.render(broken)
    assert card.button.disabled is True


def test_editor_has_sticky_scroll_disabled():
    card, _ = make_card()
    assert card.editor.options["stickyScroll"] == {"enabled": False}


def test_editor_card_header_uses_document_color():
    """F-04: the header background is the document color, the text color is readable on it."""
    from oold_playground import data
    from oold_playground.ui.style import text_color

    for doc_id in data.DOC_IDS:
        color = data.DOC_COLORS[doc_id]
        card, _ = make_card(doc_id)
        assert card.card.header_background == color
        assert card.card.header_color == text_color(color)


def test_step_badges_of_the_page():
    """F-03: badges 1 to 6, with 4 on "Add a second node", 5 on "Link both" and 6 next to "Add more ..."."""
    import re

    import panel as pn

    from oold_playground.controller import Controller

    view = Controller().view
    numbers = [
        int(re.search(r">(\d+)</span>", pane.object).group(1))
        for pane in view.select(pn.pane.HTML)
        if "border-radius:13px" in str(pane.object)
    ]
    assert sorted(numbers) == [1, 2, 3, 4, 5, 6]


def test_snippet_text_is_in_a_light_box_with_the_block_color():
    for snippet_id, color in (("context", "#d00000"), ("json_schema", "#008000")):
        html = SnippetCard(snippet_id, lambda _: None).card[0].object
        assert f"color:{color}" in html and "background:#f6f8fa" in html


def test_editor_height_follows_the_content_between_6_and_18_lines():
    from oold_playground.ui.editor_card import EDITOR_PADDING, LINE_HEIGHT, editor_height

    assert editor_height("a\nb\n") == 6 * LINE_HEIGHT + EDITOR_PADDING
    assert editor_height("\n".join("x" * 10 for _ in range(10))) == 10 * LINE_HEIGHT + EDITOR_PADDING
    assert editor_height("\n".join("x" * 10 for _ in range(100))) == 18 * LINE_HEIGHT + EDITOR_PADDING


def test_render_sets_the_editor_height_from_the_text():
    card, _ = make_card("organisation_schema")
    card.render(actions.add_second_node(initial_state()))
    assert card.editor.height > 6 * 19 + 10


def test_snippet_card_collapse_follows_state_and_toggle_calls_callback_only_for_the_visitor():
    toggles = []
    card = SnippetCard("context", lambda _: None, lambda i, e: toggles.append((i, e)))
    card.render(initial_state())
    card.card.collapsed = False
    assert toggles == [("context", True)]
    card.render(initial_state())  # state says collapsed
    assert card.card.collapsed is True and len(toggles) == 1
    card.render(initial_state().evolve(expanded_snippets=("context",)))
    assert card.card.collapsed is False and len(toggles) == 1


def test_controller_copy_insert_collapses_card_and_undo_expands_it():
    from oold_playground.controller import Controller

    c = Controller()
    c.on_toggle_snippet("json_schema", True)
    assert c.state.expanded_snippets == ("json_schema",)
    c.on_insert_snippet("json_schema")
    assert c.snippet_cards["json_schema"].card.collapsed is True
    c.undo()
    assert c.snippet_cards["json_schema"].card.collapsed is False


def make_schema_editor():
    calls = []
    card = EditorCard(
        None, lambda *a: calls.append(a), lambda *a: None, lambda *a: None,
        standalone=True, title="Schema editor", header_color="#9aa0a6",
    )
    return card, calls


def test_schema_editor_bind_and_unbind():
    state = actions.insert_schema_reference(initial_state())
    card, calls = make_schema_editor()
    assert card.card.title == "Schema editor" and card.card.visible
    card.bind(None, "No document")
    card.render(state)
    assert card.message.visible and card.message.object == "No document" and card.body.visible is False
    card.bind("person_schema")
    card.render(state)
    assert card.message.visible is False and card.body.visible is True
    assert card.editor.value == state.text("person_schema")
    assert card.validation_line.object
    assert card.card.collapsed is False and card.card.visible is True
    card.bind("organisation_schema")
    card.render(state)
    assert card.editor.value == state.text("organisation_schema")
    assert calls == []


def test_schema_editor_shows_no_blocks_and_reports_none():
    state = actions.insert_json_schema(actions.insert_schema_reference(initial_state()))
    assert state.blocks("person_schema")
    card, calls = make_schema_editor()
    card.bind("person_schema")
    card.render(state)
    assert card.editor.decorations == []
    card.editor.param.update(value="a: 1\n", decorations=[{"start_line": 1, "end_line": 1, "color": "#d00000"}])
    assert calls == [("person_schema", "a: 1\n", ())]


def test_schema_editor_ignores_visible_and_expanded_editors():
    card, _ = make_schema_editor()
    card.bind("organisation_schema")
    card.render(initial_state())  # organisation_schema is not in visible_editors or expanded_editors
    assert card.card.visible is True and card.card.collapsed is False


def test_splitter_ratio_sets_the_flex_of_the_two_sections():
    from oold_playground.ui.layout import DEFAULT_RATIO, Splitter, section_css

    assert Splitter().ratio == DEFAULT_RATIO == 0.5
    assert section_css(0.5) == ":host { flex: 0.5 1 0; min-width: 480px; }"
    assert section_css(1 - 0.7) == ":host { flex: 0.3 1 0; min-width: 480px; }"


def test_snippet_note_is_html_with_links_that_open_in_a_new_tab():
    import panel as pn

    for snippet_id, label, url in (
        ("context", "JSON-LD", "https://json-ld.org/"),
        ("json_schema", "JSON Schema", "https://json-schema.org/"),
    ):
        note = SnippetCard(snippet_id, lambda _: None).card[2]
        assert isinstance(note, pn.pane.HTML)
        assert f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label}</a>' in note.object
