"""Contracts of the injected collaborators and effective settings of the client.

Every test talks to a real loopback server, so the assertions read what reached
the wire.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from ssl import PROTOCOL_TLS_SERVER, SSLContext
from threading import Event, Thread

import flext_infra

import tests
from tests import m, p, r, t


class TestsFlextApiClientPorts:
    """Credentials, pooling and settings of the public client."""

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

        with TestsFlextApiClientPorts._peer(Handler) as base_url:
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
        # The default poll makes every shutdown wait up to half a second.
        Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        scheme = "http" if tls is None else "https"
        try:
            yield f"{scheme}://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            server.server_close()

    @staticmethod
    def _self_signed(directory: Path) -> SSLContext:
        """Build the TLS context of a peer that no authority signed.

        Returns:
            The server context with its new certificate loaded.

        """
        key, certificate = directory / "peer.pem", directory / "cert.pem"
        tests.tm.ok(
            tests.u.Cli.run([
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
                str(key),
                "-out",
                str(certificate),
            ])
        )
        tls = SSLContext(PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(certificate, key)
        return tls

    @staticmethod
    def _call(
        api: tests.FlextApi, path: str, *, prepared: bool
    ) -> p.Result[p.Api.HttpResponse]:
        """Read ``path`` by the verb method or by a prepared request.

        Returns:
            The outcome of the call.

        """
        return api.request(m.Api.HttpRequest(url=path)) if prepared else api.get(path)

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize("prepared", [True, False])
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
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(
                    Api={"base_url": base_url, "timeout": 0.2}
                )
            )
            started = time.monotonic()
            outcome = self._call(api, "/", prepared=prepared)
            elapsed = time.monotonic() - started
            release.set()
        tests.tm.fail(outcome, has="timed out")
        tests.tm.that(elapsed, lt=1.5)

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize("prepared", [True, False])
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize("verify", [True, False])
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

        with self._peer(Handler, self._self_signed(tmp_path)) as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(
                    Api={"base_url": base_url, "verify_ssl": verify}
                )
            )
            outcome = self._call(api, "/", prepared=prepared)
        if verify:
            tests.tm.fail(outcome, has="certificate verify failed")
        else:
            tests.tm.ok(outcome)

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize("trusted", [True, False])
    @staticmethod
    def test_environment_proxies_follow_trust_env(
        monkeypatch: flext_infra.FlextInfraTestRunner.nodes.MonkeyPatch,
        *,
        trusted: bool,
    ) -> None:
        """An environment proxy is used only when ``trust_env`` allows it."""
        monkeypatch.setenv("http_proxy", "http://127.0.0.1:1")
        monkeypatch.setenv("no_proxy", "")
        monkeypatch.setenv("NO_PROXY", "")
        with tests.u.Tests.http_server(b"{}") as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(
                    Api={"base_url": base_url, "trust_env": trusted}
                )
            )
            tests.tm.that(api.get("/").success, eq=not trusted)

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
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(
                    Api={
                        "base_url": base_url,
                        "default_headers": {"authorization": "Basic old"},
                    }
                ),
                credentials=self._bearer(),
            )
            tests.tm.ok(api.get("/"))
        tests.tm.that(received, eq=[["Bearer issued"]])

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
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url})
            )
            tests.tm.ok(api.get("/a?x=1&y=2"))
        tests.tm.that(paths, eq=["/a?x=1&y=2"])

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "value", ["Bearer issued\n", " Bearer issued", "Bearer issu\u00e9d"]
    )
    @staticmethod
    def test_a_malformed_credential_is_never_quoted(value: str) -> None:
        """The failure names the header and stops before the wire."""
        seen: list[m.Api.HttpRequest] = []
        with tests.u.Tests.http_server(b"{}", seen) as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
                credentials=TestsFlextApiClientPorts.Credentials(
                    r[Mapping[str, str]].ok({"Authorization": value})
                ),
            )
            outcome = api.get("/orders")
        tests.tm.fail(outcome, has="Authorization", lacks="Bearer")
        tests.tm.that(repr(outcome), lacks="Bearer")
        tests.tm.that(repr(api), lacks="Credentials")
        tests.tm.that(seen, empty=True)

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("explicit", "sent"),
        [(None, "Basic dTpw"), ("Basic own", "Basic own")],
    )
    @staticmethod
    def test_a_declared_authorization_wins_over_the_url(
        explicit: str | None, sent: str
    ) -> None:
        """User information of the URL authenticates only when nothing else does."""
        seen: list[m.Api.HttpRequest] = []
        headers = {} if explicit is None else {"authorization": explicit}
        with tests.u.Tests.http_server(b"{}", seen) as base_url:
            url = base_url.replace("://", "://u:p@")
            tests.tm.ok(tests.FlextApi().get(f"{url}/orders", headers=headers))
        tests.tm.that(TestsFlextApiClientPorts._authorization(seen[0]), eq=sent)

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "url",
        ["http://h:99999/x", "http://[bad/x", "http://u:secret/x@h/", "http://h/\x00"],
    )
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize("prepared", [True, False])
    def test_an_invalid_url_is_a_failure(self, url: str, *, prepared: bool) -> None:
        """A URL the transport cannot address fails without being quoted."""
        api = tests.FlextApi(credentials=self._bearer())
        tests.tm.fail(
            self._call(api, url, prepared=prepared), has="URL is not valid", lacks="h"
        )

    def test_an_invalid_base_url_is_a_failure(self) -> None:
        """The origin of the credential is unknown, so nothing is sent."""
        api = tests.FlextApi(
            runtime_settings=tests.settings.clone(Api={"base_url": "http://h:99999"}),
            credentials=self._bearer(),
        )
        tests.tm.fail(api.get("https://api.example/x"), has="URL is not valid")

    @staticmethod
    def test_an_oversized_query_is_a_failure() -> None:
        """A query the transport refuses ends every kind of call as a failure."""
        call = m.Api.HttpRequest(url="http://h/", query_params={"q": "x" * 70_000})
        client = tests.FlextApi().client
        tests.tm.fail(client.request(call), has="URL is not valid")
        tests.tm.fail(client.request_wire(call), has="URL is not valid")
        tests.tm.fail(
            asyncio.run(tests.FlextApiAsyncClient(credentials=None).request(call)),
            has="URL is not valid",
        )

    @staticmethod
    def test_a_header_name_that_cannot_be_sent_is_a_failure() -> None:
        """A name outside ASCII is refused like a malformed value."""
        outcome = tests.FlextApi().get("http://h/", headers={"X-\u00e9": "v"})
        tests.tm.fail(outcome, has="cannot be sent")

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "asynchronous", [True, False]
    )
    def test_each_tls_name_has_its_own_handshake(
        self, tmp_path: Path, *, asynchronous: bool
    ) -> None:
        """A pooled connection checked for one name never serves another name."""
        names: list[str | None] = []

        class Handler(BaseHTTPRequestHandler):
            """Keep-alive peer."""

            protocol_version = "HTTP/1.1"

            def do_GET(self) -> None:
                """Answer with an empty JSON object."""
                self.send_response(200)
                self.send_header("content-length", "2")
                self.end_headers()
                self.wfile.write(b"{}")

        tls = self._self_signed(tmp_path)
        tls.sni_callback = lambda _socket, name, _context: names.append(name)
        requested = ["a.example", "b.example"]
        with self._peer(Handler, tls) as base_url:
            settings = tests.settings.clone(
                Api={"base_url": base_url, "verify_ssl": False}
            )
            calls = [
                m.Api.HttpRequest(url="/", sni_hostname=name) for name in requested
            ]

            async def exchange() -> None:
                client = tests.FlextApiAsyncClient(
                    runtime_settings=settings, credentials=None
                )
                async with client as api:
                    for call in calls:
                        tests.tm.ok(await api.request(call))

            if asynchronous:
                asyncio.run(exchange())
            else:
                with tests.FlextApi(runtime_settings=settings) as api:
                    for call in calls:
                        tests.tm.ok(api.request(call))
        tests.tm.that(names, eq=requested)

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
            client = tests.FlextApiAsyncClient(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
                credentials=Issuer(),
            )
            call = asyncio.create_task(client.request(m.Api.HttpRequest(url="/")))
            await asyncio.sleep(0.05)
            issued.set()
            return await call

        with tests.u.Tests.http_server(b"{}") as base_url:
            tests.tm.ok(asyncio.run(exchange(base_url)))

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
