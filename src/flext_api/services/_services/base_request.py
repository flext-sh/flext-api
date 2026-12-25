"""Common HTTP request execution helpers shared by sync and async clients.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, MutableSequence
from typing import TYPE_CHECKING
from urllib.parse import urljoin, urlsplit

from flext_api import FlextApiTransport, c, m, p, r, t, u
from flext_api.services._services import FlextApiClientCodec

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from flext_api import FlextApiSettings


class FlextApiClientBaseRequest(FlextApiClientCodec):
    """Shared request execution helpers for sync and async clients."""

    if TYPE_CHECKING:
        # Narrowed view of the core service settings property; never a
        # pydantic field, so the runtime `settings` property of the service
        # base stays the single binding point and no shadowing warning fires.
        @property
        def settings(self) -> FlextApiSettings: ...

        credentials: p.Api.CallCredentials | None = None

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
                FlextApiTransport.nodes.URL(built.value)
        except (ValueError, FlextApiTransport.nodes.InvalidURL):
            return r[str].fail(c.Api.URL_INVALID_ERROR)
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
            return r[str].fail(c.Api.URL_PATH_EMPTY_ERROR)
        if urlsplit(path_stripped).scheme in c.Api.DEFAULT_PORTS:
            return r[str].ok(path_stripped)
        if not api_settings.base_url.strip():
            return r[str].ok(path_stripped)
        separator = c.Api.URL_PATH_SEPARATOR
        base = api_settings.base_url.strip().rstrip(separator)
        if path_stripped.startswith(separator):
            return r[str].ok(f"{base}{path_stripped}")
        return r[str].ok(f"{base}{separator}{path_stripped}")

    def _credential_headers(self, url: str) -> p.Result[Mapping[str, str]]:
        """Read the injected credentials for a call to the configured origin.

        Absolute URLs of another origin never receive them.

        Returns:
            The credential headers to add, or the credential failure.

        """
        if self.credentials is None:
            return r[Mapping[str, str]].ok({})
        try:
            own = u.Api.same_origin(url, self.settings.Api.base_url.strip())
        except ValueError:
            return r[Mapping[str, str]].fail(c.Api.URL_INVALID_ERROR)
        if not own:
            return r[Mapping[str, str]].ok({})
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
                return r[str].fail(f"header {name!a} cannot be sent")
        parts = urlsplit(url)
        if "@" not in parts.netloc or not any(
            name.lower() == c.Api.HEADER_AUTHORIZATION.lower() for name in headers
        ):
            return r[str].ok(url)
        host = parts.netloc.rpartition("@")[2]
        return r[str].ok(parts._replace(netloc=host).geturl())

    def _timeout(self, request: p.Api.HttpRequest) -> float:
        """Return the request budget, or the configured one when absent."""
        timeout = request.timeout
        return self.settings.Api.timeout if timeout is None else timeout

    def _verify_tls(self, request: p.Api.HttpRequest) -> bool:
        """Return the request TLS policy, or the configured one when absent."""
        verify = request.verify_tls
        return self.settings.Api.verify_ssl if verify is None else verify

    def _prepare_request(
        self, request: p.Api.HttpRequest, followed: int = 0, *, abroad: bool = False
    ) -> p.Result[t.Api.WireCall]:
        """Prepare URL, headers, body, and extensions of one call.

        Args:
            request: Request to prepare.
            followed: Redirects that the exchange has followed.
            abroad: Whether one of them left the origin of the first call. Then
                neither the injected credentials nor the default headers belong
                to the exchange, also when a later address returns home.

        Returns:
            The call, or the first failure.

        """
        url_result = self._build_url(request.url)
        if url_result.failure:
            return r[t.Api.WireCall].from_failure(url_result)
        body_result = self._serialize_body(
            request.body if request.body is not None else b""
        )
        if body_result.failure:
            return r[t.Api.WireCall].from_failure(body_result)
        headers = request.headers
        if not abroad:
            credential_result = self._credential_headers(url_result.value)
            if credential_result.failure:
                return r[t.Api.WireCall].from_failure(credential_result)
            headers = self._merge_headers(credential_result.value, headers)
        wire_result = self._wire_headers(url_result.value, headers)
        if wire_result.failure:
            return r[t.Api.WireCall].from_failure(wire_result)
        extensions: Mapping[str, str] = (
            {c.Api.REQUEST_EXTENSION_SNI_HOSTNAME: request.sni_hostname}
            if request.sni_hostname
            else {}
        )
        return r[t.Api.WireCall].ok((
            request,
            wire_result.value,
            headers,
            body_result.value,
            extensions,
            followed,
            abroad,
        ))

    def _is_final(self, call: t.Api.WireCall, response: p.Api.HttpWireResponse) -> bool:
        """Tell whether the exchange ends with this answer.

        Only a safe method without a body follows a redirect, so no effect is
        ever repeated and no body is lost.

        Returns:
            True unless the answer is a redirect that the settings follow.

        """
        request, _url, _headers, body, *_ = call
        return (
            self.settings.Api.max_redirects == 0
            or response.status_code not in c.Api.REDIRECT_STATUSES
            or c.Api.HEADER_LOCATION not in response.headers
            or str(request.method) not in c.Api.SAFE_METHODS
            or bool(body)
        )

    def _redirect(
        self, call: t.Api.WireCall, response: p.Api.HttpWireResponse
    ) -> p.Result[t.Api.WireCall]:
        """Prepare the call that a redirect asks for.

        A request that leaves its origin keeps nothing that could identify the
        caller there: any other header may carry a credential, and an exception
        to the TLS policy was declared for the first service. The user
        information of the address is chosen by the peer, so it is never sent.

        Returns:
            The next call, or the failure of the limit or of an address that is
            not HTTP.

        """
        request, url, headers, _body, _extensions, followed, abroad = call
        limit = self.settings.Api.max_redirects
        if followed >= limit:
            return r[t.Api.WireCall].fail(
                c.Api.REDIRECT_LIMIT_ERROR, error_data={"max_redirects": limit}
            )
        try:
            target = urlsplit(urljoin(url, response.headers[c.Api.HEADER_LOCATION]))
            home = u.Api.same_origin(url, target.geturl())
        except ValueError:
            return r[t.Api.WireCall].fail(c.Api.URL_INVALID_ERROR)
        if target.scheme not in c.Api.DEFAULT_PORTS:
            return r[t.Api.WireCall].fail(c.Api.URL_INVALID_ERROR)
        host = target.netloc.rpartition("@")[2]
        caller, separator, _host = urlsplit(url).netloc.rpartition("@")
        kept: Mapping[str, str] = (
            request.headers
            if home
            else {
                name: value
                for name, value in headers.items()
                if name.lower() in c.Api.HEADERS_SENT_TO_ANY_ORIGIN
            }
        )
        return (
            r[p.Api.HttpRequest]
            .from_validation(
                {
                    "method": request.method,
                    "url": target._replace(
                        netloc=f"{caller}{separator}{host}" if home else host
                    ).geturl(),
                    "headers": dict(kept),
                    "timeout": request.timeout,
                    "verify_tls": request.verify_tls if home else None,
                    "sni_hostname": request.sni_hostname if home else None,
                },
                m.Api.HttpRequest,
            )
            .flat_map(
                lambda following: self._prepare_request(
                    following, followed + 1, abroad=abroad or not home
                )
            )
        )

    def _exchange(
        self,
        request: p.Api.HttpRequest,
        send: Callable[[t.Api.WireCall], p.Api.HttpWireResponse],
    ) -> p.Result[p.Api.HttpWireResponse]:
        """Send one request, and the redirects that it may follow.

        Returns:
            The wire answer of the last address, or the first failure.

        """
        call = self._prepare_request(request)
        try:
            while call.success:
                response = send(call.value)
                if self._is_final(call.value, response):
                    return r[p.Api.HttpWireResponse].ok(response)
                call = self._redirect(call.value, response)
        except (
            FlextApiTransport.nodes.InvalidURL,
            FlextApiTransport.nodes.HTTPError,
            UnicodeError,
        ) as exc:
            return self._handle_transport_error(exc)
        return r[p.Api.HttpWireResponse].from_failure(call)

    async def _exchange_async(
        self,
        request: p.Api.HttpRequest,
        send: Callable[[t.Api.WireCall], Awaitable[p.Api.HttpWireResponse]],
    ) -> p.Result[p.Api.HttpWireResponse]:
        """Async counterpart of ``_exchange`` with the same contract.

        The credential port is synchronous and may call its issuer, so the
        preparation runs in a worker thread instead of blocking the event loop.

        Returns:
            The wire answer of the last address, or the first failure.

        """
        call = await asyncio.to_thread(self._prepare_request, request)
        try:
            while call.success:
                response = await send(call.value)
                if self._is_final(call.value, response):
                    return r[p.Api.HttpWireResponse].ok(response)
                call = await asyncio.to_thread(self._redirect, call.value, response)
        except (
            FlextApiTransport.nodes.InvalidURL,
            FlextApiTransport.nodes.HTTPError,
            UnicodeError,
        ) as exc:
            return self._handle_transport_error(exc)
        return r[p.Api.HttpWireResponse].from_failure(call)

    def _handle_response(
        self,
        response: p.Api.HttpWireResponse,
    ) -> p.Result[p.Api.HttpResponse]:
        """Process HTTP response into HttpResponse model.

        Returns:
            The resulting ``p.Result[p.Api.HttpResponse]``.

        """
        return self._deserialize_body(response).flat_map(
            lambda body: u.try_(
                lambda: m.Api.HttpResponse(
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    body=body,
                    content=response.content,
                    url=self._shown_url(response),
                    request_id="",
                ),
                catch=(c.ValidationError, ValueError, TypeError),
            ).map_error(lambda exc: f"Response model validation failed: {exc}"),
        )

    @staticmethod
    def _shown_url(response: p.Api.HttpWireResponse) -> str:
        """Report the address that answered, without its user information.

        Returns:
            The absolute address.

        """
        parts = urlsplit(str(response.url))
        return parts._replace(netloc=parts.netloc.rpartition("@")[2]).geturl()

    @staticmethod
    def _handle_transport_error(exc: Exception) -> p.Result[p.Api.HttpWireResponse]:
        """Convert transport exception to failure result.

        Returns:
            The failure; that of a refused address never quotes it.

        """
        if isinstance(exc, FlextApiTransport.nodes.InvalidURL):
            return r[p.Api.HttpWireResponse].fail(c.Api.URL_INVALID_ERROR)
        return r[p.Api.HttpWireResponse].fail_op("HTTP client request", exc)


__all__: MutableSequence[str] = ["FlextApiClientBaseRequest"]
