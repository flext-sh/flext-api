"""HTTP async client request execution helpers.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import MutableSequence
from contextlib import nullcontext
from typing import TYPE_CHECKING, Self

from flext_api import FlextApiTransport
from flext_api.services._services import FlextApiClientBaseRequest

if TYPE_CHECKING:
    from collections.abc import Mapping
    from types import TracebackType

    from flext_api import p, t


class FlextApiClientAsyncRequest(FlextApiClientBaseRequest):
    """Async request execution helpers for FlextApiAsyncClient."""

    _pool: t.Api.AsyncTransport | None

    async def request(self, request: p.Api.HttpRequest) -> p.Result[p.Api.HttpResponse]:
        """Execute an async HTTP request from the request model.

        Args:
            request: Prepared HTTP request model.

        Returns:
            Response payload or error result.

        """
        return await self._execute_request_async(request, self._send)

    async def __aenter__(self) -> Self:
        """Open one connection pool reused by every request until exit.

        Returns:
            This client.

        Raises:
            RuntimeError: If the pool is already open.

        """
        if self._pool is not None:
            msg = "HTTP connection pool is already open"
            raise RuntimeError(msg)
        self._pool = FlextApiTransport.nodes.AsyncClient(
            verify=self.settings.Api.verify_ssl,
            trust_env=self.settings.Api.trust_env,
        )
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close the pool opened by ``__aenter__``."""
        pool, self._pool = self._pool, None
        if pool is not None:
            await pool.aclose()

    async def _send(
        self,
        request: p.Api.HttpRequest,
        url: str,
        headers: Mapping[str, str],
        body: bytes,
        extensions: Mapping[str, str],
    ) -> p.Api.HttpWireResponse:
        """Send one prepared request through the open pool or a single-use client.

        The rules that keep a request out of the pool are those of the
        synchronous client.

        Returns:
            The raw wire response.

        """
        pool = self._pool
        verify = self._verify_tls(request)
        async with (
            nullcontext(pool)
            if pool is not None
            and not extensions
            and verify == self.settings.Api.verify_ssl
            else FlextApiTransport.nodes.AsyncClient(
                verify=verify, trust_env=self.settings.Api.trust_env
            )
        ) as client:
            return await client.request(
                method=str(request.method),
                url=url,
                headers=headers,
                params=request.query_params or None,
                content=body,
                timeout=self._timeout(request),
                extensions=extensions,
            )


__all__: MutableSequence[str] = ["FlextApiClientAsyncRequest"]
