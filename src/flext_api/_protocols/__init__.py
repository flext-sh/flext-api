# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Api. Protocols package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_api._protocols.config import FlextApiProtocolsConfig
    from flext_api._protocols.ports import FlextApiProtocolsPorts
    from flext_api._protocols.request import FlextApiProtocolsRequest
    from flext_api._protocols.response import FlextApiProtocolsResponse
    from flext_api._protocols.transports import FlextApiProtocolsTransports


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextApiProtocolsConfig": ".config",
    "FlextApiProtocolsPorts": ".ports",
    "FlextApiProtocolsRequest": ".request",
    "FlextApiProtocolsResponse": ".response",
    "FlextApiProtocolsTransports": ".transports",
}
__all__ = (
    "FlextApiProtocolsConfig",
    "FlextApiProtocolsPorts",
    "FlextApiProtocolsRequest",
    "FlextApiProtocolsResponse",
    "FlextApiProtocolsTransports",
)

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
