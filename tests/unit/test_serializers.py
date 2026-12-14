"""Behavioral tests for flext_api serialization utilities.

Exercises the PUBLIC contract of ``u.Api.packb`` / ``u.Api.unpackb`` only:
observable return values, the ``r[t.JsonValue]`` outcome of the fallible
``unpackb`` operation, round-trip idempotence, and error propagation. No
implementation internals are inspected.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_infra

import tests
from tests import c, t


class TestsFlextApiSerializers:
    """Public-contract behavior of packb/unpackb."""

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("packed", "expected"),
        [
            (b"\x81\xa3key\xa5value", {"key": "value"}),
            (b"\x93\x01\x02\x03", [1, 2, 3]),
            (b"\x2a", 42),
            (b"\xff", -1),
        ],
    )
    @staticmethod
    def test_unpackb_valid_input_succeeds(
        packed: bytes,
        expected: t.JsonValue,
    ) -> None:
        """Valid msgpack decodes to its JSON value inside a successful result."""
        result = tests.u.Api.unpackb(packed)

        tests.tm.ok(result.success)
        tests.tm.fail(result.failure)
        tests.tm.that(result.value, eq=expected)
        tests.tm.that(result.error, none=True)

    @staticmethod
    def test_unpackb_success_unwraps_to_value() -> None:
        """unwrap() on a success yields the decoded value directly."""
        result = tests.u.Api.unpackb(b"\x81\xa3key\xa5value")

        tests.tm.that(result.unwrap(), eq={"key": "value"})

    @staticmethod
    def test_unpackb_success_supports_map_combinator() -> None:
        """A successful result composes through map() over its value."""
        result = tests.u.Api.unpackb(b"\x81\xa3key\xa5value").map(lambda value: [value])

        tests.tm.ok(result.success)
        tests.tm.that(result.value, eq=[{"key": "value"}])

    @staticmethod
    def test_unpackb_success_supports_flat_map_combinator() -> None:
        """A successful result chains a further fallible step via flat_map()."""
        result = tests.u.Api.unpackb(b"\x2a").flat_map(
            lambda value: tests.u.Api.unpackb(tests.u.Api.packb(value)),
        )

        tests.tm.ok(result.success)
        tests.tm.that(result.value, eq=42)

    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        "packed", [b"\xd9", b"\xc1"]
    )
    @staticmethod
    def test_unpackb_invalid_input_fails(packed: bytes) -> None:
        """Incomplete or reserved MessagePack input yields a failure."""
        result = tests.u.Api.unpackb(packed)

        tests.tm.fail(result.success)
        tests.tm.ok(result.failure)
        tests.tm.that(result.error, is_=str, empty=False)

    @staticmethod
    def test_packb_unpackb_roundtrip() -> None:
        """packb() followed by unpackb() yields the original value."""
        original: t.JsonValue = {"key": "value", c.Action.LIST: [1, 2, 3]}
        packed = tests.u.Api.packb(original)
        result = tests.u.Api.unpackb(packed)

        tests.tm.ok(result.success)
        tests.tm.that(result.value, eq=original)

    @staticmethod
    def test_packb_valid_input_succeeds() -> None:
        """Valid JSON values pack successfully."""
        packed = tests.u.Api.packb({"key": "value"})

        tests.tm.that(packed, eq=b"\x81\xa3key\xa5value")

    @staticmethod
    def test_packb_unpackb_roundtrip_list() -> None:
        """Round-trip for lists."""
        original: t.JsonValue = [1, 2, 3]
        packed = tests.u.Api.packb(original)
        result = tests.u.Api.unpackb(packed)

        tests.tm.ok(result.success)
        tests.tm.that(result.value, eq=original)

    @staticmethod
    def test_packb_unpackb_roundtrip_str() -> None:
        """Round-trip for strings."""
        original: t.JsonValue = "hello world"
        packed = tests.u.Api.packb(original)
        result = tests.u.Api.unpackb(packed)

        tests.tm.ok(result.success)
        tests.tm.that(result.value, eq=original)

    @staticmethod
    def test_packb_unpackb_roundtrip_bool() -> None:
        """Round-trip for booleans."""
        original: t.JsonValue = True
        packed = tests.u.Api.packb(original)
        result = tests.u.Api.unpackb(packed)

        tests.tm.ok(result.success)
        tests.tm.that(result.value, eq=original)

    @staticmethod
    def test_unpackb_rejects_nil_payload() -> None:
        """An encoded msgpack nil fails because Result cannot succeed with None."""
        packed = tests.u.Api.packb(None)
        result = tests.u.Api.unpackb(packed)

        tests.tm.fail(result.success)
        tests.tm.ok(result.failure)
        tests.tm.that(str(result.error), has="Result cannot carry None")

    @staticmethod
    def test_packb_none_encodes_nil() -> None:
        """Packing None produces the MessagePack nil marker."""
        tests.tm.that(tests.u.Api.packb(None), eq=b"\xc0")

    @staticmethod
    def test_packb_unpackb_roundtrip_nested_none() -> None:
        """Null values inside a collection survive a round-trip."""
        original: t.JsonValue = {"nullable": None, "items": [None, "value"]}
        result = tests.u.Api.unpackb(tests.u.Api.packb(original))

        tests.tm.ok(result.success)
        tests.tm.that(result.value, eq=original)
