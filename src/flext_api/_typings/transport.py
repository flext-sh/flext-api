"""HTTP transport annotation types owned by flext-api.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import httpx2


class FlextApiTypingsTransport:
    """Transport typing namespace shard for ``t.Api``.

    Transport annotations belong to ``p.Api``. HTTPX identity stays private to
    ``u.Api``.
    """

    type SyncTransport = httpx2.Client
    type AsyncTransport = httpx2.AsyncClient


__all__: list[str] = ["FlextApiTypingsTransport"]
