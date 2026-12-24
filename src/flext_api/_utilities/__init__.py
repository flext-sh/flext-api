# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Api. Utilities package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_api._utilities.exchange import FlextApiUtilitiesExchange
    from flext_api._utilities.request_utils import FlextApiUtilitiesRequestUtils
    from flext_api._utilities.serializers import FlextApiUtilitiesSerializers
    from flext_api._utilities.transport import FlextApiUtilitiesTransport


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextApiUtilitiesExchange": ".exchange",
    "FlextApiUtilitiesRequestUtils": ".request_utils",
    "FlextApiUtilitiesSerializers": ".serializers",
    "FlextApiUtilitiesTransport": ".transport",
}
__all__ = (
    "FlextApiUtilitiesExchange",
    "FlextApiUtilitiesRequestUtils",
    "FlextApiUtilitiesSerializers",
    "FlextApiUtilitiesTransport",
)

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
