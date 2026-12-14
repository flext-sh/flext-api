"""HTTP transport runtime primitives owned by flext-api.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import MutableSequence

import flext_api


class FlextApiUtilitiesTransport:
    """Resolve the native transport only for an HTTP operation."""

    @staticmethod
    def transport() -> type[flext_api.FlextApiTransport]:
        """Return the package's lazy transport capability."""
        return flext_api.FlextApiTransport


__all__: MutableSequence[str] = ["FlextApiUtilitiesTransport"]
