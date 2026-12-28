"""Native HTTP transport operands, resolved on first use.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import httpx2


class FlextApiTransport:
    """Expose the transport module once, preserving native class identity."""

    nodes = httpx2


__all__: list[str] = ["FlextApiTransport"]
