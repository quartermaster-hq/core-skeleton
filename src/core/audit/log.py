"""Append-only event log with a verifiable chain across rotated files."""

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, NamedTuple


class Verification(NamedTuple):
    """Result of checking the complete event chain."""

    ok: bool
    count: int
    error: str = ""


class AuditLog:
    """Persist ordered JSONL events and verify their hashes."""

    def __init__(self, path: str | Path, max_bytes: int = 1_000_000) -> None:
        if max_bytes < 1:
            raise ValueError("max_bytes must be positive")
        self.path = Path(path)
        self.max_bytes = max_bytes
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_path = self.path.with_name(self.path.name + ".lock")

    def _files(self) -> list[Path]:
        rotated = sorted(self.path.parent.glob(self.path.name + ".*.jsonl"))
        return rotated + ([self.path] if self.path.exists() else [])

    def entries(self) -> list[dict[str, Any]]:
        """Read events in chain order."""
        result: list[dict[str, Any]] = []
        for path in self._files():
            with path.open("r", encoding="utf-8") as stream:
                for line in stream:
                    result.append(json.loads(line))
        return result

    def verify(self) -> Verification:
        """Detect edits, reordering, and breaks between rotated files."""
        previous = "0" * 64
        count = 0
        try:
            for path in self._files():
                with path.open("r", encoding="utf-8") as stream:
                    for number, line in enumerate(stream, 1):
                        entry = json.loads(line)
                        supplied = entry.get("hash")
                        if entry.get("prev_hash") != previous:
                            return Verification(False, count, f"{path.name}:{number}: chain break")
                        content = {key: value for key, value in entry.items() if key != "hash"}
                        expected = hashlib.sha256(_canonical(content)).hexdigest()
                        if supplied != expected:
                            return Verification(False, count, f"{path.name}:{number}: hash mismatch")
                        previous = supplied
                        count += 1
        except (OSError, ValueError, TypeError) as error:
            return Verification(False, count, str(error))
        return Verification(True, count)

    def append(self, kind: str, data: dict[str, Any]) -> dict[str, Any]:
        """Add one event after checking the existing chain."""
        self._lock()
        try:
            check = self.verify()
            if not check.ok:
                raise ValueError(f"audit verification failed: {check.error}")
            existing = self.entries()
            previous = existing[-1]["hash"] if existing else "0" * 64
            entry: dict[str, Any] = {
                "time": datetime.now(timezone.utc).isoformat(),
                "kind": kind,
                "data": data,
                "prev_hash": previous,
            }
            entry["hash"] = hashlib.sha256(_canonical(entry)).hexdigest()
            line = _canonical(entry) + b"\n"
            if self.path.exists() and self.path.stat().st_size + len(line) > self.max_bytes:
                self._rotate()
            with self.path.open("ab") as stream:
                stream.write(line)
                stream.flush()
                os.fsync(stream.fileno())
            return entry
        finally:
            self.lock_path.unlink(missing_ok=True)

    def _rotate(self) -> None:
        indexes = [
            int(path.name[len(self.path.name) + 1 : -6])
            for path in self.path.parent.glob(self.path.name + ".*.jsonl")
            if path.name[len(self.path.name) + 1 : -6].isdigit()
        ]
        next_index = max(indexes, default=0) + 1
        destination = self.path.with_name(f"{self.path.name}.{next_index:06d}.jsonl")
        os.replace(self.path, destination)

    def _lock(self) -> None:
        deadline = time.monotonic() + 5
        while True:
            try:
                descriptor = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(descriptor)
                return
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise TimeoutError("audit log is busy")
                time.sleep(0.01)


def _canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )
