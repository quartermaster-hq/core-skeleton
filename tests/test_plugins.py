"""Plugin registration and discovery checks."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import _support
from core.connectors.plugin import PluginRegistry


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class PluginTests(unittest.TestCase):
    def test_folder_discovery_and_echo(self):
        registry = PluginRegistry()
        registry.discover(EXAMPLES, group="unused.example.group")
        self.assertEqual([item.name for item in registry.list()], ["echo"])
        self.assertEqual(registry.get("echo").run({"sample": 1}), {"sample": 1})
        with self.assertRaises(ValueError):
            registry.discover(EXAMPLES, group="unused.example.group")

    def test_entry_point_discovery(self):
        class Example:
            name = "entry"
            version = "1"
            capabilities = ("sample",)

            def run(self, payload):
                return payload

        class Point:
            def load(self):
                return Example

        with patch("core.connectors.plugin.entry_points", return_value=[Point()]):
            registry = PluginRegistry()
            registry.discover()
        self.assertEqual(registry.get("entry").run("value"), "value")

    def test_invalid_plugin(self):
        with self.assertRaises(ValueError):
            PluginRegistry().register(object())
