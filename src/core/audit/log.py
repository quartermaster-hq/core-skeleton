"""Record noteworthy decisions and actions."""

from typing import NamedTuple


class AuditEvent(NamedTuple):
    actor: str
    action: str
    outcome: str


class AuditLog:
    """Append events to an audit trail."""

    def append(self, event: AuditEvent) -> None:
        raise NotImplementedError
