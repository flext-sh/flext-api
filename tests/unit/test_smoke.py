"""Behavioral tests for the flext-api public contract.

Exercises observable behavior of the public facades, models, serializers,
and result-returning operations — never implementation details. Settings are
consumed in the canonical strict form: the published ``settings`` singleton,
cloned (never rebuilt) when a test needs specific values.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_infra

import tests
from tests import c


class TestsFlextApiSmoke:
    """Behavioral contract of the flext-api public surface."""

    # ---- Constants contract ---------------------------------------------

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("method", "expected"),
        [
            (c.Api.Method.GET, "GET"),
            (c.Api.Method.POST, "POST"),
            (c.Api.Method.PUT, "PUT"),
            (c.Api.Method.DELETE, "DELETE"),
            (c.Api.Method.PATCH, "PATCH"),
        ],
    )
    @staticmethod
    def test_http_method_enum_resolves_to_wire_string(
        method: c.Api.Method,
        expected: str,
    ) -> None:
        """Each HTTP method compares equal to its wire string value."""
        tests.tm.that(method, eq=expected)

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("status", "expected"),
        [(c.Api.Status.SUCCESS, "success"), (c.Api.Status.FAILED, "failed")],
    )
    @staticmethod
    def test_status_enum_value(status: c.Api.Status, expected: str) -> None:
        """Status enum members expose the documented string values."""
        tests.tm.that(status.value, eq=expected)

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("content_type", "expected"),
        [
            (c.Api.ContentType.JSON, "application/json"),
            (c.Api.ContentType.XML, "application/xml"),
        ],
    )
    @staticmethod
    def test_content_type_maps_to_mime(
        content_type: c.Api.ContentType,
        expected: str,
    ) -> None:
        """ContentType members map to their MIME type strings."""
        tests.tm.that(content_type.value, eq=expected)

    @staticmethod
    def test_safe_methods_membership_contract() -> None:
        """SAFE_METHODS classifies GET as safe and POST as unsafe."""
        tests.tm.that(c.Api.SAFE_METHODS, has="GET")
        tests.tm.that(c.Api.SAFE_METHODS, lacks="POST")

    @staticmethod
    def test_safe_methods_is_immutable() -> None:
        """SAFE_METHODS is a frozenset and rejects mutation."""
        tests.tm.that(c.Api.SAFE_METHODS, is_=frozenset)

    @staticmethod
    def test_terminal_statuses_membership_contract() -> None:
        """Terminal statuses include completion/failure but not pending."""
        tests.tm.that(c.Api.TERMINAL_STATUSES, has="completed")
        tests.tm.that(c.Api.TERMINAL_STATUSES, has="failed")
        tests.tm.that(c.Api.TERMINAL_STATUSES, lacks="pending")

    @staticmethod
    def test_http_status_bounds_are_ordered() -> None:
        """HTTP status boundaries form a valid, ordered range."""
        tests.tm.that(c.Api.HTTP_STATUS_MIN, lt=c.Api.HTTP_SUCCESS_MIN)
        tests.tm.that(c.Api.HTTP_SUCCESS_MIN, lt=c.Api.HTTP_SUCCESS_MAX)
        tests.tm.that(c.Api.HTTP_SUCCESS_MAX, lte=c.Api.HTTP_STATUS_MAX)
        tests.tm.that(c.Api.HTTP_STATUS_MIN, lt=c.Api.HTTP_STATUS_MAX)

    # ---- Client / facade contract ---------------------------------------

    @staticmethod
    def test_client_execute_reports_success() -> None:
        """A configured client executes its lifecycle successfully."""
        client = tests.FlextApi(runtime_settings=tests.settings)
        result = client.execute()
        tests.tm.ok(result.success)
        tests.tm.ok(result.value)

    @staticmethod
    def test_facade_execute_reports_success_and_retains_settings() -> None:
        """The facade executes successfully and preserves its settings."""
        configured = tests.settings.clone(
            Api={"base_url": "https://api.example", "timeout": 4.0},
        )
        api = tests.FlextApi(runtime_settings=configured)
        result = api.execute()
        tests.tm.ok(result.success)
        tests.tm.ok(result.value)
        tests.tm.that(api.settings.Api.base_url, eq=configured.Api.base_url)
        tests.tm.that(
            api.settings.Api.timeout,
            eq=flext_infra.FlextInfraTestRunner.nodes.approx(configured.Api.timeout),
        )

    @staticmethod
    def test_facade_default_settings_provide_base_url() -> None:
        """A facade built without settings still exposes a usable base_url."""
        api = tests.FlextApi()
        tests.tm.that(api.settings.Api.base_url, is_=str)
        tests.tm.ok(api.execute().success)
