"""HTTP client serialization helpers.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import MutableSequence

import flext_web

import flext_api
from flext_api import p, t


class FlextApiClientCodec:
    """Serialize requests and deserialize responses for FlextApiClient."""

    @staticmethod
    def _deserialize_body(
        response: p.Api.HttpWireResponse,
    ) -> p.Result[t.Api.ResponseBody]:
        """Deserialize response body based on content-type.

        Returns:
            The resulting ``p.Result[t.Api.ResponseBody]``.

        """
        content_type = response.headers.get("content-type", "").lower()
        if any(
            token in content_type for token in ("application/octet-stream", "binary")
        ):
            return FlextApiClientCodec._deserialize_bytes(response)
        if any(
            token in content_type for token in ("application/json", "application/vnd")
        ):
            return FlextApiClientCodec._deserialize_json(response)
        if "text/" in content_type:
            return FlextApiClientCodec._deserialize_text(response)
        for strategy in (
            FlextApiClientCodec._deserialize_json,
            FlextApiClientCodec._deserialize_text,
            FlextApiClientCodec._deserialize_bytes,
        ):
            result = strategy(response)
            if result.success:
                return result
        return flext_api.r[t.Api.ResponseBody].fail(
            "Failed to deserialize response body: no valid format found",
        )

    @staticmethod
    def _deserialize_bytes(
        response: p.Api.HttpWireResponse,
    ) -> p.Result[t.Api.ResponseBody]:
        """Deserialize response as bytes.

        Returns:
            The resulting ``p.Result[t.Api.ResponseBody]``.

        """
        return flext_api.r[t.Api.ResponseBody].ok(response.content)

    @staticmethod
    def _deserialize_json(
        response: p.Api.HttpWireResponse,
    ) -> p.Result[t.Api.ResponseBody]:
        """Deserialize response as JSON.

        Returns:
            The resulting ``p.Result[t.Api.ResponseBody]``.

        """
        json_result = flext_api.u.Cli.json_loads(response.content)
        if json_result.failure:
            return (
                flext_api
                .r[t.Api.ResponseBody]
                .from_failure(json_result)
                .map_error(
                    lambda error: f"JSON deserialization failed: {error}",
                )
            )
        try:
            validated: p.Result[t.Api.ResponseBody] = flext_api.u.validate_value(
                flext_web.u.type_adapter(t.Api.ResponseBody),
                json_result.value,
            )
        except (
            ValueError,
            TypeError,
            KeyError,
            flext_api.u.Api.transport().nodes.HTTPError,
            ConnectionError,
        ) as exc:
            return flext_api.r[t.Api.ResponseBody].fail_op("JSON deserialization", exc)
        else:
            return validated

    @staticmethod
    def _deserialize_text(
        response: p.Api.HttpWireResponse,
    ) -> p.Result[t.Api.ResponseBody]:
        """Deserialize response as text.

        Returns:
            The resulting ``p.Result[t.Api.ResponseBody]``.

        """
        return flext_api.r[t.Api.ResponseBody].ok(response.text)

    @staticmethod
    def _serialize_body(body: t.Api.RequestBody | None) -> p.Result[bytes]:
        """Serialize request body to bytes.

        Returns:
            The resulting ``p.Result[bytes]``.

        """
        result: p.Result[bytes]
        if body is None or (isinstance(body, dict) and not body):
            result = flext_api.r[bytes].ok(b"")
        elif isinstance(body, bytes):
            result = flext_api.r[bytes].ok(body)
        elif isinstance(body, str):
            result = flext_api.r[bytes].ok(body.encode(flext_api.c.DEFAULT_ENCODING))
        elif isinstance(body, dict):
            try:
                result = flext_api.r[bytes].ok(
                    flext_web.u.json_mapping_adapter().dump_json(body)
                )
            except flext_api.c.EXC_TYPE_VALIDATION as exc:
                result = flext_api.r[bytes].fail(
                    f"Failed to serialize body: {exc}",
                    exception=exc,
                )
        else:
            result = flext_api.r[bytes].fail(
                "Request body must be bytes, str, or JSON object"
            )
        return result


__all__: MutableSequence[str] = ["FlextApiClientCodec"]
