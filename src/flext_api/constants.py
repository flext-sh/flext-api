# AUTO-GENERATED FILE — Regenerate with: make check
"""FlextApi constants facade.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from flext_web import FlextWebConstants

from flext_api._constants import FlextApiConstantsApi, FlextApiConstantsConfig


class FlextApiConstants(FlextWebConstants):
    """FlextApi domain constants extending c via MRO."""

    class Api(
        FlextApiConstantsApi,
        FlextApiConstantsConfig,
    ):
        """API domain constants namespace."""


c = FlextApiConstants
__all__: list[str] = ["FlextApiConstants", "c"]
