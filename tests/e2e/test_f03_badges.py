"""F-03: the step numbers 1 to 4 sit next to their controls."""

from conftest import CONTEXT_SNIPPET, SCHEMA_SNIPPET


def box(locator):
    locator.first.wait_for(state="visible")
    return locator.first.bounding_box()


def is_left_of(badge, control) -> bool:
    """The badge is on the same line as the control and ends at most 40 px before it."""
    same_line = abs((badge["y"] + badge["height"] / 2) - (control["y"] + control["height"] / 2)) < 20
    gap = control["x"] - (badge["x"] + badge["width"])
    return same_line and -1 <= gap <= 40


def test_step_badges_next_to_their_controls(pg):
    page = pg.page
    controls = [
        (1, page.get_by_role("button", name="Insert schema reference", exact=True)),
        (2, page.get_by_text(CONTEXT_SNIPPET, exact=True)),
        (3, page.get_by_text(SCHEMA_SNIPPET, exact=True)),
        (4, page.get_by_role("button", name="Add a second node", exact=True)),
        (4, page.get_by_role("button", name="Link both", exact=True)),
    ]
    for number, control in controls:
        control_box = box(control)
        badges = page.get_by_text(str(number), exact=True)
        found = [b for b in badges.all() if b.is_visible() and is_left_of(b.bounding_box(), control_box)]
        assert found, f"no badge {number} next to {control}"
    # exact text: no other element has the text of a badge, and every number has its badges
    assert page.get_by_text("4", exact=True).count() == 2
    for number in (1, 2, 3):
        assert page.get_by_text(str(number), exact=True).count() == 1
