"""User actions as pure functions: action(state, ...) -> new state.

The controller pushes the old state onto the history and renders the new state. When the new
state equals the old state (a repeated step button), the controller neither pushes nor renders.

Choices:
- A step that finds its content in the document already changes nothing, except that it records
  the step as completed (once). A target document with a syntax error stays unchanged.
- A step that inserts text also expands the target editor, so the visitor sees the result.
- "Insert snippet to schema" of a snippet card collapses that card, also when the text does not change.
- "Add more ..." is enabled after "Link both" (STEP_LINK_BOTH). A deleted example frees its number,
  and the next addition uses the lowest free number.
- "Add more ..." is step 6. It is completed when the added examples include a Person with the Person
  schema, an Organisation and a Person with the Employee schema (guide.add_more_tasks). It collapses the four editor documents.
  A new example Person links to the newest added example Organisation, or to the main
  Organisation instance when there is none. "Add more Organisations" needs a Person example first.
- A successful action clears `graph_message`. A rejected graph edit returns the old state with
  the reason in `graph_message` (see graph_model).
"""

from .. import data
from . import documents, graph_model, snippets, validation
from .guide import add_more_tasks
from .state import (
    STEP_ADD_MORE,
    STEP_AGE_FIXED,
    STEP_CONTEXT,
    STEP_JSON_SCHEMA,
    STEP_LINK_BOTH,
    STEP_SCHEMA_REFERENCE,
    STEP_SECOND_NODE,
    PlaygroundState,
    example_doc_id,
)

EXAMPLE_KINDS = ("person", "organisation")
LINK_SNIPPETS = ("link_context", "link_schema", "link_instance")


def _with_step(old: PlaygroundState, new: PlaygroundState, step: str) -> PlaygroundState:
    """`new` with the step recorded as completed and `graph_message` cleared. A repeated step that
    changed nothing returns `old`, so that it keeps `graph_message` and creates no history entry."""
    if step in new.completed_steps and new == old:
        return old
    return new.evolve(completed_steps=new.completed_steps | {step}, graph_message=None)


def with_age_fixed(state: PlaygroundState) -> PlaygroundState:
    """Record STEP_AGE_FIXED (sticky) when the JSON Schema snippet is inserted and the Person instance
    is valid against the Person schema. The schema is the Person schema document itself, not the
    `$schema` of the instance, so that the check does not depend on step 1. The controller calls this
    after every action, so that edits from the editors and the graph count too."""
    if STEP_AGE_FIXED in state.completed_steps or STEP_JSON_SCHEMA not in state.completed_steps:
        return state
    try:
        schema = documents.parse(state.text("person_schema"), state.fmt("person_schema"))
    except documents.DocumentError:
        return state
    result = validation.validate(state.text("person_instance"), state.fmt("person_instance"), schema)
    if result.kind != validation.VALID:
        return state
    return state.evolve(completed_steps=state.completed_steps | {STEP_AGE_FIXED})


def _expand(state: PlaygroundState, *doc_ids: str) -> PlaygroundState:
    expanded = state.expanded_editors + tuple(i for i in doc_ids if i not in state.expanded_editors)
    return state.evolve(expanded_editors=expanded)


def _insert(state: PlaygroundState, snippet_id: str):
    """Apply a snippet to its target. Return (new_state, inserted), or None on a syntax error."""
    snippet = snippets.get(snippet_id)
    doc_id = snippet["target"]
    try:
        text, blocks = snippets.apply(state.text(doc_id), state.fmt(doc_id), snippet, state.blocks(doc_id))
    except documents.DocumentError:
        return None
    if text == state.text(doc_id):
        return state, False
    return _expand(state.with_document(doc_id, text, blocks), doc_id), True


def insert_snippet(state: PlaygroundState, snippet_id: str) -> PlaygroundState:
    """Insert one snippet (steps 1 to 3) into its target document."""
    result = _insert(state, snippet_id)
    if result is None:
        return state
    new, _ = result
    new = new.evolve(expanded_snippets=tuple(i for i in new.expanded_snippets if i != snippet_id))
    step = snippets.get(snippet_id)["id"]
    return _with_step(state, new, step)


def insert_schema_reference(state: PlaygroundState) -> PlaygroundState:
    """Step 1: `$schema` into the Person instance, and expand the Person schema editor."""
    result = _insert(state, "schema_reference")
    if result is None:
        return state
    new, inserted = result
    if inserted:
        new = _expand(new, "person_schema")
    return _with_step(state, new, STEP_SCHEMA_REFERENCE)


def insert_context(state: PlaygroundState) -> PlaygroundState:
    """Step 3: the JSON-LD context into the Person schema."""
    return insert_snippet(state, STEP_CONTEXT)


def insert_json_schema(state: PlaygroundState) -> PlaygroundState:
    """Step 2: `required` and `properties` into the Person schema."""
    return insert_snippet(state, STEP_JSON_SCHEMA)


def _organisation_schema_blocks(state: PlaygroundState):
    """Red block for `@context`, green block for the keys of the JSON Schema snippet (`required`,
    `properties`), as in the Person schema. `title` and `type` stay without a block.
    Keeps the current blocks when the document cannot be parsed or lacks these keys."""
    doc_id = "organisation_schema"
    text, fmt = state.text(doc_id), state.fmt(doc_id)
    try:
        keys = list(documents.parse(text, fmt))
        green_keys = [k for k in keys if k in snippets.get(STEP_JSON_SCHEMA)["content"]]
        if "@context" not in keys or not green_keys:
            return state.blocks(doc_id)
        red = documents.line_range_of(text, fmt, ["@context"])
        start = documents.line_range_of(text, fmt, [green_keys[0]])[0]
        end = documents.line_range_of(text, fmt, [green_keys[-1]])[1]
    except documents.DocumentError:
        return state.blocks(doc_id)
    new = [(*red, snippets.get(STEP_CONTEXT)["color"]), (start, end, snippets.get(STEP_JSON_SCHEMA)["color"])]
    return tuple(snippets.paint_blocks(state.blocks(doc_id), new))


def add_second_node(state: PlaygroundState) -> PlaygroundState:
    """Step 4: show the Organisation editors."""
    if STEP_SECOND_NODE in state.completed_steps:
        return state
    editors = ("organisation_instance", "organisation_schema")
    new = state.evolve(
        visible_editors=state.visible_editors + tuple(i for i in editors if i not in state.visible_editors)
    )
    new = _expand(new, *editors)
    new = new.with_document("organisation_schema", new.text("organisation_schema"), _organisation_schema_blocks(new))
    return _with_step(state, new, STEP_SECOND_NODE)


def link_both(state: PlaygroundState) -> PlaygroundState:
    """Step 5: the `works_for` parts into the Person schema and the Person instance.

    Needs "Add a second node" first. If a target document has a syntax error, nothing changes."""
    if STEP_SECOND_NODE not in state.completed_steps:
        return state
    new = state
    for snippet_id in LINK_SNIPPETS:
        result = _insert(new, snippet_id)
        if result is None:
            return state
        new = result[0]
    return _with_step(state, new, STEP_LINK_BOTH)


def can_add_examples(state: PlaygroundState) -> bool:
    return STEP_LINK_BOTH in state.completed_steps


def next_example_number(state: PlaygroundState, kind: str) -> int | None:
    """Lowest free example number of the kind, or None when all five are in use."""
    used = set(state.example_ids(kind))
    for number in range(1, data.EXAMPLE_COUNT + 1):
        if example_doc_id(kind, number) not in used:
            return number
    return None


def _entity_id(state: PlaygroundState, doc_id: str) -> str | None:
    """The `id` of a document, or None when it cannot be parsed or has no text id."""
    try:
        value = documents.parse(state.text(doc_id), state.fmt(doc_id)).get("id")
    except (documents.DocumentError, AttributeError):
        return None
    return value if isinstance(value, str) and value else None


def works_for_target(state: PlaygroundState) -> str:
    """Id of the example Organisation that was added last (order of addition, not the number).
    Without one, the id of the Organisation instance, and ACME Inc. when that has no id."""
    for doc_id in reversed(state.example_ids("organisation")):
        if doc_id in state.documents and (iri := _entity_id(state, doc_id)):
            return iri
    return _entity_id(state, "organisation_instance") or data.ACME_IRI


def _as_employee(person: dict) -> dict:
    """Convert a prepared Person example to the Employee schema, keeping the key order."""
    renames = {"name": "full_name", "works_for": "employed_at"}
    result = {}
    for key, value in person.items():
        if key == "$schema":
            value = data.EMPLOYEE_SCHEMA_IRI
        elif key == "email" and isinstance(value, str) and not value.startswith("mailto:"):
            value = f"mailto:{value}"
        result[renames.get(key, key)] = value
    return result


def add_example(state: PlaygroundState, kind: str) -> PlaygroundState:
    """Add the next prepared example of kind "person" or "organisation" to the graph (step 6).

    The four editor documents collapse. A Person links to the newest example Organisation."""
    if kind not in EXAMPLE_KINDS:
        raise ValueError(f"unknown example kind: {kind}")
    number = next_example_number(state, kind)
    if not can_add_examples(state) or number is None:
        return state
    if kind == "organisation" and not state.example_ids("person"):
        return state
    doc_id = example_doc_id(kind, number)
    example = dict(data.example_documents(kind)[number - 1])
    if kind == "person":
        example["works_for"] = works_for_target(state)
        if state.example_ids("organisation"):
            example = _as_employee(example)
    text = documents.dump(example, "yaml")
    new = state.evolve(
        documents=state.documents.set(doc_id, text),
        formats=state.formats.set(doc_id, "yaml"),
        decorations=state.decorations.set(doc_id, ()),
        added_examples=state.added_examples + (doc_id,),
        expanded_editors=tuple(i for i in state.expanded_editors if i not in data.DOC_IDS),
    )
    if all(add_more_tasks(new)):
        return _with_step(state, new, STEP_ADD_MORE)
    return new.evolve(graph_message=None)


def edit_text(state: PlaygroundState, doc_id: str, text: str, decorations) -> PlaygroundState:
    """Store a keyboard edit. decorations are the color blocks that the browser sends back
    (tuples of start_line, end_line, color). They are stored as received, not recomputed."""
    blocks = tuple(tuple(b) for b in decorations)
    if text == state.text(doc_id) and blocks == state.blocks(doc_id):
        return state
    return state.with_document(doc_id, text, blocks).evolve(graph_message=None)


def switch_format(state: PlaygroundState, doc_id: str, fmt: str) -> PlaygroundState:
    """Convert a document to the other format and remove its color blocks (F-21).

    Nothing changes when the format is the same or the document has a syntax error."""
    if fmt == state.fmt(doc_id):
        return state
    try:
        data_ = documents.parse(state.text(doc_id), state.fmt(doc_id))
    except documents.DocumentError:
        return state
    return state.evolve(
        documents=state.documents.set(doc_id, documents.dump(data_, fmt)),
        formats=state.formats.set(doc_id, fmt),
        decorations=state.decorations.set(doc_id, ()),
        graph_message=None,
    )


def graph_edit(state: PlaygroundState, edit: dict) -> PlaygroundState:
    """Apply an edit from the graph. A rejected edit sets `graph_message` and nothing else."""
    new, _ = graph_model.apply_graph_edit(state, edit)
    return new
