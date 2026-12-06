"""Define a provider-neutral extension point."""

from typing import Protocol


class Connector(Protocol):
    """Read items from an external system."""

    def fetch(self, reference: str) -> bytes:
        ...


class PluginRegistry:
    """Find a connector by a generic kind."""

    def get(self, kind: str) -> Connector | None:
        raise NotImplementedError
