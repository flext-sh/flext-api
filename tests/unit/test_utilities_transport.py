"""Behavioral tests for the httpx transport owner exposed through ``u.Api``.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_infra

import tests
from tests import c, p


class TestsFlextApiUtilitiesTransport:
    """Consumers construct, annotate, raise and catch httpx through the owner."""

    @staticmethod
    def test_client_constructs_and_closes_through_the_owner() -> None:
        """A real client constructs, narrows and closes.

        Construction routes through ``u.Api.transport().nodes.Client``.
        """
        client = tests.u.Api.transport().nodes.Client(timeout=2.0)
        try:
            tests.tm.ok(isinstance(client, tests.u.Api.transport().nodes.Client))
            tests.tm.fail(client.is_closed)
        finally:
            client.close()
        tests.tm.ok(client.is_closed)

    @flext_infra.FlextInfraTestRunner.nodes.mark.asyncio
    @staticmethod
    async def test_async_client_constructs_and_closes_through_the_owner() -> None:
        """Open and close an asynchronous transport client."""
        async with tests.u.Api.transport().nodes.AsyncClient(timeout=2.0) as client:
            tests.tm.fail(client.is_closed)
        tests.tm.ok(client.is_closed)

    @staticmethod
    def test_status_error_is_raised_and_caught_through_the_owner() -> None:
        """A conflict response raises the owner status error and its base."""
        with tests.u.Api.transport().nodes.Client() as client:
            request = client.build_request("GET", "https://service.example/items")
        response: p.Api.HttpWireResponse = tests.u.Api.transport().nodes.Response(
            int(c.Web.StatusCode.CONFLICT),
            request=request,
        )
        with flext_infra.FlextInfraTestRunner.nodes.raises(
            tests.u.Api.transport().nodes.HTTPStatusError
        ) as caught:
            response.raise_for_status()
        tests.tm.ok(isinstance(caught.value, tests.u.Api.transport().nodes.HTTPError))
        tests.tm.that(
            caught.value.response.status_code, eq=int(c.Web.StatusCode.CONFLICT)
        )

    @staticmethod
    def test_request_error_is_caught_through_the_owner() -> None:
        """An unsupported scheme fails before I/O with the owner request error."""
        with (
            tests.u.Api.transport().nodes.Client() as client,
            flext_infra.FlextInfraTestRunner.nodes.raises(
                tests.u.Api.transport().nodes.RequestError
            ) as caught,
        ):
            client.get("ftp://service.example/items")
        tests.tm.ok(isinstance(caught.value, tests.u.Api.transport().nodes.HTTPError))
        tests.tm.that(
            issubclass(
                tests.u.Api.transport().nodes.TimeoutException,
                tests.u.Api.transport().nodes.RequestError,
            ),
            eq=True,
        )
