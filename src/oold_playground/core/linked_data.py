"""JSON-LD expansion of instance documents with an in-memory document loader.

The context of an instance is the `@context` of the schema that its `$schema` key names. The
schema IRIs are resolved from memory. No network access happens: an unknown IRI raises an error.
"""

import functools
import json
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


@functools.lru_cache(maxsize=1024)
def _property_iri(context_json: str, key: str) -> str | None:
    try:
        expanded = jsonld.expand(
            {"@context": json.loads(context_json), key: "x"}, {"documentLoader": make_loader({})}
        )
    except Exception:  # an invalid context or a value that the term does not accept
        return None
    node = expanded[0] if expanded else {}
    return next((iri for iri in node if not iri.startswith("@")), None)


def property_iri(context: Mapping, key: str) -> str | None:
    """Full IRI that the key expands to in the context (pyld), or None when the key is unmapped
    or a keyword. The result is cached for each context and key."""
    try:
        context_json = json.dumps(context, sort_keys=True)
    except TypeError:
        return None
    return _property_iri(context_json, key)
