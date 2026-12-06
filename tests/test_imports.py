"""Verify that every public skeleton module imports."""

import importlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


MODULES = (
    "core",
    "core.policy",
    "core.policy.gate",
    "core.tasks",
    "core.tasks.queue",
    "core.agents",
    "core.agents.registry",
    "core.agents.routing",
    "core.memory",
    "core.memory.store",
    "core.library",
    "core.library.store",
    "core.ingestor",
    "core.ingestor.pipeline",
    "core.connectors",
    "core.connectors.plugin",
    "core.audit",
    "core.audit.log",
)


class ImportTests(unittest.TestCase):
    def test_all_modules_import(self):
        for name in MODULES:
            with self.subTest(module=name):
                self.assertIsNotNone(importlib.import_module(name))


if __name__ == "__main__":
    unittest.main()
