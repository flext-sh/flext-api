"""Public plugin cleanup preserves recovery and native causal diagnostics.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import io
import logging
from typing import TYPE_CHECKING

from tests import c, m, p, r, tm, u

if TYPE_CHECKING:
    from pathlib import Path
    from types import TracebackType


class TestsFlextApiPluginManager:
    """Exercise registry cleanup with a real filesystem operation and log sink."""

    @c.Tests.MARK.usefixtures("restore_logging")
    @c.Tests.MARK.parametrize(
        ("missing_receipt", "closed_sink"),
        [(False, False), (True, False), (True, True)],
    )
    @staticmethod
    def test_unload_preserves_shutdown_failure_and_emission_outcome(
        tmp_path: Path, *, missing_receipt: bool, closed_sink: bool
    ) -> None:
        """Recover cleanup failure once; a failed emitter never reports success."""
        receipt = tmp_path / "plugin.receipt"
        failures: list[tuple[p.Result[bool], TracebackType | None]] = []

        class ReceiptPlugin(p.Api.Plugin):
            """Plugin whose shutdown removes its physical receipt."""

            @staticmethod
            def shutdown() -> p.Result[bool]:
                """Remove the receipt while retaining an actual filesystem failure.

                Returns:
                    The cleanup result with its original exception.

                """
                try:
                    receipt.unlink()
                except OSError as exc:
                    failure = r[bool].fail(
                        "Plugin receipt could not be removed",
                        error_code="PLUGIN_RECEIPT_DELETE_FAILED",
                        error_data={"path": str(receipt)},
                        exception=exc,
                    )
                    failures.append((failure, exc.__traceback__))
                    return failure
                return r[bool].ok(value=True)

        receipt.write_text("owned", encoding=c.DEFAULT_ENCODING)
        stream = io.StringIO()
        observed: list[p.LoggingRecord] = []
        u.configure_structlog(
            settings=m.StructlogOptions(
                async_logging=False,
                log_level=logging.ERROR,
                handlers=(u.create_logging_handler(stream=stream),),
                observers=(observed.append,),
            ),
        )
        plugin = ReceiptPlugin(name=receipt.stem)
        manager = p.Api.Manager()
        tm.ok(manager.load_plugin(plugin))
        if missing_receipt:
            receipt.unlink()
        if closed_sink:
            stream.close()
            with u.Tests.raises(FileNotFoundError) as caught:
                manager.unload_plugin(plugin.name)
            tm.ok(caught.value is failures[0][0].exception)
            tm.ok(tm.ok(manager.resolve_plugin(plugin.name)) is plugin)
        else:
            tm.ok(manager.unload_plugin(plugin.name))
            tm.that(manager.list_loaded_plugins(), eq=[])
        tm.fail(receipt.exists())
        tm.that(len(observed), eq=int(missing_receipt))
        if not missing_receipt:
            tm.that(stream.getvalue(), eq="")
            return
        failure, original_traceback = failures[0]
        record = observed[0]
        original = tm.instance(failure.exception, FileNotFoundError)
        tm.that(record.level, eq=c.LogLevel.ERROR.lower())
        tm.that(record.message, eq=failure.error)
        tm.that(record.context["plugin"], eq=plugin.name)
        tm.that(record.context["error_code"], eq=failure.error_code)
        tm.that(record.context["error_data"], eq=failure.error_data)
        tm.ok(record.exception is original)
        tm.that(original_traceback, none=False)
        if closed_sink:
            tm.that(original.__context__, is_=ValueError)
        else:
            tm.ok(original.__traceback__ is original_traceback)
            tm.that(stream.getvalue(), has=tm.not_none(failure.error))
