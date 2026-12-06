"""Choose a worker using ability and privacy requirements."""

from .registry import Agent


class AgentRouter:
    """Select an eligible worker for a task."""

    def choose(
        self, candidates: list[Agent], ability: str, privacy_level: str
    ) -> Agent | None:
        raise NotImplementedError
