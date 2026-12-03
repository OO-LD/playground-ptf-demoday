"""Guide of the playground: which step comes next, derived from the state.

The texts are in data/guide.yaml. The next step is the first step of the walkthrough that is not
in `completed_steps`, so the guide follows Undo and Reset without extra state.
"""

from dataclasses import dataclass

from .. import data
from . import documents
from .state import (
    STEP_ADD_MORE,
    STEP_AGE_FIXED,
    STEP_CONTEXT,
    STEP_JSON_SCHEMA,
    STEP_LINK_BOTH,
    STEP_SCHEMA_REFERENCE,
    STEP_SECOND_NODE,
    PlaygroundState,
)

STEP_COUNT = 6
# Order of the walkthrough.
WALKTHROUGH = (STEP_SCHEMA_REFERENCE, STEP_JSON_SCHEMA, STEP_CONTEXT, STEP_SECOND_NODE, STEP_LINK_BOTH, STEP_ADD_MORE)
PRIMER = "primer"  # optional card before step 1, never the next step
DONE = "done"


@dataclass(frozen=True)
class Guide:
    key: str  # a step name, PRIMER or DONE
    step: int | None
    title: str
    click: str
    observe: str
    controls: tuple[str, ...]
    # (text, done) for a checklist, done is None for a list without check marks
    tasks: tuple[tuple[str, bool | None], ...] = ()
    # only the primer: a paragraph and (title, items) sections
    intro: str = ""
    sections: tuple[tuple[str, tuple[str, ...]], ...] = ()

    @property
    def heading(self) -> str:
        if self.step is None:
            return self.title
        if self.step == 0:
            return f"Step 0 (optional): {self.title}"
        return f"Step {self.step} of {STEP_COUNT}: {self.title}"


def _step_completed(state: PlaygroundState, step: str) -> bool:
    """Step 2 needs the snippet and the fixed age. The other steps need their own name."""
    if step == STEP_JSON_SCHEMA:
        return step in state.completed_steps and STEP_AGE_FIXED in state.completed_steps
    return step in state.completed_steps


def next_key(state: PlaygroundState) -> str:
    """Name of the first step that is not completed, or DONE. Never PRIMER."""
    return next((s for s in WALKTHROUGH if not _step_completed(state, s)), DONE)


def _example_schema(state: PlaygroundState, doc_id: str) -> str | None:
    try:
        value = documents.parse(state.text(doc_id), state.fmt(doc_id)).get("$schema")
    except (documents.DocumentError, AttributeError, KeyError):
        return None
    return value if isinstance(value, str) else None


def json_schema_tasks(state: PlaygroundState) -> tuple[bool, bool]:
    """Sub-tasks of step 2: the snippet is inserted, and the age is fixed."""
    return (STEP_JSON_SCHEMA in state.completed_steps, STEP_AGE_FIXED in state.completed_steps)


def add_more_tasks(state: PlaygroundState) -> tuple[bool, bool, bool]:
    """Sub-tasks of step 6, derived from the added examples: a Person with the Person schema,
    an Organisation, and a Person with the Employee schema."""
    persons = [_example_schema(state, i) for i in state.example_ids("person") if i in state.documents]
    organisations = [i for i in state.example_ids("organisation") if i in state.documents]
    return (
        data.PERSON_SCHEMA_IRI in persons,
        bool(organisations),
        data.EMPLOYEE_SCHEMA_IRI in persons,
    )


CARD_ORDER = (PRIMER,) + WALKTHROUGH + (DONE,)  # the cards that the guide panel can browse


def guide_for(state: PlaygroundState, key: str | None = None) -> Guide:
    """The card of the next step, or the card of `key` (a step name, PRIMER or DONE) when given."""
    key = key or next_key(state)
    texts = data.guide()
    entry = texts[key] if key in (PRIMER, DONE) else texts["steps"][key]
    controls = tuple(entry["control"])
    task_texts = tuple(" ".join(t.split()) for t in entry.get("tasks", ()))
    if key == STEP_JSON_SCHEMA:
        tasks = tuple(zip(task_texts, json_schema_tasks(state)))
    elif key == STEP_ADD_MORE:
        flags = add_more_tasks(state)
        tasks = tuple(zip(task_texts, flags))
        # highlight follows the first open sub-task: Person, Organisation, Person
        controls = ("add_organisation",) if flags[0] and not flags[1] else ("add_person",)
    else:
        tasks = tuple((t, None) for t in task_texts)
    return Guide(
        key=key,
        step=entry["step"],
        title=entry["title"],
        click=" ".join(entry.get("click", "").split()),
        observe=" ".join(entry.get("observe", "").split()),
        controls=controls,
        tasks=tasks,
        intro=" ".join(entry.get("intro", "").split()),
        sections=tuple((s["title"], tuple(s["items"])) for s in entry.get("sections", ())),
    )


def completed_step_numbers(state: PlaygroundState) -> frozenset[int]:
    """Numbers 1 to 6 of the completed steps."""
    numbers = {1: STEP_SCHEMA_REFERENCE, 2: STEP_JSON_SCHEMA, 3: STEP_CONTEXT, 4: STEP_SECOND_NODE, 5: STEP_LINK_BOTH, 6: STEP_ADD_MORE}
    return frozenset(n for n, name in numbers.items() if _step_completed(state, name))
