"""The public HTTP class contracts own httpx construction and exception identity.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import httpx

from tests import tm, u


class TestsFlextApiHttpxContracts:
    """Observable construction and exception contracts of the HTTP owner."""

    @staticmethod
    def test_client_primitives_are_the_owner_types() -> None:
        """Client factories and response type are the httpx owner types."""
        tm.ok(u.Api.transport().nodes.Client is httpx.Client)
        tm.ok(u.Api.transport().nodes.AsyncClient is httpx.AsyncClient)
        tm.ok(u.Api.transport().nodes.Response is httpx.Response)

    @staticmethod
    def test_exception_primitives_are_the_owner_types() -> None:
        """Exception types match the httpx owner for consumer except clauses."""
        tm.ok(u.Api.transport().nodes.HTTPError is httpx.HTTPError)
        tm.ok(u.Api.transport().nodes.HTTPStatusError is httpx.HTTPStatusError)
        tm.ok(u.Api.transport().nodes.RequestError is httpx.RequestError)
        tm.ok(u.Api.transport().nodes.TimeoutException is httpx.TimeoutException)

    @staticmethod
    def test_client_constructs_through_the_public_contract() -> None:
        """A real client constructs and closes through the owner type."""
        client = u.Api.transport().nodes.Client(timeout=2.0)
        try:
            tm.fail(client.is_closed)
        finally:
            client.close()
        tm.ok(client.is_closed)
