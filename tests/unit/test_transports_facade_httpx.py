"""The public HTTP class contracts own httpx construction and exception identity.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import httpx2

import tests


class TestsFlextApiHttpxContracts:
    """Observable construction and exception contracts of the HTTP owner."""

    @staticmethod
    def test_client_primitives_are_the_owner_types() -> None:
        """Client factories and response type are the httpx owner types."""
        tests.tm.ok(tests.u.Api.transport().nodes.Client is httpx2.Client)
        tests.tm.ok(tests.u.Api.transport().nodes.AsyncClient is httpx2.AsyncClient)
        tests.tm.ok(tests.u.Api.transport().nodes.Response is httpx2.Response)

    @staticmethod
    def test_exception_primitives_are_the_owner_types() -> None:
        """Exception types match the httpx owner for consumer except clauses."""
        tests.tm.ok(tests.u.Api.transport().nodes.HTTPError is httpx2.HTTPError)
        tests.tm.ok(
            tests.u.Api.transport().nodes.HTTPStatusError is httpx2.HTTPStatusError
        )
        tests.tm.ok(tests.u.Api.transport().nodes.RequestError is httpx2.RequestError)
        tests.tm.ok(
            tests.u.Api.transport().nodes.TimeoutException is httpx2.TimeoutException
        )

    @staticmethod
    def test_client_constructs_through_the_public_contract() -> None:
        """A real client constructs and closes through the owner type."""
        client = tests.u.Api.transport().nodes.Client(timeout=2.0)
        try:
            tests.tm.fail(client.is_closed)
        finally:
            client.close()
        tests.tm.ok(client.is_closed)
