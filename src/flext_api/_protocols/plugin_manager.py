"""Plugin manager shard.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import flext_web

import flext_api
from flext_api._protocols import FlextApiTypesProtocolPlugin

if TYPE_CHECKING:
    from collections.abc import MutableMapping


if TYPE_CHECKING:
    from flext_web import p


class FlextApiProtocolPluginManager:
    """Plugin manager shard for ``p.Api``."""

    class Manager:
        """Plugin manager for discovery, loading, and lifecycle management."""

        _loaded_plugins: MutableMapping[str, FlextApiTypesProtocolPlugin.Plugin]

        def __init__(self) -> None:
            """Initialize plugin manager."""
            self.logger = flext_web.u.fetch_logger(__name__)
            self._loaded_plugins = {}

        def resolve_plugin(
            self,
            plugin_name: str,
        ) -> p.Result[FlextApiTypesProtocolPlugin.Plugin]:
            """Get loaded plugin by name.

            Returns:
                The resulting ``p.Result[FlextApiTypesProtocolPlugin.Plugin]``.

            """
            if plugin_name not in self._loaded_plugins:
                return flext_api.r[FlextApiTypesProtocolPlugin.Plugin].fail(
                    f"Plugin '{plugin_name}' not loaded",
                )
            return flext_api.r[FlextApiTypesProtocolPlugin.Plugin].ok(
                self._loaded_plugins[plugin_name],
            )

        def resolve_plugins_by_type(
            self,
            plugin_type: type[FlextApiTypesProtocolPlugin.Plugin],
        ) -> Sequence[FlextApiTypesProtocolPlugin.Plugin]:
            """Get all loaded plugins of specific type.

            Returns:
                The resulting ``Sequence[FlextApiTypesProtocolPlugin.Plugin]``.

            """
            return [
                plugin
                for plugin in self._loaded_plugins.values()
                if issubclass(plugin.__class__, plugin_type)
            ]

        def list_loaded_plugins(self) -> Sequence[str]:
            """Get list of loaded plugin names.

            Returns:
                The resulting ``Sequence[str]``.

            """
            return list(self._loaded_plugins.keys())

        def load_plugin(
            self,
            plugin: FlextApiTypesProtocolPlugin.Plugin,
        ) -> p.Result[bool]:
            """Load and initialize a plugin.

            Returns:
                The resulting ``p.Result[bool]``.

            """
            if plugin.name in self._loaded_plugins:
                return flext_api.r[bool].fail(f"Plugin '{plugin.name}' already loaded")
            init_result = plugin.initialize()
            if init_result.failure:
                return flext_api.r[bool].fail(
                    f"Failed to initialize plugin '{plugin.name}': {init_result.error}",
                )
            self._loaded_plugins[plugin.name] = plugin
            self.logger.info("Loaded plugin: %s v%s", plugin.name, plugin.version)
            return flext_api.r[bool].ok(value=True)

        def shutdown_all(self) -> p.Result[bool]:
            """Shutdown and unload all plugins.

            Returns:
                The resulting ``p.Result[bool]``.

            """
            failed_plugins: Sequence[str] = [
                plugin_name
                for plugin_name in list(self._loaded_plugins.keys())
                if self.unload_plugin(plugin_name).failure
            ]
            if failed_plugins:
                return flext_api.r[bool].fail(
                    f"Failed to unload plugins: {', '.join(failed_plugins)}",
                )
            return flext_api.r[bool].ok(value=True)

        def unload_plugin(self, plugin_name: str) -> p.Result[bool]:
            """Unload and shutdown a plugin.

            Returns:
                The resulting ``p.Result[bool]``.

            """
            if plugin_name not in self._loaded_plugins:
                return flext_api.r[bool].fail(f"Plugin '{plugin_name}' not loaded")
            plugin = self._loaded_plugins[plugin_name]
            shutdown_result = plugin.shutdown()
            if shutdown_result.failure:
                return flext_api.r[bool].from_failure(shutdown_result)
            del self._loaded_plugins[plugin_name]
            self.logger.info("Unloaded plugin: %s", plugin_name)
            return flext_api.r[bool].ok(value=True)


__all__: list[str] = ["FlextApiProtocolPluginManager"]
