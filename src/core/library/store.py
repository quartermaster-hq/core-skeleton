"""File and locate generic library items."""

from typing import NamedTuple


class LibraryItem(NamedTuple):
    id: str
    category: str
    content: str


class LibraryStore:
    """Provide item filing and retrieval."""

    def file(self, item: LibraryItem) -> None:
        raise NotImplementedError

    def find(self, item_id: str) -> LibraryItem | None:
        raise NotImplementedError
