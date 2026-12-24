"""Base typings for flext-api.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from flext_cli import FlextCliTypes


class FlextApiTypingsBase:
    """Core API type aliases composed into ``t.Api`` by the typings facade."""

    type WebHeaders = FlextCliTypes.ScalarOrStrSequenceMapping
    type WebParams = Mapping[
        str,
        str | Sequence[str],
    ]
    type RequestBody = FlextCliTypes.JsonValue | FlextCliTypes.StrictBytes
    type ResponseBody = FlextCliTypes.JsonValue | FlextCliTypes.StrictBytes | None
    type HttpResponseDict = Mapping[
        str,
        FlextCliTypes.JsonValue
        | Mapping[str, str]
        | FlextCliTypes.JsonMapping
        | FlextCliTypes.StrictBytes
        | None,
    ]
    "HTTP response as dictionary (status_code, headers, body, request_id)."
    type RequestKwargs = Mapping[
        str,
        Mapping[str, str]
        | FlextCliTypes.JsonMapping
        | FlextCliTypes.ScalarOrStrSequenceMapping
        | float
        | None,
    ]


__all__: list[str] = ["FlextApiTypingsBase"]
