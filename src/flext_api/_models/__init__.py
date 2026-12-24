# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Api. Models package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_api._models.config import FlextApiModelsConfig
    from flext_api._models.ports import FlextApiModelsPorts
    from flext_api._models.request import FlextApiModelsRequest
    from flext_api._models.response import FlextApiModelsResponse
    from flext_api._models.storage import FlextApiModelsStorage
    from flext_api._models.webhook import FlextApiModelsWebhook


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextApiModelsConfig": ".config",
    "FlextApiModelsPorts": ".ports",
    "FlextApiModelsRequest": ".request",
    "FlextApiModelsResponse": ".response",
    "FlextApiModelsStorage": ".storage",
    "FlextApiModelsWebhook": ".webhook",
}
__all__ = (
    "FlextApiModelsConfig",
    "FlextApiModelsPorts",
    "FlextApiModelsRequest",
    "FlextApiModelsResponse",
    "FlextApiModelsStorage",
    "FlextApiModelsWebhook",
)

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
