"""Guide of the playground: which step comes next, derived from the state.

The texts are in data/guide.yaml. The next step is the first step of the walkthrough that is not
in `completed_steps`, so the guide follows Undo and Reset without extra state.
"""

from dataclasses import dataclass

from .. import data
from .state import (
    STEP_CONTEXT,
    STEP_JSON_SCHEMA,
    STEP_LINK_BOTH,
    STEP_SCHEMA_REFERENCE,
    STEP_SECOND_NODE,
    PlaygroundState,
)

STEP_COUNT = 4
# Order of the walkthrough. Step 4 has two controls.
WALKTHROUGH = (STEP_SCHEMA_REFERENCE, STEP_CONTEXT, STEP_JSON_SCHEMA, STEP_SECOND_NODE, STEP_LINK_BOTH)
DONE = "done"


@dataclass(frozen=True)
class Guide:
    key: str  # a step name, or DONE
    step: int | None
    title: str
    click: str
    observe: str
    controls: tuple[str, ...]

    @property
    def heading(self) -> str:
        if self.step is None:
            return self.title
        return f"Step {self.step} of {STEP_COUNT}: {self.title}"


def next_key(state: PlaygroundState) -> str:
    """Name of the first step that is not completed, or DONE."""
    return next((s for s in WALKTHROUGH if s not in state.completed_steps), DONE)


def guide_for(state: PlaygroundState) -> Guide:
    key = next_key(state)
    texts = data.guide()
    entry = texts[DONE] if key == DONE else texts["steps"][key]
    return Guide(
        key=key,
        step=entry["step"],
        title=entry["title"],
        click=" ".join(entry["click"].split()),
        observe=" ".join(entry["observe"].split()),
        controls=tuple(entry["control"]),
    )


def completed_step_numbers(state: PlaygroundState) -> frozenset[int]:
    """Numbers 1 to 4 of the completed steps. Step 4 is completed by "Link both"."""
    numbers = {1: STEP_SCHEMA_REFERENCE, 2: STEP_CONTEXT, 3: STEP_JSON_SCHEMA, 4: STEP_LINK_BOTH}
    return frozenset(n for n, name in numbers.items() if name in state.completed_steps)
