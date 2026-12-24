"""Common HTTP request execution helpers shared by sync and async clients.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, MutableSequence
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

import flext_api
from flext_api import p, t
from flext_api.services._services import FlextApiClientCodec

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable


if TYPE_CHECKING:
    from flext_api import FlextApiSettings


class FlextApiClientBaseRequest(FlextApiClientCodec):
    """Shared request execution helpers for sync and async clients."""

    if TYPE_CHECKING:
        # Narrowed view of the core service settings property; never a
        # pydantic field, so the runtime `settings` property of the service
        # base stays the single binding point and no shadowing warning fires.
        @property
        def settings(self) -> FlextApiSettings: ...

        credentials: p.Api.CallCredentials | None

    def _build_url(self, path: str) -> p.Result[str]:
        """Build the full URL and refuse one the transport cannot address.

        The failure never quotes the URL, which may hold credentials.

        Returns:
            The URL, or the reason it cannot be used.

        """
        try:
            built = self._join_url(path)
            if built.success:
                _ = urlsplit(built.value).port
                flext_api.u.Api.transport().nodes.URL(built.value)
        except (ValueError, flext_api.u.Api.transport().nodes.InvalidURL):
            return flext_api.r[str].fail(flext_api.c.Api.URL_INVALID_ERROR)
        return built

    def _join_url(self, path: str) -> p.Result[str]:
        """Join ``path`` to the configured base, or keep it when absolute.

        Returns:
            The joined URL, or the failure of an empty path.

        """
        # Request defaults belong to this client's injected runtime settings,
        # never the global singleton (mro-t9s9).
        api_settings = self.settings.Api
        path_stripped = path.strip()
        if not path_stripped:
            return flext_api.r[str].fail(flext_api.c.Api.URL_PATH_EMPTY_ERROR)
        if urlsplit(path_stripped).scheme in flext_api.c.Api.DEFAULT_PORTS:
            return flext_api.r[str].ok(path_stripped)
        if not api_settings.base_url.strip():
            return flext_api.r[str].ok(path_stripped)
        separator = flext_api.c.Api.URL_PATH_SEPARATOR
        base = api_settings.base_url.strip().rstrip(separator)
        if path_stripped.startswith(separator):
            return flext_api.r[str].ok(f"{base}{path_stripped}")
        return flext_api.r[str].ok(f"{base}{separator}{path_stripped}")

    def _credential_headers(self, url: str) -> p.Result[Mapping[str, str]]:
        """Read the injected credentials for a call to the configured origin.

        Absolute URLs of another origin never receive them.

        Returns:
            The credential headers to add, or the credential failure.

        """
        if self.credentials is None:
            return flext_api.r[Mapping[str, str]].ok({})
        try:
            own = flext_api.u.Api.same_origin(url, self.settings.Api.base_url.strip())
        except ValueError:
            return flext_api.r[Mapping[str, str]].fail(
                flext_api.c.Api.URL_INVALID_ERROR
            )
        if not own:
            return flext_api.r[Mapping[str, str]].ok({})
        return self.credentials.call_headers()

    def _merge_headers(
        self, credentials: Mapping[str, str], request: Mapping[str, str]
    ) -> Mapping[str, str]:
        """Merge the header sources by name, ignoring case; the last one wins.

        Returns:
            Defaults, overridden by credentials, overridden by the request.

        """
        merged: dict[str, tuple[str, str]] = {}
        for source in (self.settings.Api.default_headers, credentials, request):
            merged.update({name.lower(): (name, source[name]) for name in source})
        return dict(merged.values())

    @staticmethod
    def _wire_headers(url: str, headers: Mapping[str, str]) -> p.Result[str]:
        """Check the headers and make their ``Authorization`` the only one.

        The transport quotes a refused value in its error, so a malformed
        credential stops here, where only the header name is reported. It also
        turns user information of the URL into an ``Authorization`` that replaces
        the declared one, so that part leaves the URL when a header exists.

        Returns:
            The URL to call, or the name of the header that cannot be sent.

        """
        for name, value in headers.items():
            shown = f"{name}{value.replace('\t', ' ')}"
            if value != value.strip() or not (shown.isascii() and shown.isprintable()):
                return flext_api.r[str].fail(f"header {name!a} cannot be sent")
        parts = urlsplit(url)
        if "@" not in parts.netloc or not any(
            name.lower() == flext_api.c.Api.HEADER_AUTHORIZATION.lower()
            for name in headers
        ):
            return flext_api.r[str].ok(url)
        host = parts.netloc.rpartition("@")[2]
        return flext_api.r[str].ok(parts._replace(netloc=host).geturl())

    def _timeout(self, request: p.Api.HttpRequest) -> float:
        """Return the request budget, or the configured one when absent."""
        timeout = request.timeout
        return self.settings.Api.timeout if timeout is None else timeout

    def _verify_tls(self, request: p.Api.HttpRequest) -> bool:
        """Return the request TLS policy, or the configured one when absent."""
        verify = request.verify_tls
        return self.settings.Api.verify_ssl if verify is None else verify

    def _prepare_request(
        self,
        request: p.Api.HttpRequest,
    ) -> p.Result[tuple[str, Mapping[str, str], bytes, Mapping[str, str]]]:
        """Prepare URL, headers, body, and extensions for HTTP request.

        Returns:
            The resulting ``p.Result`` of ``(url, headers, body, extensions)``.

        """
        url_result = self._build_url(request.url)
        if url_result.failure:
            return flext_api.r[
                tuple[str, Mapping[str, str], bytes, Mapping[str, str]]
            ].from_failure(
                url_result,
            )
        request_body: t.Api.RequestBody = (
            request.body if request.body is not None else b""
        )
        body_result = self._serialize_body(request_body)
        if body_result.failure:
            return flext_api.r[
                tuple[str, Mapping[str, str], bytes, Mapping[str, str]]
            ].from_failure(
                body_result,
            )
        credential_result = self._credential_headers(url_result.value)
        if credential_result.failure:
            return flext_api.r[
                tuple[str, Mapping[str, str], bytes, Mapping[str, str]]
            ].from_failure(
                credential_result,
            )
        headers = self._merge_headers(credential_result.value, request.headers)
        wire_result = self._wire_headers(url_result.value, headers)
        if wire_result.failure:
            return flext_api.r[
                tuple[str, Mapping[str, str], bytes, Mapping[str, str]]
            ].from_failure(
                wire_result,
            )
        extensions: Mapping[str, str] = (
            {flext_api.c.Api.REQUEST_EXTENSION_SNI_HOSTNAME: request.sni_hostname}
            if request.sni_hostname
            else {}
        )
        return flext_api.r[tuple[str, Mapping[str, str], bytes, Mapping[str, str]]].ok((
            wire_result.value,
            headers,
            body_result.value,
            extensions,
        ))

    def _execute_request(
        self,
        request: p.Api.HttpRequest,
        send: Callable[
            [p.Api.HttpRequest, str, Mapping[str, str], bytes, Mapping[str, str]],
            p.Api.HttpWireResponse,
        ],
    ) -> p.Result[p.Api.HttpResponse]:
        """Prepare, send and decode one request through the owner's transport.

        Returns:
            The decoded response or the first failure.

        """
        prepared = self._prepare_request(request)
        if prepared.failure:
            return flext_api.r[p.Api.HttpResponse].from_failure(prepared)
        url, headers, body, extensions = prepared.value
        try:
            return self._handle_response(send(request, url, headers, body, extensions))
        except flext_api.u.Api.transport().nodes.InvalidURL:
            return flext_api.r[p.Api.HttpResponse].fail(
                flext_api.c.Api.URL_INVALID_ERROR
            )
        except flext_api.u.Api.transport().nodes.HTTPError as exc:
            return self._handle_transport_error(exc, "HTTP client request")

    async def _execute_request_async(
        self,
        request: p.Api.HttpRequest,
        send: Callable[
            [p.Api.HttpRequest, str, Mapping[str, str], bytes, Mapping[str, str]],
            Awaitable[p.Api.HttpWireResponse],
        ],
    ) -> p.Result[p.Api.HttpResponse]:
        """Async counterpart of ``_execute_request`` with the same contract.

        The credential port is synchronous and may call its issuer, so the
        preparation runs in a worker thread instead of blocking the event loop.

        Returns:
            The decoded response or the first failure.

        """
        prepared = await asyncio.to_thread(self._prepare_request, request)
        if prepared.failure:
            return flext_api.r[p.Api.HttpResponse].from_failure(prepared)
        url, headers, body, extensions = prepared.value
        try:
            return self._handle_response(
                await send(request, url, headers, body, extensions)
            )
        except flext_api.u.Api.transport().nodes.InvalidURL:
            return flext_api.r[p.Api.HttpResponse].fail(
                flext_api.c.Api.URL_INVALID_ERROR
            )
        except flext_api.u.Api.transport().nodes.HTTPError as exc:
            return self._handle_transport_error(exc, "HTTP client request")

    def _handle_response(
        self,
        response: p.Api.HttpWireResponse,
    ) -> p.Result[p.Api.HttpResponse]:
        """Process HTTP response into HttpResponse model.

        Returns:
            The resulting ``p.Result[p.Api.HttpResponse]``.

        """
        return self._deserialize_body(response).flat_map(
            lambda body: flext_api.u.try_(
                lambda: flext_api.m.Api.HttpResponse(
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    body=body,
                    content=response.content,
                    request_id="",
                ),
                catch=(flext_api.c.ValidationError, ValueError, TypeError),
            ).map_error(lambda exc: f"Response model validation failed: {exc}"),
        )

    @staticmethod
    def _handle_transport_error(
        exc: Exception,
        op: str,
    ) -> p.Result[p.Api.HttpResponse]:
        """Convert transport exception to failure result.

        Returns:
            The resulting ``p.Result[p.Api.HttpResponse]``.

        """
        return flext_api.r[p.Api.HttpResponse].fail_op(op, exc)


__all__: MutableSequence[str] = ["FlextApiClientBaseRequest"]
