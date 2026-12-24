# AUTO-GENERATED FILE — Regenerate with: make check
"""FlextApi utilities facade.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from flext_web import FlextWebUtilities

from flext_api._utilities import (
    FlextApiUtilitiesExchange,
    FlextApiUtilitiesRequestUtils,
    FlextApiUtilitiesSerializers,
    FlextApiUtilitiesTransport,
)


class FlextApiUtilities(FlextWebUtilities):
    """FlextApi utilities extending FlextUtilities with API-specific helpers."""

    class Api(
        FlextApiUtilitiesRequestUtils,
        FlextApiUtilitiesSerializers,
        FlextApiUtilitiesTransport,
        FlextApiUtilitiesExchange,
    ):
        """API-specific utility namespace."""


u = FlextApiUtilities
__all__: list[str] = ["FlextApiUtilities", "u"]
