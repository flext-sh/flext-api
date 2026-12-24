"""Behavioral tests for the httpx transport owner exposed through ``u.Api``.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from http import HTTPStatus

from flext_infra import FlextInfraTestRunner

from tests import p, tm, u


class TestsFlextApiUtilitiesTransport:
    """Consumers construct, annotate, raise and catch httpx through the owner."""

    @staticmethod
    def test_client_constructs_and_closes_through_the_owner() -> None:
        """A real client constructs, narrows and closes.

        Construction routes through ``u.Api.transport().nodes.Client``.
        """
        client = u.Api.transport().nodes.Client(timeout=2.0)
        try:
            tm.ok(isinstance(client, u.Api.transport().nodes.Client))
            tm.fail(client.is_closed)
        finally:
            client.close()
        tm.ok(client.is_closed)

    @FlextInfraTestRunner.nodes.mark.asyncio
    @staticmethod
    async def test_async_client_constructs_and_closes_through_the_owner() -> None:
        """Open and close an asynchronous transport client."""
        async with u.Api.transport().nodes.AsyncClient(timeout=2.0) as client:
            tm.fail(client.is_closed)
        tm.ok(client.is_closed)

    @staticmethod
    def test_status_error_is_raised_and_caught_through_the_owner() -> None:
        """A conflict response raises the owner status error and its base."""
        with u.Api.transport().nodes.Client() as client:
            request = client.build_request("GET", "https://service.example/items")
        response: p.Api.HttpWireResponse = u.Api.transport().nodes.Response(
            HTTPStatus.CONFLICT,
            request=request,
        )
        with FlextInfraTestRunner.nodes.raises(
            u.Api.transport().nodes.HTTPStatusError
        ) as caught:
            response.raise_for_status()
        tm.ok(isinstance(caught.value, u.Api.transport().nodes.HTTPError))
        tm.that(caught.value.response.status_code, eq=HTTPStatus.CONFLICT)

    @staticmethod
    def test_request_error_is_caught_through_the_owner() -> None:
        """An unsupported scheme fails before I/O with the owner request error."""
        with (
            u.Api.transport().nodes.Client() as client,
            FlextInfraTestRunner.nodes.raises(
                u.Api.transport().nodes.RequestError
            ) as caught,
        ):
            client.get("ftp://service.example/items")
        tm.ok(isinstance(caught.value, u.Api.transport().nodes.HTTPError))
        tm.that(
            issubclass(
                u.Api.transport().nodes.TimeoutException,
                u.Api.transport().nodes.RequestError,
            ),
            eq=True,
        )
