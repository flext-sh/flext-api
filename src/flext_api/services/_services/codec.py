"""HTTP client serialization helpers.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import MutableSequence

from flext_api import FlextApiTransport, c, p, r, t, u


class FlextApiClientCodec:
    """Serialize requests and deserialize responses for FlextApiClient."""

    @staticmethod
    def _deserialize_body(
        response: p.Api.HttpWireResponse,
    ) -> p.Result[t.Api.ResponseBody]:
        """Deserialize response body based on content-type.

        By RFC 9110, section 6.4.2, an answer to ``HEAD``, a 204 and a 304 have no
        content, whatever they declare. Any other answer that declares JSON and
        carries none breaks its own contract, and is a failure.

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
            if (
                response.request.method == c.Api.Method.HEAD
                or response.status_code in c.Api.STATUSES_WITHOUT_CONTENT
            ):
                return FlextApiClientCodec._deserialize_bytes(response)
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
        return r[t.Api.ResponseBody].fail(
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
        return r[t.Api.ResponseBody].ok(response.content)

    @staticmethod
    def _deserialize_json(
        response: p.Api.HttpWireResponse,
    ) -> p.Result[t.Api.ResponseBody]:
        """Deserialize response as JSON.

        Returns:
            The resulting ``p.Result[t.Api.ResponseBody]``.

        """
        json_result = u.Cli.json_loads(response.content)
        if json_result.failure:
            return (
                r[t.Api.ResponseBody]
                .from_failure(json_result)
                .map_error(
                    lambda error: f"JSON deserialization failed: {error}",
                )
            )
        try:
            validated: p.Result[t.Api.ResponseBody] = u.validate_value(
                u.type_adapter(t.Api.ResponseBody),
                json_result.value,
            )
        except (
            ValueError,
            TypeError,
            KeyError,
            FlextApiTransport.nodes.HTTPError,
            ConnectionError,
        ) as exc:
            return r[t.Api.ResponseBody].fail_op("JSON deserialization", exc)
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
        return r[t.Api.ResponseBody].ok(response.text)

    @staticmethod
    def _serialize_body(body: t.Api.RequestBody | None) -> p.Result[bytes]:
        """Serialize request body to bytes.

        Returns:
            The resulting ``p.Result[bytes]``.

        """
        result: p.Result[bytes]
        if body is None or (isinstance(body, dict) and not body):
            result = r[bytes].ok(b"")
        elif isinstance(body, bytes):
            result = r[bytes].ok(body)
        elif isinstance(body, str):
            result = r[bytes].ok(body.encode(c.DEFAULT_ENCODING))
        else:
            try:
                result = r[bytes].ok(u.json_value_adapter().dump_json(body))
            except c.EXC_TYPE_VALIDATION as exc:
                result = r[bytes].fail(
                    f"Failed to serialize body: {exc}",
                    exception=exc,
                )
        return result


__all__: MutableSequence[str] = ["FlextApiClientCodec"]
