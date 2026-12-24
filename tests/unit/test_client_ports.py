"""Contracts of the injected collaborators and effective settings of the client.

Every test talks to a real loopback server, so the assertions read what reached
the wire.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from ssl import PROTOCOL_TLS_SERVER, SSLContext
from threading import Event, Thread

from flext_infra import FlextInfraTestRunner

from tests import FlextApi, FlextApiAsyncClient, c, m, p, r, settings, t, tm, u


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
        with u.Tests.http_server(b"{}", seen) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(Api={"base_url": base_url}),
                credentials=self._bearer(),
            )
            tm.ok(api.get("/orders"))
        tm.that(self._authorization(seen[0]), eq="Bearer issued")

    def test_credentials_never_reach_another_origin(self) -> None:
        """An absolute URL of another origin is sent without the credential."""
        seen: list[m.Api.HttpRequest] = []
        credentials = self._bearer()
        with u.Tests.http_server(b"{}", seen) as other_url:
            api = FlextApi(
                runtime_settings=settings.clone(
                    Api={"base_url": "https://api.example"}
                ),
                credentials=credentials,
            )
            tm.ok(api.get(f"{other_url}/orders"))
        tm.that(self._authorization(seen[0]), none=True)
        tm.that(credentials.reads, eq=0)

    def test_an_explicit_header_wins_in_any_case(self) -> None:
        """The caller's own header is neither replaced nor duplicated."""
        seen: list[m.Api.HttpRequest] = []
        with u.Tests.http_server(b"{}", seen) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(Api={"base_url": base_url}),
                credentials=self._bearer(),
            )
            tm.ok(api.get("/orders", headers={"authorization": "Basic own"}))
        tm.that(self._authorization(seen[0]), eq="Basic own")

    @staticmethod
    def test_a_credential_failure_stops_before_the_wire() -> None:
        """No request leaves without the credential it needs."""
        seen: list[m.Api.HttpRequest] = []
        with u.Tests.http_server(b"{}", seen) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(Api={"base_url": base_url}),
                credentials=TestsFlextApiClientPorts.Credentials(
                    r[Mapping[str, str]].fail("issuer unavailable")
                ),
            )
            tm.fail(api.get("/orders"), has="issuer unavailable")
        tm.that(seen, empty=True)

    @FlextInfraTestRunner.nodes.mark.parametrize(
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
        api = FlextApi(runtime_settings=settings.clone(Api={"base_url": base_url}))

        def call() -> None:
            for _ in range(3):
                tm.ok(api.get("/"))

        try:
            if pooled:
                with api:
                    call()
                tm.ok(api.get("/"))
                accepted_in_context = len(accepted) - 1
            else:
                call()
                accepted_in_context = len(accepted)
        finally:
            api.close()
            server.shutdown()
            server.server_close()
        tm.that(accepted_in_context, eq=connections)

    def test_the_async_client_shares_the_contract(self) -> None:
        """The asynchronous client pools and authenticates the same way."""
        seen: list[m.Api.HttpRequest] = []

        async def exchange(base_url: str) -> p.Result[p.Api.HttpResponse]:
            client = FlextApiAsyncClient(
                runtime_settings=settings.clone(Api={"base_url": base_url}),
                credentials=self._bearer(),
            )
            async with client:
                return await client.request(m.Api.HttpRequest(url="/orders"))

        with u.Tests.http_server(b"{}", seen) as base_url:
            tm.ok(asyncio.run(exchange(base_url)))
        tm.that(self._authorization(seen[0]), eq="Bearer issued")

    @staticmethod
    @contextmanager
    def _peer(
        handler: type[BaseHTTPRequestHandler], tls: SSLContext | None = None
    ) -> Generator[str]:
        """Serve ``handler`` on a loopback port, over TLS when asked.

        Yields:
            The base URL of the peer.

        """
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        server.daemon_threads = True
        if tls is not None:
            server.socket = tls.wrap_socket(server.socket, server_side=True)
        Thread(target=server.serve_forever, daemon=True).start()
        scheme = "http" if tls is None else "https"
        try:
            yield f"{scheme}://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            server.server_close()

    @staticmethod
    def _call(
        api: FlextApi, path: str, *, prepared: bool
    ) -> p.Result[p.Api.HttpResponse]:
        """Read ``path`` by the verb method or by a prepared request.

        Returns:
            The outcome of the call.

        """
        return api.request(m.Api.HttpRequest(url=path)) if prepared else api.get(path)

    @FlextInfraTestRunner.nodes.mark.parametrize("prepared", [True, False])
    def test_the_settings_timeout_ends_a_slow_call(self, *, prepared: bool) -> None:
        """A server slower than ``settings.Api.timeout`` ends every kind of call."""
        release = Event()

        class Handler(BaseHTTPRequestHandler):
            """Peer that answers only after the client gave up."""

            @staticmethod
            def do_GET() -> None:
                """Hold the request until the test finishes."""
                release.wait(10)

        with self._peer(Handler) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(
                    Api={"base_url": base_url, "timeout": 0.2}
                )
            )
            started = time.monotonic()
            outcome = self._call(api, "/", prepared=prepared)
            elapsed = time.monotonic() - started
            release.set()
        tm.fail(outcome, has="timed out")
        tm.that(elapsed, lt=1.5)

    @FlextInfraTestRunner.nodes.mark.parametrize("prepared", [True, False])
    @FlextInfraTestRunner.nodes.mark.parametrize("verify", [True, False])
    def test_the_settings_tls_policy_decides_the_handshake(
        self, tmp_path: Path, *, verify: bool, prepared: bool
    ) -> None:
        """A self-signed peer is refused unless ``verify_ssl`` is off."""

        class Handler(BaseHTTPRequestHandler):
            """Peer behind a certificate no authority signed."""

            def do_GET(self) -> None:
                """Answer with an empty JSON object."""
                self.send_response(200)
                self.send_header("content-type", "application/json")
                self.end_headers()
                self.wfile.write(b"{}")

        pem = tmp_path / "peer.pem"
        tm.ok(
            u.Cli.run([
                "openssl",
                "req",
                "-x509",
                "-nodes",
                "-newkey",
                "rsa:2048",
                "-days",
                "1",
                "-subj",
                "/CN=127.0.0.1",
                "-keyout",
                str(pem),
                "-out",
                str(tmp_path / "cert.pem"),
            ])
        )
        tls = SSLContext(PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(tmp_path / "cert.pem", pem)
        with self._peer(Handler, tls) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(
                    Api={"base_url": base_url, "verify_ssl": verify}
                )
            )
            outcome = self._call(api, "/", prepared=prepared)
        if verify:
            tm.fail(outcome, has="certificate verify failed")
        else:
            tm.ok(outcome)

    @FlextInfraTestRunner.nodes.mark.parametrize("trusted", [True, False])
    @staticmethod
    def test_environment_proxies_follow_trust_env(
        monkeypatch: FlextInfraTestRunner.nodes.MonkeyPatch,
        *,
        trusted: bool,
    ) -> None:
        """An environment proxy is used only when ``trust_env`` allows it."""
        monkeypatch.setenv("http_proxy", "http://127.0.0.1:1")
        monkeypatch.setenv("no_proxy", "")
        monkeypatch.setenv("NO_PROXY", "")
        with u.Tests.http_server(b"{}") as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(
                    Api={"base_url": base_url, "trust_env": trusted}
                )
            )
            tm.that(api.get("/").success, eq=not trusted)

    def test_a_header_set_in_two_sources_is_sent_once(self) -> None:
        """Header names of different case are one header; credentials win defaults."""
        received: list[list[str]] = []

        class Handler(BaseHTTPRequestHandler):
            """Peer recording every ``Authorization`` line."""

            def do_GET(self) -> None:
                """Record the header and answer."""
                received.append(self.headers.get_all("authorization") or [])
                self.send_response(200)
                self.end_headers()

        with self._peer(Handler) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(
                    Api={
                        "base_url": base_url,
                        "default_headers": {"authorization": "Basic old"},
                    }
                ),
                credentials=self._bearer(),
            )
            tm.ok(api.get("/"))
        tm.that(received, eq=[["Bearer issued"]])

    def test_the_query_of_the_url_reaches_the_wire(self) -> None:
        """A query written in the URL is not dropped when no parameter is given."""
        paths: list[str] = []

        class Handler(BaseHTTPRequestHandler):
            """Peer recording the request target."""

            def do_GET(self) -> None:
                """Record the target and answer."""
                paths.append(self.path)
                self.send_response(200)
                self.end_headers()

        with self._peer(Handler) as base_url:
            api = FlextApi(runtime_settings=settings.clone(Api={"base_url": base_url}))
            tm.ok(api.get("/a?x=1&y=2"))
        tm.that(paths, eq=["/a?x=1&y=2"])

    @staticmethod
    def test_a_slow_issuer_does_not_stop_the_event_loop() -> None:
        """Other tasks run while the synchronous credential port waits."""
        issued = Event()

        class Issuer:
            """Credential source that waits for another task."""

            @staticmethod
            def call_headers() -> p.Result[Mapping[str, str]]:
                """Answer only after the event loop ran another task.

                Returns:
                    The header, or a failure when the loop stood still.

                """
                if not issued.wait(5):
                    return r[Mapping[str, str]].fail("the event loop was blocked")
                return r[Mapping[str, str]].ok({"Authorization": "Bearer issued"})

        async def exchange(base_url: str) -> p.Result[p.Api.HttpResponse]:
            client = FlextApiAsyncClient(
                runtime_settings=settings.clone(Api={"base_url": base_url}),
                credentials=Issuer(),
            )
            call = asyncio.create_task(client.request(m.Api.HttpRequest(url="/")))
            await asyncio.sleep(0.05)
            issued.set()
            return await call

        with u.Tests.http_server(b"{}") as base_url:
            tm.ok(asyncio.run(exchange(base_url)))

    @staticmethod
    def test_a_hostile_payload_key_cannot_flood_or_forge_the_error() -> None:
        """Keys of the payload are cut short, escaped and limited in number."""

        class Closed(m.StrictModel):
            """Payload that accepts no other field."""

        content = json.dumps({f"bad\nline{index}": 1 for index in range(500)}).encode()
        failure = tm.fail(
            u.Api.decode_response(
                m.Api.HttpResponse(status_code=200, content=content), Closed
            )
        )
        tm.that(failure, lacks="\n")
        tm.that(len(failure), lt=700)

    @staticmethod
    def test_both_ports_answer_the_same_request_alike() -> None:
        """A service that declares either port gets one answer from one peer."""

        async def ask(
            port: p.Api.AsyncRequester, request: m.Api.HttpRequest
        ) -> p.Result[p.Api.HttpResponse]:
            return await port.request(request)

        seen: list[m.Api.HttpRequest] = []
        request = m.Api.HttpRequest(method=c.Api.Method.GET, url="/orders")
        with u.Tests.http_server(b'{"name":"north"}', seen) as base_url:
            chosen = settings.clone(Api={"base_url": base_url})
            blocking: p.Api.Requester = FlextApi(runtime_settings=chosen)
            answers = (
                tm.ok(blocking.request(request)),
                tm.ok(
                    asyncio.run(
                        ask(FlextApiAsyncClient(runtime_settings=chosen), request)
                    )
                ),
            )
        tm.that(len(seen), eq=2)
        tm.that(answers[0].status_code, eq=answers[1].status_code)
        tm.that(answers[0].content, eq=answers[1].content)

    @staticmethod
    def test_a_long_transfer_budget_is_accepted() -> None:
        """The caller owns the budget; only non-positive values are refused."""
        tm.that(m.Api.HttpRequest(url="/", timeout=1800.0).timeout, eq=1800.0)
        with FlextInfraTestRunner.nodes.raises(c.ValidationError):
            m.Api.HttpRequest(url="/", timeout=0.0)
        with FlextInfraTestRunner.nodes.raises(c.ValidationError):
            settings.clone(Api={"timeout": 0.0})

    @FlextInfraTestRunner.nodes.mark.parametrize(
        ("status", "content", "error"),
        [
            (200, b'{"name":"alice"}', None),
            (200, b'{"name":["echo"]}', "name (string_type)"),
            (200, b'{"token":"echo"}', "name (missing)"),
            (200, b'["echo"]', "body (model_type)"),
            (200, b'{"token":"echo"', "body (json_invalid)"),
            (404, b'{"secret":"echo"}', "HTTP 404"),
        ],
    )
    @staticmethod
    def test_decode_requires_success_and_a_valid_model(
        status: int, content: bytes, error: str | None
    ) -> None:
        """Only a successful, valid payload becomes the declared model."""
        response = m.Api.HttpResponse(status_code=status, content=content)
        decoded = u.Api.decode_response(response, TestsFlextApiClientPorts.Peer)
        if error is None:
            tm.that(tm.ok(decoded).name, eq="alice")
        else:
            tm.that(tm.fail(decoded), has=error, lacks="echo")
            tm.that(repr(decoded), lacks="echo")
            tm.that(decoded.exception, none=True)

    @FlextInfraTestRunner.nodes.mark.parametrize(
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
        tm.that(u.Api.same_origin(left, right), eq=same)

    @staticmethod
    def test_basic_authorization_follows_rfc_7617() -> None:
        """The RFC example encodes exactly; an ambiguous username is refused."""
        tm.that(
            u.Api.basic_authorization("Aladdin", "open sesame"),
            eq="Basic QWxhZGRpbjpvcGVuIHNlc2FtZQ==",
        )
        with FlextInfraTestRunner.nodes.raises(ValueError):
            u.Api.basic_authorization("a:b", "c")

    @staticmethod
    def test_a_json_array_body_reaches_the_wire() -> None:
        """Every JSON document is a valid body, not only objects."""
        body: t.JsonValue = [{"id": 1}, {"id": 2}]
        with u.Tests.http_server(b"{}") as base_url:
            api = FlextApi(runtime_settings=settings.clone(Api={"base_url": base_url}))
            tm.that(tm.ok(api.post("/", data=body)).body, eq=body)


__all__: list[str] = ["TestsFlextApiClientPorts"]
