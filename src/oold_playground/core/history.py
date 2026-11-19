"""Undo stack with a limit."""

from .state import PlaygroundState

LIMIT = 50


class History:
    """Stores the states from before each change. There is no redo."""

    def __init__(self, limit: int = LIMIT):
        self._limit = limit
        self._states: list[PlaygroundState] = []

    def push(self, state: PlaygroundState) -> None:
        """Store the state before a change. The oldest state is dropped beyond the limit."""
        self._states.append(state)
        if len(self._states) > self._limit:
            del self._states[0]

    def undo(self) -> PlaygroundState:
        """Remove and return the most recent stored state. Raises IndexError when empty."""
        return self._states.pop()

    def clear(self) -> None:
        self._states.clear()

    @property
    def can_undo(self) -> bool:
        return bool(self._states)

    def __len__(self) -> int:
        return len(self._states)
