# AUTO-GENERATED FILE — Regenerate with: make check
"""FLEXT API model facade.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from flext_cli import FlextCliModels

from flext_api._models import (
    FlextApiModelsConfig,
    FlextApiModelsPorts,
    FlextApiModelsRequest,
    FlextApiModelsResponse,
)


class FlextApiModels(FlextCliModels):
    """HTTP domain models for flext-api."""

    class Api(
        FlextApiModelsConfig,
        FlextApiModelsRequest,
        FlextApiModelsResponse,
        FlextApiModelsPorts,
    ):
        """API domain models namespace."""


m = FlextApiModels
__all__: list[str] = ["FlextApiModels", "FlextApiModelsConfig", "m"]
