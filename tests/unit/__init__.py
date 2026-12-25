# AUTO-GENERATED FILE — Regenerate with: make check
"""Tests.unit package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from tests.unit.test_client_ports import TestsFlextApiClientPorts
    from tests.unit.test_exchange_values import TestsFlextApiExchangeValues
    from tests.unit.test_model_contract import TestsFlextApiModelContract


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "TestsFlextApiClientPorts": ".test_client_ports",
    "TestsFlextApiExchangeValues": ".test_exchange_values",
    "TestsFlextApiModelContract": ".test_model_contract",
}
__all__ = (
    "TestsFlextApiClientPorts",
    "TestsFlextApiExchangeValues",
    "TestsFlextApiModelContract",
)

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
