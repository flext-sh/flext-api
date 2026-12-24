"""Behavioral tests for the flext-api public contract.

Exercises observable behavior of the public facades, models, serializers,
and result-returning operations — never implementation details. Settings are
consumed in the canonical strict form: the published ``settings`` singleton,
cloned (never rebuilt) when a test needs specific values.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from io import StringIO
from pathlib import Path
from typing import override

from flext_infra import FlextInfraTestRunner

from tests import FlextApi, c, e, m, p, r, settings, tm, u


class TestsFlextApiSmoke:
    """Behavioral contract of the flext-api public surface."""

    # ---- Constants contract ---------------------------------------------

    @FlextInfraTestRunner.nodes.mark.parametrize(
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
        tm.that(method, eq=expected)

    @FlextInfraTestRunner.nodes.mark.parametrize(
        ("status", "expected"),
        [(c.Api.Status.SUCCESS, "success"), (c.Api.Status.FAILED, "failed")],
    )
    @staticmethod
    def test_status_enum_value(status: c.Api.Status, expected: str) -> None:
        """Status enum members expose the documented string values."""
        tm.that(status.value, eq=expected)

    @FlextInfraTestRunner.nodes.mark.parametrize(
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
        tm.that(content_type.value, eq=expected)

    @staticmethod
    def test_safe_methods_membership_contract() -> None:
        """SAFE_METHODS classifies GET as safe and POST as unsafe."""
        tm.that(c.Api.SAFE_METHODS, has="GET")
        tm.that(c.Api.SAFE_METHODS, lacks="POST")

    @staticmethod
    def test_safe_methods_is_immutable() -> None:
        """SAFE_METHODS is a frozenset and rejects mutation."""
        tm.that(c.Api.SAFE_METHODS, is_=frozenset)

    @staticmethod
    def test_terminal_statuses_membership_contract() -> None:
        """Terminal statuses include completion/failure but not pending."""
        tm.that(c.Api.TERMINAL_STATUSES, has="completed")
        tm.that(c.Api.TERMINAL_STATUSES, has="failed")
        tm.that(c.Api.TERMINAL_STATUSES, lacks="pending")

    @staticmethod
    def test_http_status_bounds_are_ordered() -> None:
        """HTTP status boundaries form a valid, ordered range."""
        tm.that(c.Api.HTTP_STATUS_MIN, lt=c.Api.HTTP_SUCCESS_MIN)
        tm.that(c.Api.HTTP_SUCCESS_MIN, lt=c.Api.HTTP_SUCCESS_MAX)
        tm.that(c.Api.HTTP_SUCCESS_MAX, lte=c.Api.HTTP_STATUS_MAX)
        tm.that(c.Api.HTTP_STATUS_MIN, lt=c.Api.HTTP_STATUS_MAX)

    # ---- Client / facade contract ---------------------------------------

    @staticmethod
    def test_client_execute_reports_success() -> None:
        """A configured client executes its lifecycle successfully."""
        client = FlextApi(runtime_settings=settings)
        result = client.execute()
        tm.ok(result.success)
        tm.ok(result.value)

    @staticmethod
    def test_facade_execute_reports_success_and_retains_settings() -> None:
        """The facade executes successfully and preserves its settings."""
        configured = settings.clone(
            Api={"base_url": "https://api.example", "timeout": 4.0},
        )
        api = FlextApi(runtime_settings=configured)
        result = api.execute()
        tm.ok(result.success)
        tm.ok(result.value)
        tm.that(api.settings.Api.base_url, eq=configured.Api.base_url)
        tm.that(
            api.settings.Api.timeout,
            eq=FlextInfraTestRunner.nodes.approx(configured.Api.timeout),
        )

    @staticmethod
    def test_facade_default_settings_provide_base_url() -> None:
        """A facade built without settings still exposes a usable base_url."""
        api = FlextApi()
        tm.that(api.settings.Api.base_url, is_=str)
        tm.ok(api.execute().success)

    @FlextInfraTestRunner.nodes.mark.parametrize("occupied", [False, True])
    @FlextInfraTestRunner.nodes.mark.usefixtures("restore_logging")
    @staticmethod
    def test_plugin_shutdown_preserves_cause_and_registration(
        tmp_path: Path,
        *,
        occupied: bool,
    ) -> None:
        """Real resource shutdown controls removal and preserves causal failure."""
        directory = tmp_path / "owned-resource"
        shutdown_results: list[p.Result[bool]] = []
        observed: list[p.LoggingRecord] = []
        stream = StringIO()
        u.configure_structlog(
            runtime_settings=u.resolve_logging_settings(
                log_level=c.LogLevel.WARNING,
                debug=False,
                trace=False,
            ),
            settings=m.StructlogOptions(
                async_logging=False,
                handlers=(u.create_logging_handler(stream=stream),),
                observers=(observed.append,),
            ),
        )

        class DirectoryPlugin(p.Api.Plugin):
            """Own a real directory until resource shutdown completes."""

            @staticmethod
            @override
            def initialize() -> p.Result[bool]:
                """Create the plugin resource.

                Returns:
                    Whether creation completed.

                """
                directory.mkdir()
                return r[bool].ok(value=True)

            @staticmethod
            @override
            def shutdown() -> p.Result[bool]:
                """Remove the resource while preserving any native failure.

                Returns:
                    The original resource removal result.

                """
                try:
                    directory.rmdir()
                except OSError as error:
                    result = e.fail_operation(
                        "remove plugin directory",
                        error,
                        result_type=r[bool],
                    )
                else:
                    result = r[bool].ok(value=True)
                shutdown_results.append(result)
                return result

        plugin = DirectoryPlugin(name=directory.name)
        manager = p.Api.Manager()
        tm.ok(manager.load_plugin(plugin))
        if occupied:
            (directory / "resource.txt").write_text("owned data", encoding="utf-8")
        result = manager.unload_plugin(plugin.name)
        tm.that(shutdown_results, len=1)
        original = shutdown_results[0]
        if occupied:
            tm.fail(result)
            tm.fail(original)
            tm.that(result.error, eq=original.error)
            tm.that(result.error_code, eq=original.error_code)
            tm.that(result.error_data, eq=original.error_data)
            assert result.exception is original.exception
            assert isinstance(result.exception, OSError)
            assert result.exception.__traceback__ is not None
            assert tm.ok(manager.resolve_plugin(plugin.name)) is plugin
            tm.that(manager.list_loaded_plugins(), eq=[plugin.name])
            tm.that(
                (directory / "resource.txt").read_text(encoding="utf-8"),
                eq="owned data",
            )
        else:
            tm.that(tm.ok(result), eq=True)
            tm.fail(directory.exists())
            tm.fail(manager.resolve_plugin(plugin.name))
            tm.that(manager.list_loaded_plugins(), empty=True)
        tm.that(observed, empty=True)
        tm.that(stream.getvalue(), empty=True)
