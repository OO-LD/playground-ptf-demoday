import copy

import jsonschema
import yaml

from oold_playground import data


def merge(target, content):
    for key, value in content.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            merge(target[key], value)
        else:
            target[key] = copy.deepcopy(value)


def complete_person_schema():
    schema = data.load_yaml("person_schema.yaml")
    for snippet in data.snippet_definitions():
        if snippet["target"] == "person_schema":
            merge(schema, snippet["content"])
    return schema


def test_all_files_load():
    for doc_id in data.DOC_IDS:
        assert isinstance(yaml.safe_load(data.document_text(doc_id)), dict)
    assert set(data.notes()) == {"context", "json_schema"}


def test_initial_documents():
    assert data.load_yaml("person_instance.yaml") == {
        "id": data.ALICE_IRI,
        "name": "Alice",
        "email": "alice@example.org",
        "age": "32",
    }
    assert data.load_yaml("person_schema.yaml") == {
        "$id": data.PERSON_SCHEMA_IRI,
        "title": "Person",
        "type": "object",
    }


def test_snippet_definitions():
    snippets = data.snippet_definitions()
    assert [s["id"] for s in snippets] == [
        "schema_reference", "context", "json_schema", "link_context", "link_schema", "link_instance"
    ]
    for s in snippets:
        assert {"id", "step", "target", "color", "content", "place"} <= set(s)
        assert s["target"] in data.DOC_IDS


def test_person_examples_validate_against_complete_schema():
    schema = complete_person_schema()
    jsonschema.Draft202012Validator.check_schema(schema)
    examples = data.example_documents("person")
    assert len(examples) == 5
    for example in examples:
        jsonschema.validate(example, schema)
        assert example["works_for"] == data.ACME_IRI
        assert example["$schema"] == data.PERSON_SCHEMA_IRI


def test_organisation_examples_validate():
    schema = data.load_yaml("organisation_schema.yaml")
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(data.load_yaml("organisation_instance.yaml"), schema)
    examples = data.example_documents("organisation")
    assert len(examples) == 5
    for example in examples:
        jsonschema.validate(example, schema)
        assert example["$schema"] == data.ORGANISATION_SCHEMA_IRI


def test_employee_schema_is_a_schema_only_document():
    assert data.SCHEMA_ONLY_DOC_IDS == ("employee_schema",)
    assert "employee_schema" not in data.DOC_IDS
    assert len(data.DOC_IDS) == 4
    assert data.SCHEMA_IRIS["employee_schema"] == data.EMPLOYEE_SCHEMA_IRI
    assert "employee_schema" in data.DOC_COLORS
    assert yaml.safe_load(data.read_text("employee_schema.yaml"))["title"] == "Employee"


def test_schema_documents_have_id_first():
    for doc_id, iri in data.SCHEMA_IRIS.items():
        schema = data.load_yaml(f"{doc_id}.yaml")
        assert schema["$id"] == iri
        assert next(iter(schema)) == "$id"


def test_json_schema_snippet_has_an_optional_number_age():
    snippet = next(s for s in data.snippet_definitions() if s["id"] == "json_schema")
    assert snippet["content"]["properties"]["age"] == {"type": "number"}
    assert "age" not in snippet["content"]["required"]
