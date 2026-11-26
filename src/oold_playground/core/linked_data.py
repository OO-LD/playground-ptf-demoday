"""JSON-LD expansion of instance documents with an in-memory document loader.

The context of an instance is the `@context` of the schema that its `$schema` key names. The
schema IRIs are resolved from memory. No network access happens: an unknown IRI raises an error.
"""

import copy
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
        expanded = jsonld.expand(doc, {"documentLoader": make_loader(schemas)})
    except LinkedDataError:
        raise
    except JsonLdError as e:
        cause = e.cause if getattr(e, "cause", None) else None
        raise LinkedDataError(f"{e}{': ' + str(cause) if cause else ''}") from e
    schema = schemas.get(schema_iri) if isinstance(schema_iri, str) else None
    if expanded and isinstance(schema, dict):
        _add_synonyms(expanded[0], schema)
    return expanded


EXACT_MATCH = ("skos:exactMatch", "http://www.w3.org/2004/02/skos/core#exactMatch")
CLOSE_MATCH = ("skos:closeMatch", "http://www.w3.org/2004/02/skos/core#closeMatch")


def _expand_curie(context: Mapping, iri: str) -> str:
    """Expand a compact IRI with the prefixes of the context. A full IRI stays as it is."""
    prefix, sep, rest = iri.partition(":")
    base = context.get(prefix)
    if isinstance(base, dict):
        base = base.get("@id")
    if sep and not rest.startswith("//") and isinstance(base, str):
        return base + rest
    return iri


def synonyms(schema: Mapping, term: str) -> list[tuple[str, str]]:
    """(expanded IRI, match kind) of the exactMatch and closeMatch synonyms of a term in
    `x-oold-context` of the schema. The match kind is "exactMatch" or "closeMatch".

    An entry is a dict (`{}` is an alias with exactMatch). Entries with another `predicate_id`
    in `x-oold-sssom` and null entries are skipped. The other keys of the entry (`@container` and
    similar fragments of a term definition) are not interpreted."""
    context = schema.get("@context")
    oold = schema.get("x-oold-context")
    entries = oold.get(term) if isinstance(oold, dict) else None
    if not isinstance(entries, dict) or not isinstance(context, dict):
        return []
    result = []
    for synonym, entry in entries.items():
        if not isinstance(entry, dict):
            continue
        sssom = entry.get("x-oold-sssom")
        predicate = sssom.get("predicate_id") if isinstance(sssom, dict) else None
        if predicate is None or predicate in EXACT_MATCH:
            kind = "exactMatch"
        elif predicate in CLOSE_MATCH:
            kind = "closeMatch"
        else:
            continue
        result.append((_expand_curie(context, synonym), kind))
    return result


def synonym_iris(schema: Mapping, term: str) -> list[str]:
    """Expanded IRIs of the exactMatch synonyms of a term (see `synonyms`)."""
    return [iri for iri, kind in synonyms(schema, term) if kind == "exactMatch"]


def _add_synonyms(node: dict, schema: Mapping) -> None:
    """Add the values of each term under its exactMatch synonym IRIs as forward properties."""
    context = schema.get("@context")
    oold = schema.get("x-oold-context")
    if not isinstance(context, dict) or not isinstance(oold, dict):
        return
    for term in oold:
        info = property_info(context, term)
        if info is None:
            continue
        predicate, reverse = info
        values = (node.get("@reverse") or {}).get(predicate) if reverse else node.get(predicate)
        if not values:
            continue
        for synonym in synonym_iris(schema, term):
            node.setdefault(synonym, []).extend(copy.deepcopy(values))


@functools.lru_cache(maxsize=1024)
def _property_info(context_json: str, key: str) -> tuple[str, bool] | None:
    try:
        expanded = jsonld.expand(
            {"@context": json.loads(context_json), key: "x"}, {"documentLoader": make_loader({})}
        )
    except Exception:  # an invalid context or a value that the term does not accept
        return None
    node = expanded[0] if expanded else {}
    iri = next((iri for iri in node if not iri.startswith("@")), None)
    if iri is not None:
        return iri, False
    reverse = node.get("@reverse")
    iri = next(iter(reverse), None) if isinstance(reverse, dict) else None
    return (iri, True) if iri is not None else None


def property_info(context: Mapping, key: str) -> tuple[str, bool] | None:
    """(full IRI, is_reverse) that the key expands to in the context (pyld), or None when the
    key is unmapped or a keyword. A term with `@reverse` has is_reverse True."""
    try:
        context_json = json.dumps(context, sort_keys=True)
    except TypeError:
        return None
    return _property_info(context_json, key)


def property_iri(context: Mapping, key: str) -> str | None:
    """Full IRI that the key expands to in the context (pyld), or None when the key is unmapped
    or a keyword. A reverse term gives the IRI of its reverse property. The result is cached for
    each context and key."""
    info = property_info(context, key)
    return info[0] if info else None
