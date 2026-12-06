"""Unimplemented input normalization contract."""

from abc import ABC, abstractmethod
from typing import NamedTuple


class Record(NamedTuple):
    source_id: str
    body: str


class Ingestor(ABC):
    """Normalize an input before it enters storage."""

    def normalize(self, source_id: str, content: bytes) -> Record:
        """Produce a normalized record."""
        raise NotImplementedError

    normalize = abstractmethod(normalize)
