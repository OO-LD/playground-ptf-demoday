from oold_playground.core import validation as v

SCHEMA = {
    "type": "object",
    "required": ["id", "name"],
    "properties": {"id": {"type": "string"}, "name": {"type": "string"}},
}

GOOD = "id: https://example.org/person/alice\nname: Alice\n"


def test_valid():
    r = v.validate(GOOD, "yaml", SCHEMA)
    assert r.kind == v.VALID and r.text == "✅ Valid" and r.ok


def test_syntax_error():
    r = v.validate("a: [1, 2\nb: 3\n", "yaml", SCHEMA)
    assert r.kind == v.SYNTAX_ERROR and r.line >= 1 and not r.ok
    assert r.text.startswith("❌ Syntax error, line ")


def test_schema_error_names_line_and_path():
    text = "id: https://example.org/person/alice\nname: 42\n"
    r = v.validate(text, "yaml", SCHEMA)
    assert r.kind == v.SCHEMA_ERROR
    assert (r.line, r.path) == (2, "name")
    assert r.text == "❌ Schema error, line 2 (name): 42 is not of type 'string'"


def test_schema_error_line_with_schema_key_first():
    text = "$schema: https://example.org/schema/Person\nid: x\nname: 42\n"
    r = v.validate(text, "yaml", SCHEMA)
    assert (r.line, r.path) == (3, "name")


def test_schema_error_in_json_text():
    text = '{\n  "id": "x",\n  "name": 42\n}\n'
    r = v.validate(text, "json", SCHEMA)
    assert (r.kind, r.line, r.path) == (v.SCHEMA_ERROR, 3, "name")


def test_missing_required_reports_root():
    r = v.validate("id: x\n", "yaml", SCHEMA)
    assert r.kind == v.SCHEMA_ERROR and r.path == "(root)" and r.line == 1


def test_no_schema():
    r = v.validate(GOOD, "yaml", None)
    assert r.kind == v.NO_SCHEMA and r.ok and r.text == "ℹ️ No schema referenced"


def test_syntax_error_wins_without_schema():
    assert v.validate("a: [", "yaml", None).kind == v.SYNTAX_ERROR


def test_schema_document_check():
    assert v.validate_schema_document("title: P\ntype: object\n", "yaml").kind == v.VALID
    r = v.validate_schema_document("title: P\ntype: 5\n", "yaml")
    assert r.kind == v.SCHEMA_ERROR and r.line == 2
