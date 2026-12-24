"""Test configuration for flext-api.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from flext_infra import FlextInfraTestRunner

import tests


@FlextInfraTestRunner.nodes.fixture(scope="session", autouse=True)
def loaded_client() -> None:
    """Load the client with one request before the first test is timed.

    The libraries behind the client load on its first request, once in a process.
    Session setup owns that cost; otherwise the first selected test pays for it
    out of the budget of its own call.
    """
    with tests.u.Tests.http_server(b"{}") as base_url:
        api = tests.FlextApi(
            runtime_settings=tests.settings.clone(Api={"base_url": base_url})
        )
        tests.tm.ok(api.get("/"))
