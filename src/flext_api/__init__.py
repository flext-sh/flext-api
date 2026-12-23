# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Api package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_web import d, e, h, r, x

    from flext_api.__version__ import (
        FlextApiVersion,
        __author__,
        __author_email__,
        __description__,
        __license__,
        __title__,
        __url__,
        __version__,
        __version_info__,
    )
    from flext_api._config import FlextApiConfig, config
    from flext_api._settings import FlextApiSettings, settings
    from flext_api.api import FlextApi, FlextApiAsyncClient, FlextApiClient, api
    from flext_api.base import FlextApiServiceBase, s
    from flext_api.cli import FlextApiCli, main
    from flext_api.config_namespace import FlextApiConfigNamespace
    from flext_api.constants import FlextApiConstants, c
    from flext_api.models import FlextApiModels, FlextApiModelsConfig, m
    from flext_api.protocols import FlextApiProtocols, FlextApiProtocolsTransports, p
    from flext_api.transport import FlextApiTransport
    from flext_api.typings import FlextApiTypes, t
    from flext_api.utilities import FlextApiUtilities, u


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextApi": ".api",
    "FlextApiAsyncClient": ".api",
    "FlextApiCli": ".cli",
    "FlextApiClient": ".api",
    "FlextApiConfig": "._config",
    "FlextApiConfigNamespace": ".config_namespace",
    "FlextApiConstants": ".constants",
    "FlextApiModels": ".models",
    "FlextApiModelsConfig": ".models",
    "FlextApiProtocols": ".protocols",
    "FlextApiProtocolsTransports": ".protocols",
    "FlextApiServiceBase": ".base",
    "FlextApiSettings": "._settings",
    "FlextApiTransport": ".transport",
    "FlextApiTypes": ".typings",
    "FlextApiUtilities": ".utilities",
    "FlextApiVersion": ".__version__",
    "__author__": ".__version__",
    "__author_email__": ".__version__",
    "__description__": ".__version__",
    "__license__": ".__version__",
    "__title__": ".__version__",
    "__url__": ".__version__",
    "__version__": ".__version__",
    "__version_info__": ".__version__",
    "api": ".api",
    "c": ".constants",
    "config": "._config",
    "d": "flext_web",
    "e": "flext_web",
    "h": "flext_web",
    "m": ".models",
    "main": ".cli",
    "p": ".protocols",
    "r": "flext_web",
    "s": ".base",
    "settings": "._settings",
    "t": ".typings",
    "u": ".utilities",
    "x": "flext_web",
}
__all__ = (
    "FlextApi",
    "FlextApiAsyncClient",
    "FlextApiCli",
    "FlextApiClient",
    "FlextApiConfig",
    "FlextApiConfigNamespace",
    "FlextApiConstants",
    "FlextApiModels",
    "FlextApiModelsConfig",
    "FlextApiProtocols",
    "FlextApiProtocolsTransports",
    "FlextApiServiceBase",
    "FlextApiSettings",
    "FlextApiTransport",
    "FlextApiTypes",
    "FlextApiUtilities",
    "FlextApiVersion",
    "__author__",
    "__author_email__",
    "__description__",
    "__license__",
    "__title__",
    "__url__",
    "__version__",
    "__version_info__",
    "api",
    "c",
    "config",
    "d",
    "e",
    "h",
    "m",
    "main",
    "p",
    "r",
    "s",
    "settings",
    "t",
    "u",
    "x",
)

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
