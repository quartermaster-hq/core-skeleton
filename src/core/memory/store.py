"""Store and retrieve generic notes."""

from typing import NamedTuple


class Note(NamedTuple):
    id: str
    text: str


class MemoryStore:
    """Provide note persistence and lookup."""

    def put(self, note: Note) -> None:
        raise NotImplementedError

    def get(self, note_id: str) -> Note | None:
        raise NotImplementedError
