"""Unimplemented note storage contract."""

from abc import ABC, abstractmethod
from typing import NamedTuple


class Note(NamedTuple):
    id: str
    text: str


class MemoryStore(ABC):
    """Provide note persistence and lookup."""

    def put(self, note: Note) -> None:
        """Persist a note."""
        raise NotImplementedError

    def get(self, note_id: str) -> Note | None:
        """Return one note."""
        raise NotImplementedError

    put = abstractmethod(put)
    get = abstractmethod(get)
