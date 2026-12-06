"""Policy matching and approval expiry checks."""

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import _support
from core.audit.log import AuditLog
from core.policy.gate import ApprovalGate


RULES = """
[[rules]]
actor = "operator"
action = "item.read"
resource = "public/*"
effect = "allow"

[[rules]]
actor = "operator"
action = "item.write"
resource = "*"
effect = "ask"
"""


class GateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        rules = self.root / "rules.toml"
        rules.write_text(RULES, encoding="utf-8")
        self.log = AuditLog(self.root / "audit.jsonl")
        self.now = [datetime(2026, 1, 1, tzinfo=timezone.utc)]
        self.gate = ApprovalGate(rules, self.log, clock=lambda: self.now[0])

    def test_allow_ask_and_default_deny_are_audited(self):
        self.assertEqual(self.gate.check("operator", "item.read", "public/a").effect, "allow")
        self.assertEqual(self.gate.check("operator", "item.write", "a").effect, "ask")
        self.assertEqual(self.gate.check("other", "item.read", "public/a").effect, "deny")
        self.assertEqual(self.log.verify().count, 3)

    def test_approval_and_expiry(self):
        self.gate.record_approval("reviewer", "operator", "item.write", "a", "approve", 60)
        self.assertEqual(self.gate.check("operator", "item.write", "a").effect, "allow")
        self.now[0] += timedelta(seconds=61)
        self.assertEqual(self.gate.check("operator", "item.write", "a").effect, "ask")

    def test_rejection_and_exact_scope(self):
        self.gate.record_approval("reviewer", "operator", "item.write", "a", "reject", 60)
        self.assertEqual(self.gate.check("operator", "item.write", "a").effect, "deny")
        self.assertEqual(self.gate.check("operator", "item.write", "b").effect, "ask")

    def test_expired_newer_record_does_not_revive_older_one(self):
        self.gate.record_approval("reviewer", "operator", "item.write", "a", "approve", 600)
        self.gate.record_approval("reviewer", "operator", "item.write", "a", "reject", 10)
        self.now[0] += timedelta(seconds=11)
        self.assertEqual(self.gate.check("operator", "item.write", "a").effect, "ask")

    def test_invalid_rule_and_approval(self):
        rules = self.root / "invalid.toml"
        rules.write_text('[[rules]]\neffect = "permit"\n', encoding="utf-8")
        with self.assertRaises(ValueError):
            ApprovalGate(rules, self.log)
        with self.assertRaises(ValueError):
            self.gate.record_approval("", "operator", "item.write", "a", "approve", 60)
