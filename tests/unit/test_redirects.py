"""Redirect contract of the public clients, read on real loopback servers.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import asyncio
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from flext_infra import FlextInfraTestRunner

from tests import FlextApi, FlextApiAsyncClient, m, p, r, settings, tm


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
        routes: Mapping[str, str], seen: list[tuple[str, str, dict[str, str]]]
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

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        # The default poll makes every shutdown wait up to half a second.
        Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            server.server_close()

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
            inside |= {"/start": "/near", "/near": f"{other_url}/far"}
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
            tm.that(response.url, eq=f"{base_url}/back")
        private = {"authorization", "x-tenant", "x-api-key"}
        tm.that(
            [sorted(private & set(entry[2])) for entry in (*home, *abroad)],
            eq=[sorted(private), sorted(private), [], []],
        )
        tm.that({entry[2]["user-agent"] for entry in (*home, *abroad)}, eq={"flext"})

    @staticmethod
    def test_a_redirect_outside_http_is_a_failure() -> None:
        """An address of another scheme is neither called nor joined to the base."""
        seen: list[tuple[str, str, dict[str, str]]] = []
        routes = {"/a": "file:///etc/passwd"}
        with TestsFlextApiRedirects._maze(routes, seen) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(
                    Api={"base_url": base_url, "max_redirects": 5}
                )
            )
            tm.fail(api.get("/a"), has="URL is not valid")
        tm.that(len(seen), eq=1)
