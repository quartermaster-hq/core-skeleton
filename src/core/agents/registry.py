"""Describe available workers without binding to a provider."""

from typing import NamedTuple


class Agent(NamedTuple):
    id: str
    abilities: frozenset[str]
    privacy_level: str


class AgentRegistry:
    """Look up registered workers."""

    def list_agents(self) -> list[Agent]:
        raise NotImplementedError
