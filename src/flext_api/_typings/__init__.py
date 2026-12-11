# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Api. Typings package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_api._typings.base import FlextApiTypingsBase
    from flext_api._typings.serialization import FlextApiTypingsSerialization
    from flext_api._typings.transport import FlextApiTypingsTransport


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextApiTypingsBase": ".base",
    "FlextApiTypingsSerialization": ".serialization",
    "FlextApiTypingsTransport": ".transport",
}
__all__ = (
    "FlextApiTypingsBase",
    "FlextApiTypingsSerialization",
    "FlextApiTypingsTransport",
)

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
