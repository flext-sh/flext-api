"""Shared model contract tests for flext-api HTTP request/response models.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Mapping

from flext_infra import FlextInfraTestRunner

from tests import FlextApiSettings, c, m, p, t, tm, u


class TestsFlextApiModelContract:
    """Shared model contract tests for sync and async client test suites."""

    @staticmethod
    def test_client_contract_carries_no_server_namespace() -> None:
        """An HTTP client never inherits the web server's domain."""
        for facade in (m, t, u, c, p):
            tm.that(hasattr(facade, "Web"), eq=False)

    # ---- HttpRequest model contract -------------------------------------

    @staticmethod
    def test_http_request_applies_documented_defaults() -> None:
        """A minimal request defaults to GET with empty headers and body."""
        request = m.Api.HttpRequest.model_validate({"url": "https://example.com"})
        tm.that(request.method, eq="GET")
        tm.that(request.url, eq="https://example.com")
        tm.that(dict(request.headers), eq={})
        tm.that(request.body, eq={})

    @staticmethod
    def test_http_request_preserves_supplied_method() -> None:
        """A supplied method survives validation unchanged."""
        request = m.Api.HttpRequest.model_validate({
            "url": "https://example.com",
            "method": "POST",
        })
        tm.that(request.method, eq="POST")

    @FlextInfraTestRunner.nodes.mark.parametrize(
        ("headers", "expected"),
        [
            ({}, "application/json"),
            ({"Content-Type": "application/xml"}, "application/xml"),
            ({"content-type": "text/plain"}, "text/plain"),
        ],
    )
    @staticmethod
    def test_http_request_content_type_derives_from_headers(
        headers: Mapping[str, str],
        expected: str,
    ) -> None:
        """content_type computed field reflects headers, defaulting to JSON."""
        request = m.Api.HttpRequest.model_validate({
            "url": "https://example.com",
            "headers": headers,
        })
        tm.that(request.content_type, eq=expected)

    @staticmethod
    def test_http_request_rejects_empty_url() -> None:
        """An empty URL fails validation."""
        with FlextInfraTestRunner.nodes.raises(c.ValidationError):
            m.Api.HttpRequest.model_validate({"url": ""})

    @staticmethod
    def test_http_request_rejects_unknown_method() -> None:
        """A method outside the allowed pattern fails validation."""
        with FlextInfraTestRunner.nodes.raises(c.ValidationError):
            m.Api.HttpRequest.model_validate({
                "url": "https://example.com",
                "method": "FETCH",
            })

    @staticmethod
    def test_http_request_roundtrips_through_model_dump() -> None:
        """model_dump preserves the observable request fields."""
        request = m.Api.HttpRequest.model_validate({
            "url": "https://example.com",
            "method": "POST",
        })
        dumped = request.model_dump()
        tm.that(dumped["url"], eq="https://example.com")
        tm.that(dumped["method"], eq="POST")

    @staticmethod
    def test_http_request_defaults_sni_hostname_to_none() -> None:
        """A request without an explicit SNI hostname exposes None."""
        request = m.Api.HttpRequest.model_validate({"url": "https://example.com"})
        tm.that(request.sni_hostname, none=True)

    @staticmethod
    def test_http_request_preserves_sni_hostname_for_ip_targets() -> None:
        """An IP-targeted request keeps the SNI hostname for TLS verification."""
        request = m.Api.HttpRequest.model_validate({
            "url": "https://185.199.108.153/path",
            "headers": {"Host": "www.encode.io"},
            "sni_hostname": "www.encode.io",
        })
        tm.that(request.sni_hostname, eq="www.encode.io")
        tm.that(request.model_dump(round_trip=True)["sni_hostname"], eq="www.encode.io")

    @staticmethod
    def test_http_request_leaves_tls_to_the_client_settings() -> None:
        """A request without a policy defers to settings, which verify by default."""
        request = m.Api.HttpRequest.model_validate({"url": "https://example.com"})
        tm.that(request.verify_tls, none=True)
        tm.that(FlextApiSettings().Api.verify_ssl, eq=True)

    @staticmethod
    def test_http_request_allows_a_declared_self_signed_target() -> None:
        """A declared self-signed service can disable TLS verification."""
        request = m.Api.HttpRequest.model_validate({
            "url": "https://sm.internal",
            "verify_tls": False,
        })
        tm.that(request.verify_tls, eq=False)

    # ---- HttpResponse model contract ------------------------------------

    @staticmethod
    def test_http_response_accepts_valid_payload() -> None:
        """A 200 response exposes its status code and body verbatim."""
        response = m.Api.HttpResponse.model_validate({
            "status_code": 200,
            "body": {"result": "ok"},
        })
        tm.that(response.status_code, eq=200)
        tm.that(response.body, eq={"result": "ok"})

    @FlextInfraTestRunner.nodes.mark.parametrize("status_code", [0, 99, 600, 999])
    @staticmethod
    def test_http_response_rejects_out_of_range_status(status_code: int) -> None:
        """Status codes outside 100-599 fail validation."""
        with FlextInfraTestRunner.nodes.raises(c.ValidationError):
            m.Api.HttpResponse.model_validate({"status_code": status_code})

    @FlextInfraTestRunner.nodes.mark.parametrize(
        ("status_code", "success", "redirect", "client_error", "server_error"),
        [
            (200, True, False, False, False),
            (204, True, False, False, False),
            (301, False, True, False, False),
            (404, False, False, True, False),
            (500, False, False, False, True),
        ],
    )
    @staticmethod
    def test_http_response_classification_computed_fields(
        *,
        status_code: int,
        success: bool,
        redirect: bool,
        client_error: bool,
        server_error: bool,
    ) -> None:
        """Computed classification fields agree with the status code class."""
        response = m.Api.HttpResponse.model_validate({"status_code": status_code})
        tm.that(response.success, eq=success)
        tm.that(response.redirect, eq=redirect)
        tm.that(response.client_error, eq=client_error)
        tm.that(response.server_error, eq=server_error)
        tm.that(response.error, eq=client_error or server_error)

    @staticmethod
    def test_create_response_builds_equivalent_model() -> None:
        """create_response yields the same state as direct validation."""
        built = m.Api.create_response(status_code=200, body={"a": 1})
        tm.that(built.status_code, eq=200)
        tm.that(built.body, eq={"a": 1})
        tm.ok(built.success)


__all__: list[str] = ["TestsFlextApiModelContract"]
