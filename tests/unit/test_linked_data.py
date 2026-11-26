import socket

import pytest

from oold_playground.core import linked_data as ld

SCHEMA_IRI = "https://example.org/schema/Person"
SCHEMAS = {
    SCHEMA_IRI: {
        "@context": {
            "schema": "https://schema.org/",
            "id": "@id",
            "name": "schema:name",
            "works_for": {"@id": "schema:worksFor", "@type": "@id"},
        },
        "title": "Person",
    }
}
INSTANCE = {
    "$schema": SCHEMA_IRI,
    "id": "https://example.org/person/alice",
    "name": "Alice",
    "works_for": "https://example.org/org/acme",
    "unmapped": "x",
}


def test_name_expands_to_schema_org():
    node = ld.expand(INSTANCE, SCHEMAS)[0]
    assert node["@id"] == "https://example.org/person/alice"
    assert node["https://schema.org/name"] == [{"@value": "Alice"}]
    assert not any("unmapped" in key for key in node)


def test_works_for_expands_to_id_value():
    node = ld.expand(INSTANCE, SCHEMAS)[0]
    assert node["https://schema.org/worksFor"] == [{"@id": "https://example.org/org/acme"}]


def test_changed_schema_changes_expansion():
    changed = {SCHEMA_IRI: {"@context": {"name": "https://schema.org/title"}}}
    assert "https://schema.org/title" in ld.expand(INSTANCE, changed)[0]


def test_schema_without_context_maps_nothing():
    assert ld.expand(INSTANCE, {SCHEMA_IRI: {"title": "Person"}}) == []


def test_unknown_schema_iri_raises():
    with pytest.raises(ld.LinkedDataError, match="Unknown schema IRI"):
        ld.expand(INSTANCE, {})


def test_no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("network access")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    assert ld.expand(INSTANCE, SCHEMAS)
    with pytest.raises(ld.LinkedDataError):
        ld.expand({"@context": "https://unknown.example/ctx", "a": "b"}, SCHEMAS)


FOAF = "http://xmlns.com/foaf/0.1/"
EMPLOYEE_IRI = "https://example.org/schema/Employee"
ORG = "https://example.org/org/globex"


def employee_schemas():
    from oold_playground import data
    import yaml

    return {EMPLOYEE_IRI: yaml.safe_load(data.read_text("employee_schema.yaml"))}


def test_employee_synonyms():
    employee = {
        "$schema": EMPLOYEE_IRI,
        "id": "https://example.org/person/bob",
        "full_name": "Bob",
        "email": "mailto:bob@example.org",
        "employed_at": ORG,
    }
    node = ld.expand(employee, employee_schemas())[0]
    assert node[FOAF + "name"] == [{"@value": "Bob"}]
    assert node["https://schema.org/name"] == [{"@value": "Bob"}]
    assert "https://schema.org/email" not in node
    assert node[FOAF + "mbox"] == [{"@id": "mailto:bob@example.org"}]
    assert node["@reverse"][FOAF + "member"] == [{"@id": ORG}]
    # closeMatch synonyms are not co-emitted into the expansion (OOLD-EXT-7256)
    assert "https://schema.org/worksFor" not in node


def test_synonyms_read_x_oold_sssom_with_match_kind():
    schema = employee_schemas()[EMPLOYEE_IRI]
    assert ld.synonyms(schema, "employed_at") == [("https://schema.org/worksFor", "closeMatch")]
    assert ld.synonyms(schema, "email") == [("https://schema.org/email", "closeMatch")]
    assert ld.synonyms(schema, "full_name") == [("https://schema.org/name", "exactMatch")]
    assert ld.synonym_iris(schema, "employed_at") == []
    assert ld.synonym_iris(schema, "full_name") == ["https://schema.org/name"]


def test_synonyms_ignore_x_sssom_and_other_predicates():
    schema = {
        "@context": {"schema": "https://schema.org/", "a": "schema:a"},
        "x-oold-context": {"a": {
            "schema:old": {"x-sssom": {"predicate_id": "skos:broadMatch"}},
            "schema:broad": {"x-oold-sssom": {"predicate_id": "skos:broadMatch"}},
            "schema:narrow": {"x-oold-sssom": {"predicate_id": "skos:narrowMatch"}},
            "schema:related": {"x-oold-sssom": {"predicate_id": "skos:relatedMatch"}},
            "schema:close": {"x-oold-sssom": {"predicate_id": "http://www.w3.org/2004/02/skos/core#closeMatch"}},
        }},
    }
    # `x-sssom` is not interpreted, so its entry counts as an alias with exactMatch
    assert ld.synonyms(schema, "a") == [
        ("https://schema.org/old", "exactMatch"),
        ("https://schema.org/close", "closeMatch"),
    ]
