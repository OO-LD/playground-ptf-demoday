"""Layout gaps of the left column, measured with bounding boxes (SPEC 4)."""

from conftest import CONTEXT_SNIPPET, ORG_INSTANCE, ORG_SCHEMA, PERSON_INSTANCE, PERSON_SCHEMA, SCHEMA_EDITOR, SCHEMA_SNIPPET

TOLERANCE = 4


def box(locator):
    locator.first.wait_for(state="visible")
    return locator.first.bounding_box()


def gap_below(upper, lower) -> float:
    return lower["y"] - (upper["y"] + upper["height"])


def test_gaps_follow_the_height_of_the_insert_schema_reference_button(pg):
    page = pg.page
    button = box(page.get_by_role("button", name="Insert schema reference", exact=True))["height"]
    schema, json_schema, context = (box(pg.card(t)) for t in (PERSON_SCHEMA, SCHEMA_SNIPPET, CONTEXT_SNIPPET))
    # twice the button height between the Person schema and the snippet cards
    assert abs(gap_below(schema, json_schema) - 2 * button) <= TOLERANCE
    # no space between the two snippet cards
    assert abs(gap_below(json_schema, context)) <= 1

    pg.run_steps(4)
    # the same gap between the two Organisation editors as between the two Person editors
    person_gap = gap_below(box(pg.card(PERSON_INSTANCE)), box(pg.card(PERSON_SCHEMA)))
    organisation_gap = gap_below(box(pg.card(ORG_INSTANCE)), box(pg.card(ORG_SCHEMA)))
    assert abs(organisation_gap - person_gap) <= TOLERANCE


def test_node_details_and_schema_editor_share_the_width_one_to_two(pg):
    details, editor = box(pg.card("Node details")), box(pg.card(SCHEMA_EDITOR))
    assert abs(editor["width"] / details["width"] - 2) <= 0.1, (details["width"], editor["width"])


def test_left_and_right_sections_share_the_width_equally(pg):
    # Only the Person column is shown at the start, so the Person instance card spans the left
    # section. The Node details and Schema editor cards together span the right section.
    left = box(pg.card(PERSON_INSTANCE))["width"]
    right = box(pg.card("Node details"))["width"] + box(pg.card(SCHEMA_EDITOR))["width"]
    assert abs(left / right - 1) <= 0.05, (left, right)


def test_splitter_drag_changes_the_split_and_double_click_resets(pg):
    page = pg.page
    handle = page.locator("div[style*='col-resize']").first
    handle.wait_for(state="visible")
    spot = handle.bounding_box()
    # the handle spans the height of the sections, at least the graph section
    graph = box(page.locator("#pl-legend"))
    assert spot["y"] + spot["height"] >= graph["y"], (spot, graph)
    x, y = spot["x"] + spot["width"] / 2, spot["y"] + 20
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 100, y, steps=5)
    page.mouse.move(x + 200, y, steps=5)
    page.mouse.up()
    page.wait_for_timeout(500)
    left, right = box(pg.card(PERSON_INSTANCE))["width"], box(pg.card("Node details"))["width"] + box(pg.card(SCHEMA_EDITOR))["width"]
    assert left > right, (left, right)
    handle.dblclick()
    page.wait_for_timeout(500)
    left, right = box(pg.card(PERSON_INSTANCE))["width"], box(pg.card("Node details"))["width"] + box(pg.card(SCHEMA_EDITOR))["width"]
    assert abs(left / right - 1) <= 0.05, (left, right)
