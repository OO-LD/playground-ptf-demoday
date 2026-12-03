"""Immutable playground state and the initial state.

The text of the documents is the source of truth. All containers are immutable and the state
compares and hashes by value, so a controller can test `new == old`.
"""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace

from .. import data

Block = tuple[int, int, str]

# Step names stored in PlaygroundState.completed_steps
STEP_SCHEMA_REFERENCE = "schema_reference"
STEP_CONTEXT = "context"
STEP_JSON_SCHEMA = "json_schema"
STEP_SECOND_NODE = "second_node"
STEP_LINK_BOTH = "link_both"
STEP_ADD_MORE = "add_more"
# Marker for the age exercise of step 2. Sticky: set once the Person instance is valid against the Person schema.
STEP_AGE_FIXED = "age_fixed"

EDITOR_DOC_IDS = data.DOC_IDS


class FrozenDict(Mapping):
    """Read-only mapping that compares and hashes by content. Values must be hashable."""

    __slots__ = ("_d", "_hash")

    def __init__(self, items=()):
        object.__setattr__(self, "_d", dict(items))
        object.__setattr__(self, "_hash", None)

    def __setattr__(self, name, value):
        raise AttributeError("FrozenDict is read-only")

    def __getitem__(self, key):
        return self._d[key]

    def __iter__(self) -> Iterator:
        return iter(self._d)

    def __len__(self) -> int:
        return len(self._d)

    def __eq__(self, other) -> bool:
        return isinstance(other, Mapping) and self._d == dict(other)

    def __hash__(self) -> int:
        if self._hash is None:
            object.__setattr__(self, "_hash", hash(frozenset(self._d.items())))
        return self._hash

    def __repr__(self) -> str:
        return f"FrozenDict({self._d!r})"

    def set(self, key, value) -> "FrozenDict":
        return FrozenDict({**self._d, key: value})

    def without(self, key) -> "FrozenDict":
        return FrozenDict({k: v for k, v in self._d.items() if k != key})


@dataclass(frozen=True)
class PlaygroundState:
    """All data that Undo and Reset cover.

    documents          doc id -> text, for the editor documents and the added example documents
    formats            doc id -> "yaml" or "json"
    decorations        doc id -> tuple of color blocks (start_line, end_line, color), 1-based
    visible_editors    ids of the editors that are shown
    expanded_editors   ids of the editors that are expanded
    expanded_snippets  ids of the snippet cards that are expanded ("Insert snippet to schema" collapses its card)
    completed_steps    names of the completed steps (STEP_* constants)
    added_examples     ids of the added example documents, in the order of addition
    graph_message      reason of the last rejected graph edit, or None
    """

    documents: FrozenDict
    formats: FrozenDict
    decorations: FrozenDict
    visible_editors: tuple[str, ...]
    expanded_editors: tuple[str, ...]
    completed_steps: frozenset[str] = frozenset()
    added_examples: tuple[str, ...] = ()
    graph_message: str | None = None
    expanded_snippets: tuple[str, ...] = ()

    def text(self, doc_id: str) -> str:
        return self.documents[doc_id]

    def fmt(self, doc_id: str) -> str:
        return self.formats.get(doc_id, "yaml")

    def blocks(self, doc_id: str) -> tuple[Block, ...]:
        return self.decorations.get(doc_id, ())

    def evolve(self, **changes) -> "PlaygroundState":
        return replace(self, **changes)

    def with_document(self, doc_id: str, text: str, blocks=None) -> "PlaygroundState":
        """New state with another text. blocks None keeps the color blocks of the document."""
        changes = {"documents": self.documents.set(doc_id, text)}
        if blocks is not None:
            changes["decorations"] = self.decorations.set(doc_id, tuple(tuple(b) for b in blocks))
        return self.evolve(**changes)

    def example_ids(self, kind: str) -> tuple[str, ...]:
        """Ids of the added examples of kind "person" or "organisation"."""
        prefix = f"{kind}_example_"
        return tuple(i for i in self.added_examples if i.startswith(prefix))


def example_doc_id(kind: str, number: int) -> str:
    return f"{kind}_example_{number}"


def initial_state() -> PlaygroundState:
    docs = {doc_id: data.document_text(doc_id) for doc_id in (*data.DOC_IDS, *data.SCHEMA_ONLY_DOC_IDS)}
    return PlaygroundState(
        documents=FrozenDict(docs),
        formats=FrozenDict({doc_id: "yaml" for doc_id in docs}),
        decorations=FrozenDict({doc_id: () for doc_id in docs}),
        visible_editors=("person_instance", "person_schema"),
        expanded_editors=("person_instance",),
    )
