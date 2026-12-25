"""The public HTTP class contracts own httpx construction and exception identity.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import sys

import httpx2
from flext_infra import FlextInfraTestRunner

from tests import FlextApiTransport, tm, u


class TestsFlextApiHttpxContracts:
    """Observable construction and exception contracts of the HTTP owner."""

    @FlextInfraTestRunner.nodes.mark.slow
    @staticmethod
    def test_letters_do_not_load_the_http_library() -> None:
        """A fresh interpreter opens every letter without the HTTP library."""
        code = (
            "import sys\n"
            "from flext_api import c, m, p, t, u\n"
            "_ = (c.Api, m.Api, p.Api, t.Api, u.Api)\n"
            "print('httpx2' in sys.modules)\n"
        )
        loaded = tm.ok(
            u.Cli.run([sys.executable, "-c", code]).map(
                lambda output: output.stdout.strip()
            )
        )
        tm.that(loaded, eq="False")

    @staticmethod
    def test_client_primitives_are_the_owner_types() -> None:
        """Client factories and response type are the httpx owner types."""
        tm.ok(FlextApiTransport.nodes.Client is httpx2.Client)
        tm.ok(FlextApiTransport.nodes.AsyncClient is httpx2.AsyncClient)
        tm.ok(FlextApiTransport.nodes.Response is httpx2.Response)

    @staticmethod
    def test_exception_primitives_are_the_owner_types() -> None:
        """Exception types match the httpx owner for consumer except clauses."""
        tm.ok(FlextApiTransport.nodes.HTTPError is httpx2.HTTPError)
        tm.ok(FlextApiTransport.nodes.HTTPStatusError is httpx2.HTTPStatusError)
        tm.ok(FlextApiTransport.nodes.RequestError is httpx2.RequestError)
        tm.ok(FlextApiTransport.nodes.TimeoutException is httpx2.TimeoutException)

    @staticmethod
    def test_client_constructs_through_the_public_contract() -> None:
        """A real client constructs and closes through the owner type."""
        client = FlextApiTransport.nodes.Client(timeout=2.0)
        try:
            tm.fail(client.is_closed)
        finally:
            client.close()
        tm.ok(client.is_closed)
