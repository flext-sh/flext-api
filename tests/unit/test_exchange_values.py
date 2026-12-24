"""Contracts of the values exchanged with a peer: origins, headers and payloads.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import json

import flext_infra

import tests
from tests import m


class TestsFlextApiExchangeValues:
    """Decoding, origin comparison and limits, without a connection."""

    class Peer(m.BaseModel):
        """Declared payload of the decoding cases."""

        name: str

    @staticmethod
    def test_a_hostile_payload_key_cannot_flood_or_forge_the_error() -> None:
        """Keys of the payload are cut short, escaped and limited in number."""

        class Closed(m.StrictModel):
            """Payload that accepts no other field."""

        content = json.dumps({f"bad\nline{index}": 1 for index in range(500)}).encode()
        failure = tests.tm.fail(
            tests.u.Api.decode_response(
                m.Api.HttpResponse(status_code=200, content=content), Closed
            )
        )
        tests.tm.that(failure, lacks="\n")
        tests.tm.that(len(failure), lt=700)

    @staticmethod
    def test_a_long_transfer_budget_is_accepted() -> None:
        """The caller owns the budget; only non-positive values are refused."""
        tests.tm.that(m.Api.HttpRequest(url="/", timeout=1800.0).timeout, eq=1800.0)
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.c.ValidationError):
            m.Api.HttpRequest(url="/", timeout=0.0)
        with flext_infra.FlextInfraTestRunner.nodes.raises(tests.c.ValidationError):
            tests.settings.clone(Api={"timeout": 0.0})

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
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
        decoded = tests.u.Api.decode_response(
            response, TestsFlextApiExchangeValues.Peer
        )
        if error is None:
            tests.tm.that(tests.tm.ok(decoded).name, eq="alice")
        else:
            tests.tm.that(tests.tm.fail(decoded), has=error, lacks="echo")
            tests.tm.that(repr(decoded), lacks="echo")
            tests.tm.that(decoded.exception, none=True)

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


__all__: list[str] = ["TestsFlextApiExchangeValues"]
