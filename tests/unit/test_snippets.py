import pytest

from oold_playground import data
from oold_playground.core import documents as d
from oold_playground.core import snippets as sn

BLUE, RED, GREEN = "#1f5fd6", "#d00000", "#008000"


def line_text(text, block):
    lines = text.splitlines()
    return lines[block[0] - 1 : block[1]]


def run(text, snippet_id, blocks=(), fmt="yaml"):
    return sn.apply(text, fmt, sn.get(snippet_id), blocks)


def test_schema_reference_goes_first_and_is_blue():
    text, blocks = run(data.document_text("person_instance"), "schema_reference")
    assert text.splitlines()[0] == "$schema: https://example.org/schema/Person"
    assert blocks == [(1, 1, BLUE)]


def test_context_goes_before_title():
    text, blocks = run(data.document_text("person_schema"), "context")
    assert text.splitlines()[:2] == ["$id: https://example.org/schema/Person", "'@context':"]
    assert text.splitlines()[-2:] == ["title: Person", "type: object"]
    assert blocks == [(2, 6, RED)]
    assert line_text(text, blocks[0])[-1] == "  email: schema:email"


def test_json_schema_goes_after_type_and_is_multiline_green():
    text, blocks = run(data.document_text("person_schema"), "context")
    text, blocks = run(text, "json_schema", blocks)
    keys = list(d.parse(text, "yaml"))
    assert keys == ["$id", "@context", "title", "type", "required", "properties"]
    assert blocks[0] == (2, 6, RED)
    start, end, color = blocks[1]
    assert color == GREEN and lines_start(text, start) == "required:"
    assert end == len(text.splitlines())


def lines_start(text, line):
    return text.splitlines()[line - 1]


@pytest.mark.parametrize("snippet_id,doc", [
    ("schema_reference", "person_instance"),
    ("context", "person_schema"),
    ("json_schema", "person_schema"),
    ("link_context", "person_schema"),
    ("link_schema", "person_schema"),
    ("link_instance", "person_instance"),
])
def test_second_insert_changes_nothing(snippet_id, doc):
    text, blocks = run(data.document_text(doc), snippet_id)
    snippet = sn.get(snippet_id)
    assert sn.is_present(d.parse(text, "yaml"), snippet)
    text2, blocks2 = run(text, snippet_id, blocks)
    assert (text2, blocks2) == (text, blocks)


def test_is_present_false_before_insert():
    assert not sn.is_present(d.parse(data.document_text("person_schema"), "yaml"), sn.get("context"))


def test_link_both_merges_and_moves_existing_blocks():
    text = data.document_text("person_schema")
    blocks = []
    for sid in ("context", "json_schema", "link_context", "link_schema"):
        text, blocks = run(text, sid, blocks)
    parsed = d.parse(text, "yaml")
    assert parsed["@context"]["works_for"] == {"@id": "schema:worksFor", "@type": "@id"}
    assert parsed["properties"]["works_for"] == {"type": "string", "x-oold-range": data.ORGANISATION_SCHEMA_IRI}
    assert list(parsed) == ["$id", "@context", "title", "type", "required", "properties"]
    # red block covers the whole context including works_for, green block covers required/properties
    colors = [b[2] for b in blocks]
    assert colors == [RED, GREEN]
    assert lines_start(text, blocks[0][0]) == "'@context':"
    assert "    '@type': '@id'" == lines_start(text, blocks[0][1])
    assert lines_start(text, blocks[1][0]) == "required:"
    assert blocks[1][1] == len(text.splitlines())


def test_link_instance_appended_blue():
    text = data.document_text("person_instance")
    blocks = []
    text, blocks = run(text, "schema_reference", blocks)
    text, blocks = run(text, "link_instance", blocks)
    assert text.splitlines()[-1] == "works_for: https://example.org/org/acme"
    assert blocks == [(1, 1, BLUE), (len(text.splitlines()), len(text.splitlines()), BLUE)]


def test_existing_block_moves_down_when_line_inserted_above():
    text, blocks = run(data.document_text("person_instance"), "link_instance")
    assert blocks == [(4, 4, BLUE)]
    text, blocks = run(text, "schema_reference", blocks)
    assert blocks == [(1, 1, BLUE), (5, 5, BLUE)]


def test_json_format_insert():
    text = d.dump(d.parse(data.document_text("person_schema"), "yaml"), "json")
    text, blocks = run(text, "context", fmt="json")
    start, end, color = blocks[0]
    assert text.splitlines()[start - 1].strip() == '"@context": {'
    assert text.splitlines()[end - 1].strip() == "},"
    assert color == RED


def test_syntax_error_raises():
    with pytest.raises(d.DocumentError):
        run("a: [", "context")


def test_new_unlisted_key_is_appended():
    doc = {"id": "x", "name": "n"}
    new, paths = sn.insert(doc, sn.get("link_instance"))
    assert list(new) == ["id", "name", "works_for"] and paths == [("works_for",)]
