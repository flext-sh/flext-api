"""FLEXT API - Unified HTTP Facade.

Single entry point for all HTTP operations. Delegates to FlextApiClient for
actual HTTP work, to FlextApiModels for data validation. 100% GENERIC.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT

"""

from __future__ import annotations

from collections.abc import MutableSequence
from typing import TYPE_CHECKING, ClassVar, Self, override

import flext_api
from flext_api import c, m, p, s, t
from flext_api.services import FlextApiClient

if TYPE_CHECKING:
    from collections.abc import Mapping
    from types import TracebackType


class FlextApi(s[bool], m.Api.CredentialPortOptions):
    """Unified HTTP API facade - pure delegation pattern.

    Single responsibility: Delegate HTTP operations to FlextApiClient.
    All configuration through FlextApiSettings model.
    All data validation through FlextApiModels.
    100% GENERIC - no domain coupling.
    """

    model_config: ClassVar[t.ConfigDict] = m.ConfigDict(use_enum_values=True)
    _client: FlextApiClient | None = m.PrivateAttr(default_factory=lambda: None)

    @property
    def client(self) -> FlextApiClient:
        """The lazily created HTTP client bound to this facade settings."""
        client = self._client
        if client is None:
            client = FlextApiClient(
                runtime_settings=self.settings, credentials=self.credentials
            )
            self._client = client
        return client

    @client.setter
    def client(self, client: FlextApiClient) -> None:
        """Bind this facade to the given HTTP client.

        Args:
            client: Client to use for subsequent requests.

        """
        self._client = client

    def __enter__(self) -> Self:
        """Reuse one connection pool for every call until exit.

        Returns:
            This facade.

        """
        self.client.__enter__()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Release the connection pool."""
        self.close()

    def close(self) -> None:
        """Release the connection pool, if one is open."""
        self.client.close()

    def delete(
        self,
        url: str,
        headers: Mapping[str, str] | None = None,
        request_kwargs: t.Api.RequestKwargs | None = None,
    ) -> p.Result[p.Api.HttpResponse]:
        """Perform an HTTP DELETE request through the generic client path.

        Args:
            url: Request URL.
            headers: Optional additional headers.
            request_kwargs: Optional transport kwargs merged into the request.

        Returns:
            Response payload or error result.

        """
        return self._http_method(
            method=c.Api.Method.DELETE,
            url=url,
            headers=headers,
            request_kwargs=request_kwargs,
        )

    @override
    def execute(self, **kwargs: t.Scalar) -> p.Result[bool]:
        """Execute the service lifecycle parity hook.

        Args:
            **kwargs: Optional execution context; logged when present.

        Returns:
            Successful ``True`` result.

        """
        if kwargs:
            self.logger.info("Execute called with kwargs: %s", kwargs)
        return flext_api.r[bool].ok(value=True)

    def get(
        self,
        url: str,
        headers: Mapping[str, str] | None = None,
        request_kwargs: t.Api.RequestKwargs | None = None,
    ) -> p.Result[p.Api.HttpResponse]:
        """Perform an HTTP GET request through the generic client path.

        Args:
            url: Request URL.
            headers: Optional additional headers.
            request_kwargs: Optional transport kwargs merged into the request.

        Returns:
            Response payload or error result.

        """
        return self._http_method(
            method=c.Api.Method.GET,
            url=url,
            headers=headers,
            request_kwargs=request_kwargs,
        )

    def patch(
        self,
        url: str,
        data: t.Api.RequestBody | None = None,
        headers: Mapping[str, str] | None = None,
        request_kwargs: t.Api.RequestKwargs | None = None,
    ) -> p.Result[p.Api.HttpResponse]:
        """Perform an HTTP PATCH request through the generic client path.

        Args:
            url: Request URL.
            data: Optional request body.
            headers: Optional additional headers.
            request_kwargs: Optional transport kwargs merged into the request.

        Returns:
            Response payload or error result.

        """
        return self._http_method(
            method=c.Api.Method.PATCH,
            url=url,
            data=data,
            headers=headers,
            request_kwargs=request_kwargs,
        )

    def post(
        self,
        url: str,
        data: t.Api.RequestBody | None = None,
        headers: Mapping[str, str] | None = None,
        request_kwargs: t.Api.RequestKwargs | None = None,
    ) -> p.Result[p.Api.HttpResponse]:
        """Perform an HTTP POST request through the generic client path.

        Args:
            url: Request URL.
            data: Optional request body.
            headers: Optional additional headers.
            request_kwargs: Optional transport kwargs merged into the request.

        Returns:
            Response payload or error result.

        """
        return self._http_method(
            method=c.Api.Method.POST,
            url=url,
            data=data,
            headers=headers,
            request_kwargs=request_kwargs,
        )

    def put(
        self,
        url: str,
        data: t.Api.RequestBody | None = None,
        headers: Mapping[str, str] | None = None,
        request_kwargs: t.Api.RequestKwargs | None = None,
    ) -> p.Result[p.Api.HttpResponse]:
        """Perform an HTTP PUT request through the generic client path.

        Args:
            url: Request URL.
            data: Optional request body.
            headers: Optional additional headers.
            request_kwargs: Optional transport kwargs merged into the request.

        Returns:
            Response payload or error result.

        """
        return self._http_method(
            method=c.Api.Method.PUT,
            url=url,
            data=data,
            headers=headers,
            request_kwargs=request_kwargs,
        )

    def request(self, request: p.Api.HttpRequest) -> p.Result[p.Api.HttpResponse]:
        """Execute an HTTP request, delegating purely to the client.

        Args:
            request: Prepared HTTP request model.

        Returns:
            Response payload or error result.

        """
        return self.client.request(request)

    def _http_method(
        self,
        method: c.Api.Method | str,
        url: str,
        data: t.Api.RequestBody | None = None,
        headers: Mapping[str, str] | None = None,
        request_kwargs: t.Api.RequestKwargs | None = None,
    ) -> p.Result[p.Api.HttpResponse]:
        """Execute a generic HTTP method using monadic patterns, without fallbacks.

        Args:
            method: HTTP method (GET, POST, etc.).
            url: Request URL.
            data: Optional request body.
            headers: Optional additional headers.
            request_kwargs: Optional transport kwargs merged into the request.

        Returns:
            Response payload or error result.

        """
        chain: p.Result[p.Api.HttpResponse] = (
            flext_api.u.Api.RequestUtils.build_request_payload(
                method=method,
                url=url,
                data=data,
                headers=headers,
                request_kwargs={
                    "timeout": self.settings.Api.timeout,
                    "verify_tls": self.settings.Api.verify_ssl,
                    **(request_kwargs or {}),
                },
            ).flat_map(self.request)
        )
        return chain


if TYPE_CHECKING:
    api: FlextApi


def __getattr__(name: str) -> FlextApi:
    """Resolve the api singleton only when it is read.

    Returns:
        The validated process-wide singleton.

    Raises:
        AttributeError: For any other name.

    """
    if name == "api":
        return FlextApi.fetch_global()
    raise AttributeError(name)


__all__: MutableSequence[str] = ["FlextApi", "api"]
