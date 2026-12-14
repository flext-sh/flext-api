"""Serialization utilities for flext-api.

Provides type-safe wrappers for untyped serialization libraries like msgpack.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import flext_web
import msgpack

import flext_api
from flext_api import t

if TYPE_CHECKING:
    from flext_api import p


class FlextApiUtilitiesSerializers:
    """Serialization utilities for API operations."""

    @staticmethod
    def packb(obj: t.JsonPayload | t.JsonMapping) -> bytes:
        """Type-safe wrapper for msgpack.packb().

        Args:
            obj: Object to pack using the shared metadata payload contract.

        Returns:
            bytes: Packed binary data.

        """
        normalized = flext_web.u.json_value_adapter().validate_python(obj)
        return flext_web.u.binary_content_adapter().validate_python(
            msgpack.packb(normalized)
        )

    @staticmethod
    def unpackb(data: bytes) -> p.Result[t.JsonValue]:
        """Type-safe wrapper for msgpack.unpackb().

        A top-level nil returns failure because FlextResult forbids None as a
        success payload. Null values inside collections remain supported.

        Args:
            data: Binary data to unpack.

        Returns:
            Result containing unpacked t.JsonValue.

        """
        try:
            result = msgpack.unpackb(data)
            if result is None:
                return flext_api.r[t.JsonValue].fail(
                    "msgpack nil is forbidden because Result cannot carry None"
                    " as success",
                )
            normalized = flext_web.u.json_value_adapter().validate_python(result)
            return flext_api.r[t.JsonValue].ok(normalized)
        except flext_api.c.EXC_VALIDATION_TYPE_VALUE as exc:
            return flext_api.r[t.JsonValue].fail_op("msgpack deserialization", exc)


__all__: list[str] = ["FlextApiUtilitiesSerializers"]
