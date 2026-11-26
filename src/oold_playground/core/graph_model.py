"""Graph model: nodes and edges from the documents, and translation of graph edits.

Nodes and edges are plain dicts for vis-network.

Node:  {"id": iri, "label", "color", "doc_id", "kind": "instance" | "schema" | "example",
        "details": {compact IRI: literal value}, "detail_keys": {compact IRI: document key},
        "callback_name_dict": {"delete": "Delete"}
        (example nodes only)}
Edge:  {"id", "from", "to", "label", "arrows": "to", "kind": "has_schema" | "property",
        "property": key (property edges only), "callback_name_dict": {"delete": "Delete link"}
        (property edges only)}

Rules:
- The instance documents in the graph are the visible instance editors and the added examples.
- A schema node appears only when an instance references the schema through `$schema`.
- A document that cannot be parsed is skipped (no node, no edges). Its error shows in its editor.
- Node details and property edges come from the pyld-expanded document (F-40). The document key
  of an expanded IRI is found by expanding the key alone. IRIs are compacted with the prefixes of
  the schema context, or stay as full IRIs.
- A property edge needs an expanded value `{"@id": iri}` where iri is the id of another instance
  node. Properties that the context does not map do not appear.

Graph edits are dicts with a "type":
  {"type": "set_value", "doc_id", "key", "value"}
  {"type": "rename", "doc_id", "name"}
  {"type": "delete_link", "source_doc_id", "property_key"}
  {"type": "delete_example", "doc_id"}
apply_graph_edit returns (state, error). A rejected edit returns the old state with `graph_message`
set to the reason, and the reason as error. An accepted edit clears `graph_message`.
"""

from .. import data
from . import documents, linked_data, snippets, validation
from .state import PlaygroundState

SCHEMA_ORG_NAME = "https://schema.org/name"
SCHEMA_DOC_IDS = ("person_schema", "organisation_schema", "employee_schema")
INSTANCE_DOC_IDS = ("person_instance", "organisation_instance")
ROOT_NODE_KINDS = ("instance", "example")


def schema_documents(state: PlaygroundState) -> dict[str, dict]:
    """Parsed schema documents by schema IRI. Unparsable schema documents are left out."""
    result = {}
    for doc_id, iri in data.SCHEMA_IRIS.items():
        try:
            result[iri] = documents.parse(state.text(doc_id), state.fmt(doc_id))
        except documents.DocumentError:
            continue
    return result


def schema_for(state: PlaygroundState, doc: dict) -> dict | None:
    """The schema that an instance references through `$schema`, or None."""
    iri = doc.get("$schema")
    return schema_documents(state).get(iri) if isinstance(iri, str) else None


def allowed_schema_iris(prop) -> set[str] | None:
    """The schema IRIs that `x-oold-range` of a schema property allows as targets, or None.

    Three forms are read: a single IRI string, `{"allOf": [{"x-oold-ref": iri}]}` with exactly one
    item (the same meaning), and `{"anyOf": [{"x-oold-ref": iri}, ...]}` (any of the IRIs). An
    `allOf` with several refs requires all of them at once; the exact `$schema` of a document cannot
    show that, so it gives None. Any other shape, or a missing keyword, gives None, which means no
    restriction. Other constraints inside the subschema are not interpreted.
    """
    if not isinstance(prop, dict):
        return None
    rng = prop.get("x-oold-range")
    if isinstance(rng, str):
        return {rng}
    if not isinstance(rng, dict):
        return None
    def refs(keyword: str) -> list | None:
        """The x-oold-ref IRIs of the list under the keyword, or None unless every item is one."""
        items = rng.get(keyword)
        if not isinstance(items, list) or not items:
            return None
        iris = [i.get("x-oold-ref") if isinstance(i, dict) and len(i) == 1 else None for i in items]
        return iris if all(isinstance(i, str) for i in iris) else None

    if "allOf" in rng and "anyOf" in rng:
        return None
    all_of, any_of = refs("allOf"), refs("anyOf")
    if all_of is not None and len(set(all_of)) == 1:
        return set(all_of)
    if any_of is not None:
        return set(any_of)
    return None


def context_of(state: PlaygroundState, doc: dict) -> dict:
    schema = schema_for(state, doc)
    context = schema.get("@context") if schema else None
    return context if isinstance(context, dict) else {}


def instance_doc_ids(state: PlaygroundState) -> list[str]:
    """Ids of the instance documents that the graph shows, in display order."""
    ids = [d for d in INSTANCE_DOC_IDS if d in state.visible_editors]
    return ids + [d for d in state.added_examples if d in state.documents]


def is_link_term(context: dict, key: str) -> bool:
    """True when the key maps to an IRI and its values are IRIs of entities (`@type: @id`)."""
    term = context.get(key)
    return isinstance(term, dict) and term.get("@type") == "@id" and linked_data.property_iri(context, key) is not None


def compact_iri(context: dict, iri: str) -> str:
    """Compact an IRI with the prefixes of the context, for example `schema:worksFor`."""
    for prefix, base in context.items():
        if not prefix.startswith("@") and isinstance(base, str) and base.startswith("http") and base.endswith(("/", "#")):
            if iri.startswith(base) and len(iri) > len(base):
                return f"{prefix}:{iri[len(base):]}"
    return iri


def _last_part(iri: str) -> str:
    return iri.rstrip("/#").rsplit("/", 1)[-1].rsplit("#", 1)[-1]


def _color(doc_id: str) -> str:
    if doc_id.startswith("person"):
        return data.DOC_COLORS["person_instance"]
    return data.DOC_COLORS["organisation_instance"]


def _entity(state: PlaygroundState, doc_id: str):
    """Parsed instance, its context and its expansion, or None when unparsable."""
    try:
        doc = documents.parse(state.text(doc_id), state.fmt(doc_id))
    except documents.DocumentError:
        return None
    schemas = schema_documents(state)
    try:
        expanded = linked_data.expand(doc, schemas)
    except linked_data.LinkedDataError:
        expanded = []
    node = expanded[0] if expanded else {}
    return doc, context_of(state, doc), node


def build(state: PlaygroundState) -> tuple[list[dict], list[dict]]:
    """Nodes and edges for vis-network (F-40 to F-42)."""
    entities = {}
    for doc_id in instance_doc_ids(state):
        entity = _entity(state, doc_id)
        if entity is not None and isinstance(entity[0].get("id"), str):
            entities[doc_id] = entity
    node_ids = {doc["id"] for doc, _, _ in entities.values()}
    schemas = schema_documents(state)
    iri_to_doc_id = {iri: doc_id for doc_id, iri in data.SCHEMA_IRIS.items()}

    nodes, edges, schema_nodes = [], [], {}
    for doc_id, (doc, context, expanded) in entities.items():
        iri = doc["id"]
        is_example = doc_id in state.added_examples
        names = expanded.get(SCHEMA_ORG_NAME)
        label = str(names[0].get("@value")) if names and "@value" in names[0] else _last_part(iri)
        details, detail_keys, link_keys = {}, {}, {}
        for key in doc:
            info = linked_data.property_info(context, key)
            if key == "$schema" or info is None:
                continue
            predicate, reverse = info
            values = (expanded.get("@reverse") or {}).get(predicate) if reverse else expanded.get(predicate)
            if not values or len(values) != 1:
                continue
            value = values[0]
            if set(value) == {"@id"} and value["@id"] in node_ids:
                link_keys[key] = (predicate, value["@id"], reverse)
                continue
            if reverse:
                continue
            literal = value["@id"] if set(value) == {"@id"} else value.get("@value")
            # The field shows the value as written in the document. The expanded value can differ:
            # a relative IRI such as "acme.disney.org" is resolved against the base IRI of pyld.
            if isinstance(doc[key], (str, int, float, bool)):
                literal = doc[key]
            if isinstance(literal, (str, int, float, bool)):
                compact = compact_iri(context, predicate)
                details[compact] = literal
                detail_keys[compact] = key
        node = {
            "id": iri,
            "label": label,
            "color": _color(doc_id),
            "doc_id": doc_id,
            "schema": doc.get("$schema"),
            "kind": "example" if is_example else "instance",
            "details": details,
            "detail_keys": detail_keys,
        }
        if is_example:
            node["callback_name_dict"] = {"delete": "Delete"}
        nodes.append(node)

        schema_iri = doc.get("$schema")
        if schema_iri in schemas and schema_iri in iri_to_doc_id:
            schema_nodes.setdefault(schema_iri, iri_to_doc_id[schema_iri])
            edges.append({
                "id": f"has_schema:{doc_id}",
                "from": iri,
                "to": schema_iri,
                "label": "HasSchema",
                "arrows": "to",
                "kind": "has_schema",
            })
        schema = schemas.get(schema_iri) if isinstance(schema_iri, str) else None
        for key, (predicate, target, reverse) in link_keys.items():
            edges.append({
                "id": f"property:{doc_id}:{key}",
                "from": target if reverse else iri,
                "to": iri if reverse else target,
                "label": compact_iri(context, predicate),
                "arrows": "to",
                "kind": "property",
                "property": key,
                "callback_name_dict": {"delete": "Delete link"},
            })
            # Forward edges of the exactMatch and closeMatch synonyms of the term (x-oold-context).
            # The expansion co-emits only exactMatch synonyms. The playground requests closeMatch
            # synonyms for edges and takes their target from the term's own value.
            for synonym, match in linked_data.synonyms(schema, key) if schema else []:
                if match == "exactMatch" and {"@id": target} not in expanded.get(synonym, []):
                    continue
                edge = {
                    "id": f"property:{doc_id}:{key}:{synonym}",
                    "from": iri,
                    "to": target,
                    "label": compact_iri(context, synonym),
                    "arrows": "to",
                    "kind": "property",
                    "property": key,
                    "callback_name_dict": {"delete": "Delete link"},
                }
                if match == "closeMatch":
                    edge["match"] = "closeMatch"
                    edge["dashes"] = True
                edges.append(edge)
    for schema_iri, schema_doc_id in schema_nodes.items():
        title = schemas[schema_iri].get("title")
        nodes.append({
            "id": schema_iri,
            "label": title if isinstance(title, str) else _last_part(schema_iri),
            "color": data.DOC_COLORS[schema_doc_id],
            "doc_id": schema_doc_id,
            "kind": "schema",
            "details": {},
        })
    return nodes, edges


def _reject(state: PlaygroundState, reason: str) -> tuple[PlaygroundState, str]:
    return state.evolve(graph_message=reason), reason


def _edit_document(state: PlaygroundState, doc_id: str, mutate) -> tuple[PlaygroundState, str | None]:
    """Parse a document, let `mutate(doc, context)` change it (it returns an error or None), then
    dump it and validate it against its schema. Reject when anything fails."""
    if doc_id in SCHEMA_DOC_IDS:
        return _reject(state, "Schema documents cannot be edited in the graph")
    if doc_id not in instance_doc_ids(state):
        return _reject(state, f"Unknown document: {doc_id}")
    text, fmt = state.text(doc_id), state.fmt(doc_id)
    try:
        doc = documents.parse(text, fmt)
    except documents.DocumentError as e:
        return _reject(state, f"The document has a syntax error, line {e.line}: {e.message}")
    error = mutate(doc, context_of(state, doc))
    if error:
        return _reject(state, error)
    new_text = documents.dump(doc, fmt)
    result = validation.validate(new_text, fmt, schema_for(state, doc))
    if not result.ok:
        return _reject(state, result.text)
    blocks = snippets.remap_blocks(text, new_text, state.blocks(doc_id))
    return state.with_document(doc_id, new_text, blocks).evolve(graph_message=None), None


def _set(key: str, value):
    def mutate(doc, context):
        doc[key] = value

    return mutate


def apply_graph_edit(state: PlaygroundState, edit: dict) -> tuple[PlaygroundState, str | None]:
    """Apply a graph edit. Return (new_state, None), or (state with message, reason) on reject."""
    kind = edit.get("type")
    if kind == "set_value":
        return _edit_document(state, edit["doc_id"], _set(edit["key"], edit["value"]))
    if kind == "rename":
        def rename(doc, context):
            keys = [k for k in (*doc, *context) if linked_data.property_iri(context, k) == SCHEMA_ORG_NAME]
            if not keys:
                return "The name cannot be changed: no property is mapped to schema:name"
            doc[keys[0]] = edit["name"]

        return _edit_document(state, edit["doc_id"], rename)
    if kind == "delete_link":
        key = edit["property_key"]

        def delete(doc, context):
            if not is_link_term(context, key):
                return f"{key} is not mapped to an IRI value in the context"
            if key not in doc:
                return f"The document has no property {key}"
            del doc[key]

        return _edit_document(state, edit["source_doc_id"], delete)
    if kind == "delete_example":
        doc_id = edit["doc_id"]
        if doc_id not in state.added_examples:
            return _reject(state, f"{doc_id} is not an example entity")
        return (
            state.evolve(
                documents=state.documents.without(doc_id),
                formats=state.formats.without(doc_id),
                decorations=state.decorations.without(doc_id),
                added_examples=tuple(i for i in state.added_examples if i != doc_id),
                graph_message=None,
            ),
            None,
        )
    return _reject(state, f"Unknown graph edit: {kind}")
