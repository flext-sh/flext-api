"""HTTP client request execution helpers.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import MutableSequence
from contextlib import nullcontext
from typing import TYPE_CHECKING, Self

import flext_api
from flext_api import p, t
from flext_api.services._services import FlextApiClientBaseRequest

if TYPE_CHECKING:
    from collections.abc import Mapping
    from types import TracebackType


class FlextApiClientRequest(FlextApiClientBaseRequest):
    """Request execution helpers for FlextApiClient."""

    _pool: t.Api.SyncTransport | None

    def request(self, request: p.Api.HttpRequest) -> p.Result[p.Api.HttpResponse]:
        """Execute an HTTP request from the request model using monadic patterns.

        Args:
            request: Prepared HTTP request model.

        Returns:
            Response payload or error result.

        """
        return self._execute_request(request, self._send)

    def request_wire(
        self, request: p.Api.HttpRequest
    ) -> p.Result[p.Api.HttpWireResponse]:
        """Send one prepared request without decoding the response body.

        Returns:
            The raw wire response or the first failure.

        """
        prepared = self._prepare_request(request)
        if prepared.failure:
            return flext_api.r[p.Api.HttpWireResponse].from_failure(prepared)
        url, headers, body, extensions = prepared.value
        try:
            return flext_api.r[p.Api.HttpWireResponse].ok(
                self._send(request, url, headers, body, extensions)
            )
        except flext_api.u.Api.transport().nodes.InvalidURL:
            return flext_api.r[p.Api.HttpWireResponse].fail(
                flext_api.c.Api.URL_INVALID_ERROR
            )
        except flext_api.u.Api.transport().nodes.HTTPError as exc:
            return flext_api.r[p.Api.HttpWireResponse].fail(str(exc))

    def __enter__(self) -> Self:
        """Open one connection pool reused by every request until exit.

        Returns:
            This client.

        Raises:
            RuntimeError: If the pool is already open.

        """
        if self._pool is not None:
            msg = "HTTP connection pool is already open"
            raise RuntimeError(msg)
        self._pool = flext_api.u.Api.transport().nodes.Client(
            verify=self.settings.Api.verify_ssl,
            trust_env=self.settings.Api.trust_env,
        )
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close the pool opened by ``__enter__``."""
        self.close()

    def close(self) -> None:
        """Release the connection pool, if one is open."""
        pool, self._pool = self._pool, None
        if pool is not None:
            pool.close()

    def _send(
        self,
        request: p.Api.HttpRequest,
        url: str,
        headers: Mapping[str, str],
        body: bytes,
        extensions: Mapping[str, str],
    ) -> p.Api.HttpWireResponse:
        """Send one prepared request through the open pool or a single-use client.

        TLS verification belongs to the native client, so a request that
        overrides it never travels through the shared pool. The pool finds a
        connection by origin alone, so a request that names its own TLS host
        opens one, where that name is verified.

        Returns:
            The raw wire response.

        """
        pool = self._pool
        verify = self._verify_tls(request)
        with (
            nullcontext(pool)
            if pool is not None
            and not extensions
            and verify == self.settings.Api.verify_ssl
            else flext_api.u.Api.transport().nodes.Client(
                verify=verify, trust_env=self.settings.Api.trust_env
            )
        ) as client:
            return client.request(
                method=str(request.method),
                url=url,
                headers=headers,
                params=request.query_params or None,
                content=body,
                timeout=self._timeout(request),
                extensions=extensions,
            )


__all__: MutableSequence[str] = ["FlextApiClientRequest"]
