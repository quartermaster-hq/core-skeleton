"""File-backed task cards with atomic state moves and per-task locks."""

import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple


STATES = ("ready", "claimed", "review", "accepted", "parked")
MOVES = {
    "ready": {"claimed"},
    "claimed": {"review"},
    "review": {"accepted", "parked"},
}


class LockBusy(RuntimeError):
    """A task is currently locked by another operation."""


class TaskCard(NamedTuple):
    """A task loaded from a Markdown card."""

    id: str
    title: str
    body: str
    state: str
    created_at: str


class TaskQueue:
    """Store cards in state directories under one root."""

    def __init__(self, root: str | Path, stale_lock_seconds: float = 30) -> None:
        if stale_lock_seconds <= 0:
            raise ValueError("stale_lock_seconds must be positive")
        self.root = Path(root)
        self.stale_lock_seconds = stale_lock_seconds
        for state in STATES:
            (self.root / state).mkdir(parents=True, exist_ok=True)
        (self.root / "locks").mkdir(parents=True, exist_ok=True)

    def add(self, title: str, body: str = "") -> TaskCard:
        """Create a ready card through a temporary file and atomic rename."""
        if not title or "\n" in title or "\r" in title:
            raise ValueError("title must be one nonempty line")
        task_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()
        card = TaskCard(task_id, title, body, "ready", created_at)
        destination = self.root / "ready" / f"{task_id}.md"
        temporary = destination.with_suffix(".tmp")
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(_render(card))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
        return card

    def claim(self, task_id: str) -> TaskCard:
        """Move a ready card to claimed; only one caller can do so."""
        return self.move(task_id, "claimed")

    def move(self, task_id: str, target: str) -> TaskCard:
        """Perform one allowed state transition under a task lock."""
        _validate_id(task_id)
        if target not in STATES:
            raise ValueError("unknown state")
        lock_path = self._acquire(task_id)
        try:
            source_state, source = self._locate(task_id)
            if target not in MOVES.get(source_state, set()):
                raise ValueError(f"cannot move {source_state} to {target}")
            destination = self.root / target / source.name
            os.replace(source, destination)
            return _parse(destination, target)
        finally:
            lock_path.unlink(missing_ok=True)

    def list(self, state: str | None = None) -> list[TaskCard]:
        """List cards in one state or all states."""
        if state is not None and state not in STATES:
            raise ValueError("unknown state")
        result = []
        for name in (state,) if state else STATES:
            for path in sorted((self.root / name).glob("*.md")):
                result.append(_parse(path, name))
        return result

    def _locate(self, task_id: str) -> tuple[str, Path]:
        matches = [
            (state, self.root / state / f"{task_id}.md")
            for state in STATES
            if (self.root / state / f"{task_id}.md").exists()
        ]
        if len(matches) != 1:
            raise FileNotFoundError(task_id)
        return matches[0]

    def _acquire(self, task_id: str) -> Path:
        path = self.root / "locks" / f"{task_id}.lock"
        for _ in range(3):
            try:
                descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                try:
                    os.write(descriptor, str(time.time()).encode("ascii"))
                finally:
                    os.close(descriptor)
                return path
            except FileExistsError:
                try:
                    age = time.time() - path.stat().st_mtime
                except FileNotFoundError:
                    continue
                if age <= self.stale_lock_seconds:
                    raise LockBusy(task_id)
                path.unlink(missing_ok=True)
        raise LockBusy(task_id)


def _validate_id(task_id: str) -> None:
    try:
        if str(uuid.UUID(task_id)) != task_id:
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise ValueError("invalid task id") from None


def _render(card: TaskCard) -> str:
    return (
        "---\n"
        f"id: {json.dumps(card.id)}\n"
        f"title: {json.dumps(card.title)}\n"
        f"created_at: {json.dumps(card.created_at)}\n"
        "---\n"
        f"{card.body}"
    )


def _parse(path: Path, state: str) -> TaskCard:
    text = path.read_text(encoding="utf-8")
    parts = text.split("---\n", 2)
    if len(parts) != 3 or parts[0] != "":
        raise ValueError(f"invalid task card: {path.name}")
    fields: dict[str, str] = {}
    for line in parts[1].splitlines():
        key, separator, value = line.partition(": ")
        if not separator or key not in {"id", "title", "created_at"}:
            raise ValueError(f"invalid task card: {path.name}")
        fields[key] = json.loads(value)
    if set(fields) != {"id", "title", "created_at"} or fields["id"] != path.stem:
        raise ValueError(f"invalid task card: {path.name}")
    return TaskCard(fields["id"], fields["title"], parts[2], state, fields["created_at"])
