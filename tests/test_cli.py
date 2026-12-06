"""Smoke checks for the command entry point."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import _support
from core.cli import main


class CliTests(unittest.TestCase):
    def test_commands(self):
        with tempfile.TemporaryDirectory() as root:
            base = Path(root)
            rules = base / "rules.toml"
            rules.write_text('[[rules]]\nactor = "*"\naction = "*"\nresource = "*"\neffect = "ask"\n', encoding="utf-8")
            common = ["--data-dir", str(base / "data")]

            def invoke(*args):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    result = main([*common, *args])
                return result, json.loads(output.getvalue())

            code, decision = invoke(
                "gate", "check", "--rules", str(rules),
                "--actor", "sample", "--action", "read", "--resource", "item"
            )
            self.assertEqual(code, 0)
            self.assertEqual(decision["effect"], "ask")
            _, card = invoke("queue", "add", "--title", "Example")
            _, cards = invoke("queue", "list", "--state", "ready")
            self.assertEqual(cards[0]["id"], card["id"])
            _, claimed = invoke("queue", "claim", card["id"])
            self.assertEqual(claimed["state"], "claimed")
            _, verification = invoke("audit", "verify")
            self.assertTrue(verification["ok"])
            examples = Path(__file__).resolve().parents[1] / "examples"
            _, plugins = invoke("plugins", "list", "--folder", str(examples))
            self.assertEqual(plugins[0]["name"], "echo")

    def test_optional_queue_gate(self):
        with tempfile.TemporaryDirectory() as root:
            base = Path(root)
            data = base / "data"
            rules = base / "rules.toml"
            rules.write_text(
                '[[rules]]\nactor = "sample"\naction = "queue.add"\n'
                'resource = "queue"\neffect = "ask"\n',
                encoding="utf-8",
            )

            def invoke(*args):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    result = main(["--data-dir", str(data), *args])
                return result, json.loads(output.getvalue())

            options = ("--gate", "--actor", "sample", "--rules", str(rules))
            code, response = invoke("queue", "add", *options, "--title", "Example")
            self.assertEqual(code, 2)
            self.assertEqual(response["effect"], "ask")
            self.assertFalse((data / "tasks").exists())

            invoke(
                "gate", "approve", "--rules", str(rules), "--who", "reviewer",
                "--actor", "sample", "--action", "queue.add",
                "--resource", "queue", "--decision", "approve", "--ttl", "60"
            )
            code, card = invoke("queue", "add", *options, "--title", "Example")
            self.assertEqual(code, 0)
            self.assertEqual(card["state"], "ready")

            allow = base / "allow.toml"
            allow.write_text(
                '[[rules]]\nactor = "sample"\naction = "queue.*"\n'
                'resource = "*"\neffect = "allow"\n',
                encoding="utf-8",
            )
            allowed = ("--gate", "--actor", "sample", "--rules", str(allow))
            _, cards = invoke("queue", "list", *allowed)
            self.assertEqual(cards[0]["id"], card["id"])
            _, claimed = invoke("queue", "claim", *allowed, card["id"])
            self.assertEqual(claimed["state"], "claimed")
            _, reviewed = invoke("queue", "move", *allowed, card["id"], "review")
            self.assertEqual(reviewed["state"], "review")
            self.assertTrue((data / "audit.jsonl").exists())
