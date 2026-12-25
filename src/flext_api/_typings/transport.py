"""HTTP transport annotation types owned by flext-api.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    import httpx2

    from flext_api import p


class FlextApiTypingsTransport:
    """Transport typing namespace shard for ``t.Api``.

    Transport annotations belong to ``p.Api``. HTTPX identity stays private to
    ``u.Api``.
    """

    type SyncTransport = httpx2.Client
    type AsyncTransport = httpx2.AsyncClient
    type WireUrl = httpx2.URL
    # The request, its address, headers, body and extensions, the redirects that
    # the exchange followed, and whether it has left the origin of the first call.
    type WireCall = tuple[
        p.Api.HttpRequest,
        str,
        Mapping[str, str],
        bytes,
        Mapping[str, str],
        int,
        bool,
    ]


__all__: list[str] = ["FlextApiTypingsTransport"]
