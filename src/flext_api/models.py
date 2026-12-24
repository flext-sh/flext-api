# AUTO-GENERATED FILE — Regenerate with: make check
"""FLEXT API model facade.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from flext_web import FlextWebModels

from flext_api._models import (
    FlextApiModelsConfig,
    FlextApiModelsPorts,
    FlextApiModelsRequest,
    FlextApiModelsResponse,
    FlextApiModelsStorage,
    FlextApiModelsWebhook,
)


class FlextApiModels(FlextWebModels):
    """HTTP domain models for flext-api."""

    class Api(
        FlextApiModelsConfig,
        FlextApiModelsRequest,
        FlextApiModelsResponse,
        FlextApiModelsStorage,
        FlextApiModelsWebhook,
        FlextApiModelsPorts,
    ):
        """API domain models namespace."""


m = FlextApiModels
__all__: list[str] = ["FlextApiModels", "FlextApiModelsConfig", "m"]
