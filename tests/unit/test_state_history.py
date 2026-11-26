import pytest

from oold_playground import data
from oold_playground.core.history import History
from oold_playground.core.state import initial_state


def test_initial_state_matches_spec_section_5():
    s = initial_state()
    assert s.visible_editors == ("person_instance", "person_schema")
    assert s.expanded_editors == ("person_instance",)
    assert "organisation_instance" not in s.visible_editors
    assert s.text("person_instance") == data.document_text("person_instance")
    assert s.text("person_schema") == "$id: https://example.org/schema/Person\ntitle: Person\ntype: object\n"
    assert all(s.fmt(d) == "yaml" for d in data.DOC_IDS)
    assert all(s.blocks(d) == () for d in data.DOC_IDS)
    assert s.completed_steps == frozenset() and s.added_examples == () and s.graph_message is None


def test_state_equality_and_hash_by_value():
    a, b = initial_state(), initial_state()
    assert a == b and hash(a) == hash(b)
    c = a.with_document("person_instance", "id: x\n")
    assert c != a and a.text("person_instance") != "id: x\n"
    assert a.with_document("person_instance", a.text("person_instance")) == a


def test_state_is_frozen():
    s = initial_state()
    with pytest.raises(Exception):
        s.documents = {}
    with pytest.raises(TypeError):
        s.documents["person_instance"] = "x"


def test_with_document_blocks():
    s = initial_state().with_document("person_instance", "a: 1\n", [(1, 1, "#d00000")])
    assert s.blocks("person_instance") == ((1, 1, "#d00000"),)
    assert s.with_document("person_instance", "a: 2\n").blocks("person_instance") == ((1, 1, "#d00000"),)


def test_history_limit_and_undo():
    h = History()
    states = [initial_state().with_document("person_instance", f"n: {i}\n") for i in range(51)]
    for s in states:
        h.push(s)
    assert len(h) == 50
    restored = [h.undo() for _ in range(50)]
    assert restored == states[:0:-1]
    assert not h.can_undo
    with pytest.raises(IndexError):
        h.undo()


def test_history_clear():
    h = History()
    h.push(initial_state())
    assert h.can_undo
    h.clear()
    assert not h.can_undo and len(h) == 0
