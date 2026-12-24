"""Generic async HTTP client facade.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import MutableSequence

from flext_api import m, t
from flext_api.services import FlextApiClientBase
from flext_api.services._services import FlextApiClientAsyncRequest


class FlextApiAsyncClient(FlextApiClientAsyncRequest, FlextApiClientBase):
    """Generic async HTTP client using FLEXT patterns."""

    _pool: t.Api.AsyncTransport | None = m.PrivateAttr(default=None)


__all__: MutableSequence[str] = ["FlextApiAsyncClient"]
