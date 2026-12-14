"""Public HTTP client contract for parsed and exact response payloads.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_infra

import tests
from tests import c, m, t


class TestsFlextApiResponseWireContent:
    """The public client preserves wire bytes beside the validated JSON body."""

    @staticmethod
    def test_request_preserves_wire_content_and_typed_body() -> None:
        """A real local exchange exposes both raw bytes and parsed JSON."""
        payload = b'{"answer":"ok"}'
        with tests.u.Tests.http_server(payload) as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
            )
            result = api.request(m.Api.HttpRequest(url=base_url, method="GET"))

        tests.tm.ok(result.success)
        tests.tm.that(result.value.content, eq=payload)
        tests.tm.that(result.value.body, eq={"answer": "ok"})

    @staticmethod
    def test_absolute_query_reaches_the_wire() -> None:
        """An absolute URL keeps its query instead of being rebased or emptied."""
        seen: list[m.Api.HttpRequest] = []
        with tests.u.Tests.http_server(b'{"ok":true}', seen) as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
            )
            result = api.request(m.Api.HttpRequest(url=f"{base_url}/extracts?pagina=2"))

        tests.tm.ok(result.success)
        tests.tm.that([request.url for request in seen], eq=["/extracts?pagina=2"])

    @staticmethod
    def test_request_wire_preserves_a_bodyless_non_200() -> None:
        """The raw wire contract keeps the status and empty content."""
        with tests.u.Tests.http_server(b"", status=204) as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
            )
            result = api.client.request_wire(m.Api.HttpRequest(url=base_url))

        tests.tm.ok(result.success)
        tests.tm.that(result.value.status_code, eq=204)
        tests.tm.that(result.value.content, eq=b"")
        tests.tm.that(result.value.headers, lacks="content-length")

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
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
        with tests.u.Tests.http_server(payload, seen, status) as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
            )
            result = api.get(path)

        tests.tm.ok(result.success)
        response = result.unwrap()
        tests.tm.that(response.status_code, eq=status)
        tests.tm.that(response.body, eq=expected)
        tests.tm.that(response.content, eq=payload)
        tests.tm.that(response.client_error, eq=client_error)
        tests.tm.that(response.success, eq=not client_error)
        tests.tm.that([request.url for request in seen], eq=[path])

    @staticmethod
    def test_create_and_list_orders_uses_received_request_bytes() -> None:
        """POST serializes an order that a later GET reads from the HTTP peer."""
        order: t.JsonMapping = {"item": "book", "quantity": 2}
        seen: list[m.Api.HttpRequest] = []
        with tests.u.Tests.http_server(b"[]", seen) as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
            )
            create_result = api.post("/orders", data=dict(order))
            tests.tm.ok(create_result.success)
            created = create_result.unwrap()
            tests.tm.that(created.status_code, eq=201)
            tests.tm.that(created.body, eq=order)

            list_result = api.get("/orders")
            tests.tm.ok(list_result.success)
            listed = list_result.unwrap()
            tests.tm.that(listed.status_code, eq=200)
            tests.tm.that(listed.body, eq=[order])

        tests.tm.that([request.method for request in seen], eq=["POST", "GET"])
        tests.tm.that([request.url for request in seen], eq=["/orders", "/orders"])
        tests.tm.that(seen[0].body, eq=created.content)

    @staticmethod
    def test_get_merges_settings_headers_and_request_options() -> None:
        """Injected defaults, explicit headers and query options reach the wire."""
        seen: list[m.Api.HttpRequest] = []
        request_headers = {"X-Override": "request"}
        with tests.u.Tests.http_server(b"[]", seen) as base_url:
            runtime_settings = tests.settings.clone(
                Api={
                    "base_url": base_url,
                    "default_headers": {
                        "X-Client": "configured",
                        "X-Override": "configured",
                    },
                },
            )
            api = tests.FlextApi(runtime_settings=runtime_settings)
            result = api.get(
                "/users",
                headers=request_headers,
                request_kwargs={"params": {"limit": "10"}},
            )

        tests.tm.ok(result.success)
        tests.tm.that([request.url for request in seen], eq=["/users?limit=10"])
        headers = {name.lower(): value for name, value in seen[0].headers.items()}
        tests.tm.that(
            headers["x-client"],
            eq=runtime_settings.Api.default_headers["X-Client"],
        )
        tests.tm.that(headers["x-override"], eq=request_headers["X-Override"])

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "entry", ["get", "request"]
    )
    @staticmethod
    def test_malformed_json_returns_a_failed_result(entry: str) -> None:
        """A real HTTP response with invalid JSON fails at the public decoder."""
        seen: list[m.Api.HttpRequest] = []
        with tests.u.Tests.http_server(b"{", seen) as base_url:
            api = tests.FlextApi(
                runtime_settings=tests.settings.clone(Api={"base_url": base_url}),
            )
            result = (
                api.get("/invalid-json")
                if entry == "get"
                else api.request(m.Api.HttpRequest(url=f"{base_url}/invalid-json"))
            )

        tests.tm.ok(result.failure)
        tests.tm.that(result.error, has="JSON deserialization")
        tests.tm.that([request.url for request in seen], eq=["/invalid-json"])
        cause = tests.tm.instance(result.exception, c.ValidationError)
        tests.tm.that(cause.__traceback__, none=False)
        tests.tm.that(cause.errors()[0]["type"], eq="json_invalid")
        tests.tm.that(result.error_code, none=True)
        tests.tm.that(result.error_data, none=True)
