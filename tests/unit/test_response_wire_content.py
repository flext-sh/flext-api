"""Public HTTP client contract for parsed and exact response payloads.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from http import HTTPStatus

from flext_infra import FlextInfraTestRunner

from tests import FlextApi, c, m, settings, t, tm, u


class TestsFlextApiResponseWireContent:
    """The public client preserves wire bytes beside the validated JSON body."""

    @staticmethod
    def test_request_preserves_wire_content_and_typed_body() -> None:
        """A real local exchange exposes both raw bytes and parsed JSON."""
        payload = b'{"answer":"ok"}'
        with u.Tests.http_server(payload) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(Api={"base_url": base_url}),
            )
            result = api.request(m.Api.HttpRequest(url=base_url, method="GET"))

        tm.ok(result.success)
        tm.that(result.value.content, eq=payload)
        tm.that(result.value.body, eq={"answer": "ok"})

    @staticmethod
    def test_absolute_query_reaches_the_wire() -> None:
        """An absolute URL keeps its query instead of being rebased or emptied."""
        seen: list[m.Api.HttpRequest] = []
        with u.Tests.http_server(b'{"ok":true}', seen) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(Api={"base_url": base_url}),
            )
            result = api.request(m.Api.HttpRequest(url=f"{base_url}/extracts?pagina=2"))

        tm.ok(result.success)
        tm.that([request.url for request in seen], eq=["/extracts?pagina=2"])

    @FlextInfraTestRunner.nodes.mark.parametrize(
        ("method", "status", "accepted"),
        [
            ("GET", HTTPStatus.OK, False),
            ("GET", HTTPStatus.NO_CONTENT, True),
            ("GET", HTTPStatus.NOT_MODIFIED, True),
            ("HEAD", HTTPStatus.OK, True),
        ],
    )
    @staticmethod
    def test_only_http_decides_that_an_answer_has_no_content(
        method: str, status: HTTPStatus, *, accepted: bool
    ) -> None:
        """An empty JSON answer fails, unless it answers HEAD or is a 204 or 304."""
        with u.Tests.http_server(b"", status=status) as base_url:
            api = FlextApi(runtime_settings=settings.clone(Api={"base_url": base_url}))
            outcome = api.request(
                m.Api.HttpRequest.model_validate({"url": base_url, "method": method})
            )

        if accepted:
            response = tm.ok(outcome)
            tm.that(
                (response.status_code, response.content, response.body),
                eq=(status, b"", b""),
            )
        else:
            tm.fail(outcome, has="JSON deserialization failed")

    @staticmethod
    def test_request_wire_preserves_a_bodyless_non_200() -> None:
        """The raw wire contract keeps the status and empty content."""
        with u.Tests.http_server(b"", status=204) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(Api={"base_url": base_url}),
            )
            result = api.client.request_wire(m.Api.HttpRequest(url=base_url))

        tm.ok(result.success)
        tm.that(result.value.status_code, eq=204)
        tm.that(result.value.content, eq=b"")
        tm.that(result.value.headers, lacks="content-length")

    @FlextInfraTestRunner.nodes.mark.parametrize(
        ("path", "payload", "status", "expected", "client_error"),
        [
            (
                "/users",
                b'[{"id":1,"name":"Alice"}]',
                200,
                [{"id": 1, "name": "Alice"}],
                False,
            ),
            (
                "/users/1",
                b'{"id":1,"name":"Test User"}',
                200,
                {"id": 1, "name": "Test User"},
                False,
            ),
            (
                "/users/404",
                b'{"error":"not found"}',
                404,
                {"error": "not found"},
                True,
            ),
        ],
    )
    @staticmethod
    def test_get_users_preserves_the_http_response(
        path: str,
        payload: bytes,
        status: int,
        expected: t.Api.ResponseBody,
        *,
        client_error: bool,
    ) -> None:
        """GET uses the real client and retains the server's status and body."""
        seen: list[m.Api.HttpRequest] = []
        with u.Tests.http_server(payload, seen, status) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(Api={"base_url": base_url}),
            )
            result = api.get(path)

        tm.ok(result.success)
        response = result.unwrap()
        tm.that(response.status_code, eq=status)
        tm.that(response.body, eq=expected)
        tm.that(response.content, eq=payload)
        tm.that(response.client_error, eq=client_error)
        tm.that(response.success, eq=not client_error)
        tm.that([request.url for request in seen], eq=[path])

    @staticmethod
    def test_create_and_list_orders_uses_received_request_bytes() -> None:
        """POST serializes an order that a later GET reads from the HTTP peer."""
        order: t.JsonMapping = {"item": "book", "quantity": 2}
        seen: list[m.Api.HttpRequest] = []
        with u.Tests.http_server(b"[]", seen) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(Api={"base_url": base_url}),
            )
            create_result = api.post("/orders", data=dict(order))
            tm.ok(create_result.success)
            created = create_result.unwrap()
            tm.that(created.status_code, eq=201)
            tm.that(created.body, eq=order)

            list_result = api.get("/orders")
            tm.ok(list_result.success)
            listed = list_result.unwrap()
            tm.that(listed.status_code, eq=200)
            tm.that(listed.body, eq=[order])

        tm.that([request.method for request in seen], eq=["POST", "GET"])
        tm.that([request.url for request in seen], eq=["/orders", "/orders"])
        tm.that(seen[0].body, eq=created.content)

    @staticmethod
    def test_get_merges_settings_headers_and_request_options() -> None:
        """Injected defaults, explicit headers and query options reach the wire."""
        seen: list[m.Api.HttpRequest] = []
        request_headers = {"X-Override": "request"}
        with u.Tests.http_server(b"[]", seen) as base_url:
            runtime_settings = settings.clone(
                Api={
                    "base_url": base_url,
                    "default_headers": {
                        "X-Client": "configured",
                        "X-Override": "configured",
                    },
                },
            )
            api = FlextApi(runtime_settings=runtime_settings)
            result = api.get(
                "/users",
                headers=request_headers,
                request_kwargs={"params": {"limit": "10"}},
            )

        tm.ok(result.success)
        tm.that([request.url for request in seen], eq=["/users?limit=10"])
        headers = {name.lower(): value for name, value in seen[0].headers.items()}
        tm.that(
            headers["x-client"],
            eq=runtime_settings.Api.default_headers["X-Client"],
        )
        tm.that(headers["x-override"], eq=request_headers["X-Override"])

    @FlextInfraTestRunner.nodes.mark.parametrize("entry", ["get", "request"])
    @staticmethod
    def test_malformed_json_returns_a_failed_result(entry: str) -> None:
        """A real HTTP response with invalid JSON fails at the public decoder."""
        seen: list[m.Api.HttpRequest] = []
        with u.Tests.http_server(b"{", seen) as base_url:
            api = FlextApi(
                runtime_settings=settings.clone(Api={"base_url": base_url}),
            )
            result = (
                api.get("/invalid-json")
                if entry == "get"
                else api.request(m.Api.HttpRequest(url=f"{base_url}/invalid-json"))
            )

        tm.ok(result.failure)
        tm.that(result.error, has="JSON deserialization")
        tm.that([request.url for request in seen], eq=["/invalid-json"])
        cause = tm.instance(result.exception, c.ValidationError)
        tm.that(cause.__traceback__, none=False)
        tm.that(cause.errors()[0]["type"], eq="json_invalid")
        tm.that(result.error_code, none=True)
        tm.that(result.error_data, none=True)
