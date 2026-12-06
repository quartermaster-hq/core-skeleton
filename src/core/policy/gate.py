"""Decide whether an action needs approval before execution."""

from typing import NamedTuple


class Decision(NamedTuple):
    allowed: bool
    reason: str = ""


class ApprovalGate:
    """Evaluate a proposed action against a supplied policy."""

    def check(self, actor: str, action: str, resource: str) -> Decision:
        raise NotImplementedError
