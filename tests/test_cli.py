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
