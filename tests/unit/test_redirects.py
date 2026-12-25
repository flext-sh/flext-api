"""Redirect contract of the public clients, read on real loopback servers.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from ssl import SSLContext
from threading import Event

from flext_infra import FlextInfraTestRunner

from tests import FlextApi, FlextApiAsyncClient, m, p, r, settings, tm, u


class TestsFlextApiRedirects:
    """A read follows up to the declared limit, and secrets never travel."""

    class Credentials:
        """Credential source with one bearer token."""

        @staticmethod
        def call_headers() -> p.Result[Mapping[str, str]]:
            """Return the bearer header."""
            return r[Mapping[str, str]].ok({"Authorization": "Bearer issued"})

    @staticmethod
    @contextmanager
    def _maze(
        routes: Mapping[str, str],
        seen: list[tuple[str, str, dict[str, str]]],
        tls: SSLContext | None = None,
    ) -> Generator[str]:
        """Serve one redirect per route, and an empty object anywhere else.

        Yields:
            The base URL; ``seen`` collects method, path and headers.

        """

        class Handler(BaseHTTPRequestHandler):
            """Peer that sends each reader where the route says."""

            def answer(self) -> None:
                """Record the request, then redirect or answer it."""
                seen.append((
                    self.command,
                    self.path,
                    {name.lower(): value for name, value in self.headers.items()},
                ))
                target = routes.get(self.path)
                self.send_response(200 if target is None else 302)
                if target is not None:
                    self.send_header("location", target)
                    self.send_header("set-cookie", f"sid={self.path}")
                self.send_header("content-type", "application/json")
                self.send_header("content-length", "2")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(b"{}")

            def do_GET(self) -> None:
                """Answer a read."""
                self.answer()

            def do_HEAD(self) -> None:
                """Answer a read without its body."""
                self.answer()

            def do_POST(self) -> None:
                """Answer a write."""
                self.answer()

        with u.Tests.peer(Handler, tls) as base_url:
            yield base_url

    @FlextInfraTestRunner.nodes.mark.parametrize("asynchronous", [False, True])
    @FlextInfraTestRunner.nodes.mark.parametrize(
        ("limit", "method", "status", "reads"),
        [
            (0, "GET", 302, 1),
            (2, "GET", 200, 3),
            (3, "HEAD", 200, 3),
            (1, "GET", None, 2),
            (2, "POST", 302, 1),
        ],
    )
    @staticmethod
    def test_a_read_follows_up_to_the_declared_limit(
        limit: int, method: str, status: int | None, reads: int, *, asynchronous: bool
    ) -> None:
        """The limit decides, a write never follows, and the end names itself."""
        seen: list[tuple[str, str, dict[str, str]]] = []
        routes = {"/a?q=1": "/b", "/b": "c#part"}
        with TestsFlextApiRedirects._maze(routes, seen) as base_url:
            options = settings.clone(Api={"base_url": base_url, "max_redirects": limit})
            call = m.Api.HttpRequest(method=method, url="/a", query_params={"q": "1"})
            result = (
                asyncio.run(FlextApiAsyncClient(runtime_settings=options).request(call))
                if asynchronous
                else FlextApi(runtime_settings=options).request(call)
            )
            if status is None:
                tm.fail(result, has="redirect limit")
            else:
                response = tm.ok(result)
                tm.that(response.status_code, eq=status)
                tm.that(
                    response.url,
                    eq=f"{base_url}/{'c#part' if status == HTTPStatus.OK else 'a?q=1'}",
                )
        tm.that([entry[0] for entry in seen], eq=[method] * reads)

    def test_a_redirect_to_another_origin_leaves_every_secret(self) -> None:
        """Nothing that names the caller crosses, nor returns with the exchange."""
        home: list[tuple[str, str, dict[str, str]]] = []
        abroad: list[tuple[str, str, dict[str, str]]] = []
        outside: dict[str, str] = {}
        inside: dict[str, str] = {}
        with (
            self._maze(inside, home) as base_url,
            self._maze(outside, abroad) as other_url,
        ):
            inside |= {
                "/start": "/near",
                "/near": f"{other_url}/far",
                "/back": "/again",
            }
            outside["/far"] = f"{base_url}/back"
            api = FlextApi(
                runtime_settings=settings.clone(
                    Api={
                        "base_url": base_url,
                        "max_redirects": 5,
                        "default_headers": {
                            "X-Tenant": "secret",
                            "User-Agent": "flext",
                        },
                    }
                ),
                credentials=self.Credentials(),
            )
            response = tm.ok(api.get("/start", headers={"X-Api-Key": "secret"}))
            tm.that(response.url, eq=f"{base_url}/again")
        private = {"authorization", "x-tenant", "x-api-key"}
        tm.that(
            [sorted(private & set(entry[2])) for entry in (*home, *abroad)],
            eq=[sorted(private), sorted(private), [], [], []],
        )
        tm.that({entry[2]["user-agent"] for entry in (*home, *abroad)}, eq={"flext"})

    @FlextInfraTestRunner.nodes.mark.parametrize("asynchronous", [False, True])
    @FlextInfraTestRunner.nodes.mark.parametrize(
        "location",
        [
            "file:///etc/passwd",
            "javascript:1",
            "mailto:a@b",
            "http://[::1/x",
            "http://127.0.0.1:99999/x",
            "http://127.0.0.1:-1/x",
        ],
    )
    def test_an_address_that_cannot_be_called_is_a_failure(
        self, location: str, *, asynchronous: bool
    ) -> None:
        """A peer can neither raise in the client nor end as a good answer."""
        seen: list[tuple[str, str, dict[str, str]]] = []
        with self._maze({"/a": location}, seen) as base_url:
            tm.fail(
                self._read(base_url, asynchronous=asynchronous),
                has="URL is not valid",
                lacks=location,
            )
        tm.that(len(seen), eq=1)

    @FlextInfraTestRunner.nodes.mark.parametrize("asynchronous", [False, True])
    def test_a_host_that_cannot_be_encoded_is_a_failure(
        self, *, asynchronous: bool
    ) -> None:
        """The peer names a host outside IDNA, and the client does not raise."""
        with self._maze({"/a": "http://a..b/x"}, []) as base_url:
            tm.fail(self._read(base_url, asynchronous=asynchronous), lacks="a..b")

    @staticmethod
    def _read(base_url: str, *, asynchronous: bool) -> p.Result[p.Api.HttpResponse]:
        """Read ``/a`` twice through one pool, following up to five redirects.

        Returns:
            The second outcome, or the first failure.

        """
        options = settings.clone(Api={"base_url": base_url, "max_redirects": 5})
        call = m.Api.HttpRequest(url="/a")

        async def exchange() -> p.Result[p.Api.HttpResponse]:
            async with FlextApiAsyncClient(runtime_settings=options) as client:
                first = await client.request(call)
                return first if first.failure else await client.request(call)

        if asynchronous:
            return asyncio.run(exchange())
        with FlextApi(runtime_settings=options) as api:
            return api.request(call).flat_map(lambda _first: api.request(call))

    @FlextInfraTestRunner.nodes.mark.parametrize("asynchronous", [False, True])
    def test_the_cookies_of_a_pool_stay_at_home(self, *, asynchronous: bool) -> None:
        """A cookie jar ignores the port, so the pool never leaves the origin."""
        home: list[tuple[str, str, dict[str, str]]] = []
        abroad: list[tuple[str, str, dict[str, str]]] = []
        inside: dict[str, str] = {}
        with (
            self._maze(inside, home) as base_url,
            self._maze({"/far": f"{base_url}/back"}, abroad) as other_url,
        ):
            inside["/a"] = f"{other_url}/far"
            tm.ok(self._read(base_url, asynchronous=asynchronous))
        tm.that(
            [(entry[1], entry[2].get("cookie")) for entry in (*home, *abroad)],
            eq=[
                ("/a", None),
                ("/back", None),
                ("/a", "sid=/a"),
                ("/back", None),
                ("/far", None),
                ("/far", None),
            ],
        )

    @staticmethod
    def test_the_peer_never_chooses_the_user() -> None:
        """User information of the caller stays at home; that of a peer is dropped."""
        home: list[tuple[str, str, dict[str, str]]] = []
        inside: dict[str, str] = {"/a": "/b"}
        abroad: list[tuple[str, str, dict[str, str]]] = []
        with (
            TestsFlextApiRedirects._maze(inside, home) as base_url,
            TestsFlextApiRedirects._maze({}, abroad) as other_url,
        ):
            inside["/b"] = f"{base_url.replace('://', '://evil:pw@')}/c"
            inside["/d"] = f"{other_url.replace('://', '://evil:pw@')}/e"
            options = settings.clone(Api={"max_redirects": 5})
            api = FlextApi(runtime_settings=options)
            mine = tm.ok(api.get(f"{base_url.replace('://', '://u:p@')}/a"))
            tm.ok(api.get(f"{base_url}/a"))
            tm.ok(api.get(f"{base_url}/d"))
            tm.ok(api.get(f"{base_url.replace('://', '://u:p@')}/d"))
        tm.that(mine.url, eq=f"{base_url}/c")
        tm.that(
            [entry[2].get("authorization") for entry in (*home, *abroad)],
            eq=["Basic dTpw"] * 3 + [None] * 4 + ["Basic dTpw"] + [None] * 2,
        )

    @staticmethod
    def test_a_read_with_a_body_is_not_repeated() -> None:
        """The redirect is the answer, because following it would lose the body."""
        seen: list[tuple[str, str, dict[str, str]]] = []
        with TestsFlextApiRedirects._maze({"/a": "/b"}, seen) as base_url:
            options = settings.clone(Api={"base_url": base_url, "max_redirects": 5})
            call = m.Api.HttpRequest(url="/a", body=b"{}")
            wire = tm.ok(FlextApi(runtime_settings=options).client.request_wire(call))
        tm.that((wire.status_code, len(seen)), eq=(302, 1))

    def test_the_tls_exception_ends_with_the_origin(self, tmp_path: Path) -> None:
        """TLS name and self-signed policy belong to the service that declared them."""
        names: list[str | None] = []
        inside = {"/a": "/b"}
        call = m.Api.HttpRequest(url="/a", verify_tls=False, sni_hostname="a.example")
        tls, other = u.Tests.self_signed(tmp_path), u.Tests.self_signed(tmp_path)
        tls.sni_callback = lambda _socket, name, _context: names.append(name)
        other.sni_callback = lambda _socket, name, _context: names.append(name)
        with (
            self._maze(inside, [], tls) as base_url,
            self._maze({}, [], other) as other_url,
        ):
            options = settings.clone(Api={"base_url": base_url, "max_redirects": 5})
            api = FlextApi(runtime_settings=options)
            tm.ok(api.request(call))
            tm.that(names, eq=["a.example"] * 2)
            inside["/b"] = f"{other_url}/far"
            tm.fail(api.request(call), has="certificate verify failed")
        tm.that(names, eq=[*["a.example"] * 4, None])

    @staticmethod
    def test_the_budget_of_the_request_covers_each_call() -> None:
        """A redirect does not return the call to the configured timeout."""
        release = Event()

        class Handler(BaseHTTPRequestHandler):
            """Peer that redirects to an address that never answers."""

            def do_GET(self) -> None:
                """Redirect the first address and hold the second."""
                if self.path == "/slow":
                    release.wait(5)
                    return
                self.send_response(HTTPStatus.FOUND)
                self.send_header("location", "/slow")
                self.send_header("content-length", "0")
                self.end_headers()

        with u.Tests.peer(Handler) as base_url:
            options = settings.clone(Api={"base_url": base_url, "max_redirects": 1})
            call = m.Api.HttpRequest(url="/a", timeout=0.2)
            started = time.monotonic()
            outcome = FlextApi(runtime_settings=options).request(call)
            elapsed = time.monotonic() - started
            release.set()
        tm.fail(outcome, has="timed out")
        tm.that(elapsed, lt=2)
