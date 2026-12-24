"""Contracts of the injected collaborators and effective settings of the client.

Every test talks to a real loopback server, so the assertions read what reached
the wire.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread
from typing import override

import flext_infra

import tests
from tests import m, p, r, t


class TestsFlextApiClientPorts:
    """Credentials, pooling, settings and decoding of the public client."""

    class Peer(m.BaseModel):
        """Declared payload of the decoding cases."""

        name: str

    class Credentials:
        """Credential source answering one prepared result."""

        def __init__(self, outcome: p.Result[Mapping[str, str]]) -> None:
            """Keep the prepared answer and count its reads."""
            self.outcome = outcome
            self.reads = 0

        def call_headers(self) -> p.Result[Mapping[str, str]]:
            """Return the prepared answer."""
            self.reads += 1
            return self.outcome

    @staticmethod
    def _bearer() -> TestsFlextApiClientPorts.Credentials:
        return TestsFlextApiClientPorts.Credentials(
            r[Mapping[str, str]].ok({"Authorization": "Bearer issued"})
        )

    @staticmethod
    def _authorization(request: m.Api.HttpRequest) -> str | None:
        return {key.lower(): value for key, value in request.headers.items()}.get(
            "authorization"
        )

    def test_credentials_authenticate_the_configured_origin(self) -> None:
        """A relative call carries the injected credential."""
        seen: list[m.Api.HttpRequest] = []
        with tests.u.Tests.http_server(b"{}", seen) as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
                credentials=self._bearer(),
            )
            tests.tm.ok(api.get("/orders"))
        tests.tm.that(self._authorization(seen[0]), eq="Bearer issued")

    def test_credentials_never_reach_another_origin(self) -> None:
        """An absolute URL of another origin is sent without the credential."""
        seen: list[m.Api.HttpRequest] = []
        credentials = self._bearer()
        with tests.u.Tests.http_server(b"{}", seen) as other_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(
                    Api={"base_url": "https://api.example"}
                ),
                credentials=credentials,
            )
            tests.tm.ok(api.get(f"{other_url}/orders"))
        tests.tm.that(self._authorization(seen[0]), none=True)
        tests.tm.that(credentials.reads, eq=0)

    def test_an_explicit_header_wins_in_any_case(self) -> None:
        """The caller's own header is neither replaced nor duplicated."""
        seen: list[m.Api.HttpRequest] = []
        with tests.u.Tests.http_server(b"{}", seen) as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
                credentials=self._bearer(),
            )
            tests.tm.ok(api.get("/orders", headers={"authorization": "Basic own"}))
        tests.tm.that(self._authorization(seen[0]), eq="Basic own")

    @staticmethod
    def test_a_credential_failure_stops_before_the_wire() -> None:
        """No request leaves without the credential it needs."""
        seen: list[m.Api.HttpRequest] = []
        with tests.u.Tests.http_server(b"{}", seen) as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
                credentials=TestsFlextApiClientPorts.Credentials(
                    r[Mapping[str, str]].fail("issuer unavailable")
                ),
            )
            tests.tm.fail(api.get("/orders"), has="issuer unavailable")
        tests.tm.that(seen, empty=True)

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("pooled", "connections"), [(True, 1), (False, 3)]
    )
    @staticmethod
    def test_a_context_reuses_one_connection(*, pooled: bool, connections: int) -> None:
        """Calls inside ``with`` share a connection; loose calls do not."""
        accepted: set[tuple[str, int]] = set()

        class Handler(BaseHTTPRequestHandler):
            """Keep-alive peer recording each client socket."""

            protocol_version = "HTTP/1.1"

            def do_GET(self) -> None:
                """Answer with an empty JSON object."""
                accepted.add(self.client_address)
                self.send_response(200)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", "2")
                self.end_headers()
                self.wfile.write(b"{}")

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.daemon_threads = True
        Thread(target=server.serve_forever, daemon=True).start()
        base_url = f"http://127.0.0.1:{server.server_port}"
        api = tests.FlextApi(
            runtime_settings=tests.settings.clone(Api={"base_url": base_url})
        )

        def call() -> None:
            for _ in range(3):
                tests.tm.ok(api.get("/"))

        try:
            if pooled:
                with api:
                    call()
                tests.tm.ok(api.get("/"))
                accepted_in_context = len(accepted) - 1
            else:
                call()
                accepted_in_context = len(accepted)
        finally:
            api.close()
            server.shutdown()
            server.server_close()
        tests.tm.that(accepted_in_context, eq=connections)

    def test_the_async_client_shares_the_contract(self) -> None:
        """The asynchronous client pools and authenticates the same way."""
        seen: list[m.Api.HttpRequest] = []

        async def exchange(base_url: str) -> p.Result[p.Api.HttpResponse]:
            client = tests.FlextApiAsyncClient(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
                credentials=self._bearer(),
            )
            async with client:
                return await client.request(m.Api.HttpRequest(url="/orders"))

        with tests.u.Tests.http_server(b"{}", seen) as base_url:
            tests.tm.ok(asyncio.run(exchange(base_url)))
        tests.tm.that(self._authorization(seen[0]), eq="Bearer issued")

    @staticmethod
    def test_the_settings_timeout_reaches_the_transport() -> None:
        """A server slower than ``settings.Api.timeout`` ends the call."""
        release = Event()

        class Handler(BaseHTTPRequestHandler):
            """Peer that never answers before the client gives up."""

            def do_GET(self) -> None:
                """Close without an answer once the test finishes."""
                release.wait(5)
                self.close_connection = True

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.daemon_threads = True
        Thread(target=server.serve_forever, daemon=True).start()
        api = tests.FlextApi(
            runtime_settings=tests.settings.clone(
                Api={
                    "base_url": f"http://127.0.0.1:{server.server_port}",
                    "timeout": 0.2,
                }
            )
        )
        try:
            tests.tm.fail(api.get("/"))
        finally:
            release.set()
            server.shutdown()
            server.server_close()

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize("verify", [True, False])
    @staticmethod
    def test_the_settings_tls_policy_reaches_the_request(*, verify: bool) -> None:
        """``settings.Api.verify_ssl`` decides verification of facade calls."""
        prepared: list[bool] = []

        class Recorder(tests.FlextApiClient):
            """Client that records the prepared policy instead of connecting."""

            @override
            def request(
                self, request: p.Api.HttpRequest
            ) -> p.Result[p.Api.HttpResponse]:
                prepared.append(request.verify_tls)
                return r[p.Api.HttpResponse].ok(m.Api.HttpResponse(status_code=200))

        configured = tests.settings.clone(Api={"verify_ssl": verify})
        api = tests.FlextApi(runtime_settings=configured)
        api.client = Recorder(runtime_settings=configured, credentials=None)
        tests.tm.ok(api.get("https://self-signed.example/"))
        tests.tm.that(prepared, eq=[verify])

    @staticmethod
    def test_a_long_transfer_budget_is_accepted() -> None:
        """The caller owns the budget; only non-positive values are refused."""
        tests.tm.that(m.Api.HttpRequest(url="/", timeout=1800.0).timeout, eq=1800.0)
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.c.ValidationError):
            m.Api.HttpRequest(url="/", timeout=0.0)

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("status", "content", "error"),
        [
            (200, b'{"name":"alice"}', None),
            (200, b'{"name":1}', "name"),
            (404, b'{"secret":"echo"}', "HTTP 404"),
        ],
    )
    @staticmethod
    def test_decode_requires_success_and_a_valid_model(
        status: int, content: bytes, error: str | None
    ) -> None:
        """Only a successful, valid payload becomes the declared model."""
        response = m.Api.HttpResponse(status_code=status, content=content)
        decoded = tests.u.Api.decode_response(response, TestsFlextApiClientPorts.Peer)
        if error is None:
            tests.tm.that(tests.tm.ok(decoded).name, eq="alice")
        else:
            tests.tm.that(tests.tm.fail(decoded), has=error, lacks="echo")

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("left", "right", "same"),
        [
            ("https://h/a", "https://H:443/b", True),
            ("http://h", "https://h", False),
            ("https://h", "https://h.evil", False),
            ("https://h", "/relative", False),
            ("", "", False),
        ],
    )
    @staticmethod
    def test_same_origin(left: str, right: str, *, same: bool) -> None:
        """Origins compare scheme, host and effective port."""
        tests.tm.that(tests.u.Api.same_origin(left, right), eq=same)

    @staticmethod
    def test_basic_authorization_follows_rfc_7617() -> None:
        """The RFC example encodes exactly; an ambiguous username is refused."""
        tests.tm.that(
            tests.u.Api.basic_authorization("Aladdin", "open sesame"),
            eq="Basic QWxhZGRpbjpvcGVuIHNlc2FtZQ==",
        )
        with flext_infra.FlextInfraTestRunner.nodes.raises(ValueError):
            tests.u.Api.basic_authorization("a:b", "c")

    @staticmethod
    def test_a_json_array_body_reaches_the_wire() -> None:
        """Every JSON document is a valid body, not only objects."""
        body: t.JsonValue = [{"id": 1}, {"id": 2}]
        with tests.u.Tests.http_server(b"{}") as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url})
            )
            tests.tm.that(tests.tm.ok(api.post("/", data=body)).body, eq=body)


__all__: list[str] = ["TestsFlextApiClientPorts"]
