"""Access to the data files of the playground (works in Pyodide, no file paths)."""

import json
from importlib.resources import files

import yaml

# Document ids and IRIs used throughout the playground
PERSON_SCHEMA_IRI = "https://example.org/schema/Person"
ORGANISATION_SCHEMA_IRI = "https://example.org/schema/Organisation"
EMPLOYEE_SCHEMA_IRI = "https://example.org/schema/Employee"
ALICE_IRI = "https://example.org/person/alice"
ACME_IRI = "https://example.org/org/acme"

DOC_IDS = ("person_instance", "person_schema", "organisation_instance", "organisation_schema")

SCHEMA_IRIS = {
    "person_schema": PERSON_SCHEMA_IRI,
    "organisation_schema": ORGANISATION_SCHEMA_IRI,
    "employee_schema": EMPLOYEE_SCHEMA_IRI,
}

# Schema documents that have no editor card in the left column
SCHEMA_ONLY_DOC_IDS = ("employee_schema",)

# Colors of the documents (nodes and editor headers)
DOC_COLORS = {
    "person_instance": "#e6c300",
    "person_schema": "#1f5fd6",
    "organisation_instance": "#7a5c8c",
    "organisation_schema": "#f07800",
    "employee_schema": "#138a8a",
}

EXAMPLE_COUNT = 5


def read_text(name: str) -> str:
    return files("oold_playground").joinpath("data", *name.split("/")).read_text(encoding="utf-8")


def load_yaml(name: str):
    return yaml.safe_load(read_text(name))


def load_json(name: str):
    return json.loads(read_text(name))


def document_text(doc_id: str) -> str:
    """Initial text of one of the four editor documents."""
    return read_text(f"{doc_id}.yaml")


def snippet_definitions() -> list[dict]:
    return load_yaml("snippets.yaml")


def notes() -> dict:
    return load_yaml("notes.yaml")


def guide() -> dict:
    return load_yaml("guide.yaml")


def example_documents(kind: str) -> list[dict]:
    """kind is "person" or "organisation"."""
    return load_json(f"examples/{kind}s.json")
