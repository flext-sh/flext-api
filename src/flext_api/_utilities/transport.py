"""HTTP transport runtime primitives owned by flext-api.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import MutableSequence

from flext_api import FlextApiTransport


class FlextApiUtilitiesTransport:
    """Resolve the native transport only for an HTTP operation."""

    @staticmethod
    def transport() -> type[FlextApiTransport]:
        """Return the package's lazy transport capability."""
        return FlextApiTransport


__all__: MutableSequence[str] = ["FlextApiUtilitiesTransport"]
