"""Unimplemented worker routing contract."""

from abc import ABC, abstractmethod
from .registry import Agent


class AgentRouter(ABC):
    """Select a worker using ability and privacy requirements."""

    def choose(
        self, candidates: list[Agent], ability: str, privacy_level: str
    ) -> Agent | None:
        """Return an eligible worker."""
        raise NotImplementedError

    choose = abstractmethod(choose)
