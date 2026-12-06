"""Provider-neutral plugin contract and local discovery."""

import importlib.util
from importlib.metadata import entry_points
from pathlib import Path
from typing import Any, Protocol


class Plugin(Protocol):
    """Named extension with a version, capabilities, and one operation."""

    name: str
    version: str
    capabilities: tuple[str, ...]

    def run(self, payload: Any) -> Any:
        """Process one input."""
        ...


class PluginRegistry:
    """Discover plugins from entry points or a trusted local folder."""

    def __init__(self) -> None:
        self._plugins: dict[str, Plugin] = {}

    def register(self, plugin: Plugin) -> None:
        """Validate and register one plugin."""
        if (
            not isinstance(getattr(plugin, "name", None), str)
            or not plugin.name
            or not isinstance(getattr(plugin, "version", None), str)
            or not plugin.version
            or not isinstance(getattr(plugin, "capabilities", None), tuple)
            or not all(isinstance(item, str) for item in plugin.capabilities)
            or not callable(getattr(plugin, "run", None))
        ):
            raise ValueError("invalid plugin")
        if plugin.name in self._plugins:
            raise ValueError(f"duplicate plugin: {plugin.name}")
        self._plugins[plugin.name] = plugin

    def discover(
        self,
        folder: str | Path | None = None,
        group: str = "core_skeleton.plugins",
    ) -> None:
        """Load installed entry points and optional local Python files."""
        for point in entry_points(group=group):
            loaded = point.load()
            self.register(loaded() if isinstance(loaded, type) else loaded)
        if folder is None:
            return
        for path in sorted(Path(folder).glob("*.py")):
            if path.name == "__init__.py":
                continue
            spec = importlib.util.spec_from_file_location(
                f"core_skeleton_local_{path.stem}", path
            )
            if spec is None or spec.loader is None:
                raise ImportError(path.name)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self.register(module.plugin)

    def list(self) -> list[Plugin]:
        """Return registered plugins in name order."""
        return [self._plugins[name] for name in sorted(self._plugins)]

    def get(self, name: str) -> Plugin | None:
        """Find one registered plugin."""
        return self._plugins.get(name)
