"""Example plugin that returns its input unchanged."""

from typing import Any


class EchoPlugin:
    """Demonstrate the local plugin interface."""

    name = "echo"
    version = "0.1.0"
    capabilities = ("echo",)

    def run(self, payload: Any) -> Any:
        """Return the supplied value."""
        return payload


plugin = EchoPlugin()
