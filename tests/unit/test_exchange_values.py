"""Contracts of the values exchanged with a peer: origins, headers and payloads.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import asyncio
import json

from flext_infra import FlextInfraTestRunner

from tests import FlextApi, FlextApiAsyncClient, c, m, p, settings, t, tm, u


class TestsFlextApiExchangeValues:
    """Decoding, origin comparison, limits and the answer of each port."""

    class Peer(m.BaseModel):
        """Declared payload of the decoding cases."""

        name: str

    @staticmethod
    def test_a_received_cookie_stays_with_the_shared_connections() -> None:
        """The peer's cookie returns on calls that share the block's connections."""
        seen: list[m.Api.HttpRequest] = []
        with u.Tests.http_server(b"{}", seen, cookie="visit=north") as base_url:
            api = FlextApi(runtime_settings=settings.clone(Api={"base_url": base_url}))
            with api:
                tm.ok(api.get("/first"))
                tm.ok(
                    api.request(
                        m.Api.HttpRequest(
                            method=c.Api.Method.GET,
                            url="/own-connection",
                            verify_tls=not api.settings.Api.verify_ssl,
                        )
                    )
                )
                tm.ok(api.get("/second"))
            tm.ok(api.get("/outside"))
            with api:
                tm.ok(api.get("/new-block"))
        sent = {
            request.url: {key.lower() for key in request.headers} for request in seen
        }
        tm.that({url for url, keys in sent.items() if "cookie" in keys}, eq={"/second"})

    @staticmethod
    def test_a_received_cookie_stays_with_the_async_shared_connections() -> None:
        """The async port keeps the peer's cookie within one block only."""

        async def exchange(client: FlextApiAsyncClient) -> None:
            async with client:
                tm.ok(await client.request(m.Api.HttpRequest(url="/first")))
                tm.ok(await client.request(m.Api.HttpRequest(url="/second")))
            tm.ok(await client.request(m.Api.HttpRequest(url="/outside")))

        seen: list[m.Api.HttpRequest] = []
        with u.Tests.http_server(b"{}", seen, cookie="visit=north") as base_url:
            chosen = settings.clone(Api={"base_url": base_url})
            asyncio.run(exchange(FlextApiAsyncClient(runtime_settings=chosen)))
        sent = {
            request.url: {key.lower() for key in request.headers} for request in seen
        }
        tm.that({url for url, keys in sent.items() if "cookie" in keys}, eq={"/second"})

    @staticmethod
    def test_execute_logs_only_the_names_of_its_arguments(
        capsys: t.Tests.CaptureFixture[str],
    ) -> None:
        """A value handed to ``execute`` never reaches the log."""
        original_settings, original_options = u.logging_settings(), u.logging_options()
        try:
            u.configure_structlog(
                settings=m.StructlogOptions(async_logging=False),
                runtime_settings=u.resolve_logging_settings(log_level=c.LogLevel.INFO),
            )
            tm.ok(FlextApi().execute(account="example-value"))
            logged = "".join(capsys.readouterr())
        finally:
            u.configure_structlog(
                settings=original_options, runtime_settings=original_settings
            )
        tm.that(logged, has="account")
        tm.that(logged, lacks="example-value")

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
        decoded = u.Api.decode_response(response, TestsFlextApiExchangeValues.Peer)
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


__all__: list[str] = ["TestsFlextApiExchangeValues"]
