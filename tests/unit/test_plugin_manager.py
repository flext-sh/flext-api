"""Public plugin cleanup preserves failure and native causal diagnostics.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import io
import logging
from typing import TYPE_CHECKING, override

import flext_infra

import tests
from tests import c, p

if TYPE_CHECKING:
    from pathlib import Path
    from types import TracebackType


class TestsFlextApiPluginManager:
    """Exercise registry cleanup with a real filesystem operation and log sink."""

    @flext_infra.FlextInfraTestRunner.nodes.mark.usefixtures("restore_logging")
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("missing_receipt", "closed_sink"),
        [(False, False), (True, False), (True, True)],
    )
    @staticmethod
    def test_unload_preserves_shutdown_failure_and_emission_outcome(
        tmp_path: Path, *, missing_receipt: bool, closed_sink: bool
    ) -> None:
        """Propagate cleanup failures without selecting emission or recovery."""
        receipt = tmp_path / "plugin.receipt"
        failures: list[tuple[p.Result[bool], TracebackType | None]] = []

        class ReceiptPlugin(p.Api.Plugin):
            """Plugin whose shutdown removes its physical receipt."""

            @staticmethod
            @override
            def shutdown() -> p.Result[bool]:
                """Remove the receipt while retaining an actual filesystem failure.

                Returns:
                    The cleanup result with its original exception.

                """
                try:
                    receipt.unlink()
                except OSError as exc:
                    failure = tests.r[bool].fail(
                        "Plugin receipt could not be removed",
                        error_code="PLUGIN_RECEIPT_DELETE_FAILED",
                        error_data={"path": str(receipt)},
                        exception=exc,
                    )
                    failures.append((failure, exc.__traceback__))
                    return failure
                return tests.r[bool].ok(value=True)

        receipt.write_text("owned", encoding=c.DEFAULT_ENCODING)
        stream = io.StringIO()
        observed: list[p.LoggingRecord] = []
        tests.u.configure_structlog(
            settings=tests.m.StructlogOptions(
                async_logging=False,
                log_level=logging.ERROR,
                handlers=(tests.u.create_logging_handler(stream=stream),),
                observers=(observed.append,),
            ),
        )
        plugin = ReceiptPlugin(name=receipt.stem)
        manager = p.Api.Manager()
        tests.tm.ok(manager.load_plugin(plugin))
        if missing_receipt:
            receipt.unlink()
        if closed_sink:
            stream.close()
        result = manager.unload_plugin(plugin.name)
        tests.tm.fail(receipt.exists())
        tests.tm.that(observed, empty=True)
        tests.tm.that(len(failures), eq=int(missing_receipt))
        if not closed_sink:
            tests.tm.that(stream.getvalue(), eq="")
        if not missing_receipt:
            tests.tm.that(tests.tm.ok(result), eq=True)
            tests.tm.that(manager.list_loaded_plugins(), eq=[])
            return
        tests.tm.fail(result)
        tests.tm.ok(tests.tm.ok(manager.resolve_plugin(plugin.name)) is plugin)
        tests.tm.that(manager.list_loaded_plugins(), eq=[plugin.name])
        failure, original_traceback = failures[0]
        original = tests.tm.instance(failure.exception, FileNotFoundError)
        tests.tm.that(result.error, eq=failure.error)
        tests.tm.that(result.error_code, eq=failure.error_code)
        tests.tm.that(result.error_data, eq=failure.error_data)
        tests.tm.ok(result.exception is original)
        tests.tm.that(original_traceback, none=False)
        tests.tm.ok(original.__traceback__ is original_traceback)
