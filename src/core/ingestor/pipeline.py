"""Turn an input into a normalized record."""

from typing import NamedTuple


class Record(NamedTuple):
    source_id: str
    body: str


class Ingestor:
    """Normalize an input before it enters storage."""

    def normalize(self, source_id: str, content: bytes) -> Record:
        raise NotImplementedError
