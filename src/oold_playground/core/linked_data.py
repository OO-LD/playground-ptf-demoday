"""JSON-LD expansion of instance documents with an in-memory document loader.

The context of an instance is the `@context` of the schema that its `$schema` key names. The
schema IRIs are resolved from memory. No network access happens: an unknown IRI raises an error.
"""

from collections.abc import Mapping

from pyld import jsonld
from pyld.jsonld import JsonLdError


class LinkedDataError(ValueError):
    """The document cannot be expanded (unknown schema IRI or invalid context)."""


def make_loader(schemas: Mapping[str, dict]):
    """Document loader that serves the contexts of the given schema documents from memory."""

    def loader(url, options=None):
        if url not in schemas:
            raise LinkedDataError(f"Unknown schema IRI: {url}")
        schema = schemas[url]
        context = schema.get("@context", {}) if isinstance(schema, dict) else {}
        return {"contextUrl": None, "documentUrl": url, "document": {"@context": context}}

    return loader


def expand(instance: dict, schemas: Mapping[str, dict]) -> list:
    """Expand an instance with the context of its schema. Return the expanded JSON-LD (a list).

    An instance without `$schema` is expanded without a context. Raises LinkedDataError."""
    doc = {k: v for k, v in instance.items() if k != "$schema"}
    schema_iri = instance.get("$schema")
    if schema_iri is not None and "@context" not in doc:
        if not isinstance(schema_iri, str):
            raise LinkedDataError("$schema must be an IRI string")
        if schema_iri not in schemas:
            raise LinkedDataError(f"Unknown schema IRI: {schema_iri}")
        doc = {"@context": schema_iri, **doc}
    try:
        return jsonld.expand(doc, {"documentLoader": make_loader(schemas)})
    except LinkedDataError:
        raise
    except JsonLdError as e:
        cause = e.cause if getattr(e, "cause", None) else None
        raise LinkedDataError(f"{e}{': ' + str(cause) if cause else ''}") from e
