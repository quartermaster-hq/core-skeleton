"""Task lifecycle and lock checks."""

import os
import tempfile
import time
import unittest
from pathlib import Path

import _support
from core.tasks.queue import LockBusy, TaskQueue


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.queue = TaskQueue(self.temp.name, stale_lock_seconds=1)

    def test_lifecycle_and_card(self):
        card = self.queue.add("Sample", "Body text")
        path = Path(self.temp.name) / "ready" / f"{card.id}.md"
        self.assertTrue(path.read_text(encoding="utf-8").startswith("---\n"))
        self.assertEqual(self.queue.claim(card.id).state, "claimed")
        self.assertEqual(self.queue.move(card.id, "review").state, "review")
        self.assertEqual(self.queue.move(card.id, "accepted").state, "accepted")
        self.assertEqual(self.queue.list("accepted")[0].body, "Body text")
        with self.assertRaises(ValueError):
            self.queue.claim(card.id)

    def test_lock_contention_and_stale_lock(self):
        card = self.queue.add("Sample")
        lock = Path(self.temp.name) / "locks" / f"{card.id}.lock"
        lock.write_text("held", encoding="utf-8")
        with self.assertRaises(LockBusy):
            self.queue.claim(card.id)
        old = time.time() - 5
        os.utime(lock, (old, old))
        self.assertEqual(self.queue.claim(card.id).state, "claimed")
        self.assertFalse(lock.exists())

    def test_invalid_transition_and_title(self):
        card = self.queue.add("Sample")
        with self.assertRaises(ValueError):
            self.queue.move(card.id, "accepted")
        with self.assertRaises(ValueError):
            self.queue.add("two\nlines")
