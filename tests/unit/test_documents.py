import pytest

from oold_playground.core import documents as d

YAML = """\
$schema: https://example.org/schema/Person
id: https://example.org/person/alice
'@context':
  schema: https://schema.org/
  works_for:
    '@id': schema:worksFor
    '@type': '@id'
name: Alice
tags:
  - a
  - b
"""


def test_round_trip_yaml_json_yaml():
    data = d.parse(YAML, "yaml")
    as_json = d.dump(data, "json")
    assert d.parse(as_json, "json") == data
    back = d.dump(d.parse(as_json, "json"), "yaml")
    assert d.parse(back, "yaml") == data
    assert list(d.parse(back, "yaml")) == list(data)


def test_yaml_dump_keeps_order_and_long_lines():
    data = {"z": 1, "a": "x" * 200}
    text = d.dump(data, "yaml")
    assert text.splitlines()[0] == "z: 1"
    assert d.parse(text, "yaml") == data


def test_line_of_yaml_nested():
    assert d.line_of(YAML, "yaml", ["id"]) == 2
    assert d.line_of(YAML, "yaml", ["@context", "works_for", "@type"]) == 7
    assert d.line_of(YAML, "yaml", ["tags", 1]) == 11
    assert d.line_of(YAML, "yaml", []) == 1


def test_line_of_json_nested():
    text = d.dump(d.parse(YAML, "yaml"), "json")
    line = text.splitlines().index('      "@type": "@id"') + 1
    assert d.line_of(text, "json", ["@context", "works_for", "@type"]) == line
    assert d.line_of(text, "json", ["name"]) == text.splitlines().index('  "name": "Alice",') + 1


def test_line_of_missing_path_returns_ancestor():
    assert d.line_of(YAML, "yaml", ["@context", "nope"]) == 3


def test_line_range_of_yaml():
    assert d.line_range_of(YAML, "yaml", ["id"]) == (2, 2)
    assert d.line_range_of(YAML, "yaml", ["@context"]) == (3, 7)
    assert d.line_range_of(YAML, "yaml", ["tags"]) == (9, 11)
    assert d.line_range_of(YAML, "yaml", ["@context", "works_for"]) == (5, 7)


def test_line_range_of_json():
    text = d.dump(d.parse(YAML, "yaml"), "json")
    lines = text.splitlines()
    start, end = d.line_range_of(text, "json", ["@context"])
    assert lines[start - 1].strip() == '"@context": {'
    assert lines[end - 1].strip() == "},"


def test_syntax_errors_carry_line():
    with pytest.raises(d.DocumentError) as e:
        d.parse("a: 1\nb: [1, 2\nc: 3\n", "yaml")
    assert e.value.line >= 2
    with pytest.raises(d.DocumentError) as e:
        d.parse('{\n  "a": 1,\n  "b": }\n', "json")
    assert e.value.line == 3


def test_non_object_is_error():
    with pytest.raises(d.DocumentError):
        d.parse("- a\n- b\n", "yaml")
    with pytest.raises(d.DocumentError):
        d.parse("", "yaml")
