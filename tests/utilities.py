"""Test utilities for flext-api.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from ssl import PROTOCOL_TLS_SERVER, SSLContext
from threading import Thread

from flext_tests import FlextTestsUtilities, tm

from tests import FlextApiUtilities, m


class TestsFlextApiUtilities(FlextTestsUtilities, FlextApiUtilities):
    """Test utilities for flext-api — composes the package utilities."""

    class Tests(FlextTestsUtilities.Tests):
        """Shared setup for the public HTTP contract."""

        @staticmethod
        @contextmanager
        def http_server(
            payload: bytes,
            seen: list[m.Api.HttpRequest] | None = None,
            status: int = 200,
        ) -> Generator[str]:
            """Serve bytes and retain POSTed JSON documents on a real local socket.

            Yields:
                The base URL on the operating system's chosen loopback port.

            """
            documents: list[bytes] = []

            class Handler(BaseHTTPRequestHandler):
                """Bounded HTTP peer for wire-level request and response checks."""

                def do_GET(self) -> None:
                    """Return the configured bytes or the received JSON documents."""
                    body = b"[" + b",".join(documents) + b"]" if documents else payload
                    self.send_payload(body, status)

                def do_POST(self) -> None:
                    """Echo a received document and make it available to GET."""
                    content_length = self.headers.get("Content-Length")
                    if content_length is None:
                        self.send_error(411)
                        return
                    body = self.rfile.read(int(content_length))
                    documents.append(body)
                    self.send_payload(body, 201, request_body=body)

                def send_payload(
                    self,
                    body: bytes,
                    status_code: int,
                    *,
                    request_body: bytes = b"",
                ) -> None:
                    """Record the wire request and write one JSON response."""
                    if seen is not None:
                        seen.append(
                            m.Api.HttpRequest(
                                method=self.command,
                                url=self.path,
                                headers=dict(self.headers.items()),
                                body=request_body,
                            ),
                        )
                    self.send_response(status_code)
                    self.send_header("content-type", "application/json")
                    if status_code != HTTPStatus.NO_CONTENT:
                        self.send_header("content-length", str(len(body)))
                    self.end_headers()
                    if body:
                        self.wfile.write(body)

            with TestsFlextApiUtilities.Tests.peer(Handler) as base_url:
                yield base_url

        @staticmethod
        @contextmanager
        def peer(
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
        def self_signed(directory: Path) -> SSLContext:
            """Build the TLS context of a peer that no authority signed.

            Returns:
                The server context with its new certificate loaded.

            """
            key, certificate = directory / "peer.pem", directory / "cert.pem"
            tm.ok(
                FlextApiUtilities.Cli.run([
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


u = TestsFlextApiUtilities

__all__: list[str] = ["TestsFlextApiUtilities", "u"]
