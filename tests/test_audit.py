"""Behavior checks for the event chain."""

import json
import tempfile
import unittest
from pathlib import Path

import _support
from core.audit.log import AuditLog


class AuditTests(unittest.TestCase):
    def test_chain_and_rotation(self):
        with tempfile.TemporaryDirectory() as root:
            log = AuditLog(Path(root) / "audit.jsonl", max_bytes=180)
            for index in range(4):
                log.append("example", {"number": index})
            self.assertEqual(log.verify().count, 4)
            self.assertTrue(log.verify().ok)
            self.assertTrue(list(Path(root).glob("audit.jsonl.*.jsonl")))

    def test_tamper_and_failed_append(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "audit.jsonl"
            log = AuditLog(path)
            log.append("example", {"value": "before"})
            record = json.loads(path.read_text(encoding="utf-8"))
            record["data"]["value"] = "after"
            path.write_text(json.dumps(record) + "\n", encoding="utf-8")
            self.assertFalse(log.verify().ok)
            with self.assertRaises(ValueError):
                log.append("example", {})

    def test_chain_break(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "audit.jsonl"
            log = AuditLog(path)
            log.append("example", {})
            record = json.loads(path.read_text(encoding="utf-8"))
            record["prev_hash"] = "x" * 64
            path.write_text(json.dumps(record) + "\n", encoding="utf-8")
            self.assertIn("chain break", log.verify().error)
