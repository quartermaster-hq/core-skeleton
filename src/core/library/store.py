"""Unimplemented library filing contract."""

from abc import ABC, abstractmethod
from typing import NamedTuple


class LibraryItem(NamedTuple):
    id: str
    category: str
    content: str


class LibraryStore(ABC):
    """Provide item filing and retrieval."""

    def file(self, item: LibraryItem) -> None:
        """File an item."""
        raise NotImplementedError

    def find(self, item_id: str) -> LibraryItem | None:
        """Return one item."""
        raise NotImplementedError

    file = abstractmethod(file)
    find = abstractmethod(find)
