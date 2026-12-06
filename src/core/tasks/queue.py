"""Submit and retrieve units of work."""

from typing import NamedTuple


class Task(NamedTuple):
    id: str
    kind: str
    payload: dict


class TaskQueue:
    """Provide storage and ordering for pending tasks."""

    def submit(self, task: Task) -> None:
        raise NotImplementedError

    def next(self) -> Task | None:
        raise NotImplementedError
