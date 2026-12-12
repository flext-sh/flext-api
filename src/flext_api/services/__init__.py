# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Api.services package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_api.services.async_client import FlextApiAsyncClient
    from flext_api.services.base_client import FlextApiClientBase
    from flext_api.services.client import FlextApiClient


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextApiAsyncClient": ".async_client",
    "FlextApiClient": ".client",
    "FlextApiClientBase": ".base_client",
}
__all__ = ("FlextApiAsyncClient", "FlextApiClient", "FlextApiClientBase")

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
