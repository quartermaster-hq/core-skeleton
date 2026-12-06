"""Worker descriptions and an unimplemented registry contract."""

from abc import ABC, abstractmethod
from typing import NamedTuple


class Agent(NamedTuple):
    id: str
    abilities: frozenset[str]
    privacy_level: str


class AgentRegistry(ABC):
    """Look up registered workers; storage is left to an implementation."""

    def list_agents(self) -> list[Agent]:
        """Return known workers."""
        raise NotImplementedError

    list_agents = abstractmethod(list_agents)
