"""API request utility shard.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Mapping, MutableSequence, Sequence

import flext_web

import flext_api
from flext_api import p, t


class FlextApiUtilitiesRequestUtils:
    """Request utility namespace shard for ``u.Api``."""

    class RequestUtils:
        """Request utilities for HTTP request components."""

        @staticmethod
        def extract_body_from_kwargs(
            data: t.Api.RequestBody | None,
            kwargs: t.Api.RequestKwargs | None,
        ) -> p.Result[t.Api.RequestBody]:
            """Extract the request body from explicit data or request kwargs.

            Args:
                data: Explicit request body, or ``None``.
                kwargs: Request kwargs possibly holding ``data`` or ``json``.

            Returns:
                Normalized request body or error result.

            """
            if data is not None:
                return flext_api.r[t.Api.RequestBody].ok(data)
            if kwargs is not None and "data" in kwargs and kwargs["data"] is not None:
                return flext_api.r[t.Api.RequestBody].ok(
                    flext_web.u.type_adapter(t.Api.RequestBody).validate_python(
                        kwargs["data"]
                    ),
                )
            if kwargs is not None and "json" in kwargs and kwargs["json"] is not None:
                return flext_api.r[t.Api.RequestBody].ok(
                    flext_web.u.type_adapter(t.Api.RequestBody).validate_python(
                        kwargs["json"]
                    ),
                )
            return flext_api.r[t.Api.RequestBody].ok({})

        @staticmethod
        def merge_headers(
            headers: Mapping[str, str] | None,
            kwargs: t.Api.RequestKwargs | None,
        ) -> p.Result[Mapping[str, str]]:
            """Merge explicit headers with headers carried in request kwargs.

            Args:
                headers: Explicit header mapping, or ``None``.
                kwargs: Request kwargs possibly holding a ``headers`` mapping.

            Returns:
                Merged header mapping or error result.

            """
            merged: t.MutableStrMapping = {}
            if headers:
                merged.update(headers)
            if kwargs and "headers" in kwargs:
                headers_value = kwargs["headers"]
                if headers_value is not None:
                    if not isinstance(headers_value, Mapping):
                        return flext_api.r[Mapping[str, str]].fail(
                            "Headers must be a mapping"
                        )
                    validated = flext_web.u.str_mapping_adapter().validate_python(
                        headers_value
                    )
                    merged.update(validated)
            return flext_api.r[Mapping[str, str]].ok(merged)

        @staticmethod
        def to_json_value(
            value: t.JsonValue
            | Mapping[str, str]
            | Mapping[str, t.Scalar]
            | t.Api.WebHeaders,
        ) -> t.JsonValue:
            """Validate an arbitrary value as a JSON value.

            Args:
                value: Value to validate.

            Returns:
                Validated JSON value.

            """
            if value is None:
                return None
            validated: t.JsonValue = flext_web.u.json_value_adapter().validate_python(
                value
            )
            return validated

        @staticmethod
        def extract_query_params(
            request_kwargs: t.Api.RequestKwargs | None,
        ) -> p.Result[t.Api.WebParams]:
            """Extract and normalize query parameters from request kwargs.

            Args:
                request_kwargs: Request kwargs possibly holding a ``params`` mapping.

            Returns:
                Normalized query parameters or error result.

            """
            query_params: t.Api.WebParams = {}
            if request_kwargs is None or "params" not in request_kwargs:
                return flext_api.r[t.Api.WebParams].ok(query_params)
            params_value = request_kwargs["params"]
            if params_value is None:
                return flext_api.r[t.Api.WebParams].ok(query_params)
            if not isinstance(params_value, Mapping):
                return flext_api.r[t.Api.WebParams].fail(
                    f"Invalid params type: {type(params_value)}",
                )
            normalized: t.MutableStrMapping = {}
            for key, value in params_value.items():
                if isinstance(value, str):
                    normalized[key] = value
                elif isinstance(value, (int, float, bool)):
                    normalized[key] = f"{value}"
                elif isinstance(value, Sequence) and not isinstance(
                    value, (str, bytes)
                ):
                    normalized[key] = ",".join(f"{v}" for v in value)
                else:
                    normalized[key] = ""
            return flext_api.r[t.Api.WebParams].ok(normalized)

        @staticmethod
        def to_json_mapping(
            value: t.Api.WebParams | Mapping[str, str],
        ) -> t.JsonValue:
            """Convert a web params or header mapping to a JSON value.

            Args:
                value: Mapping to convert.

            Returns:
                JSON-compatible mapping.

            """
            result: dict[str, t.JsonValue] = {}
            for key, val in value.items():
                if isinstance(val, (str, int, float, bool)) or val is None:
                    result[key] = val
                elif isinstance(val, Sequence) and not isinstance(val, (str, bytes)):
                    result[key] = list(val)
                else:
                    result[key] = str(val)
            return result

        @staticmethod
        def build_request_payload(
            *,
            method: str,
            url: str,
            data: t.Api.RequestBody | None = None,
            headers: Mapping[str, str] | None = None,
            request_kwargs: t.Api.RequestKwargs | None = None,
        ) -> p.Result[p.Api.HttpRequest]:
            """Build the validated HTTP request for the shared client boundary.

            Args:
                method: HTTP method name.
                url: Request URL.
                data: Explicit request body, or ``None``.
                headers: Explicit header mapping, or ``None``.
                request_kwargs: Request kwargs merged into the request.

            Returns:
                Validated request model or error result.

            """
            request_utils = FlextApiUtilitiesRequestUtils.RequestUtils
            body_result = request_utils.extract_body_from_kwargs(data, request_kwargs)
            if body_result.failure:
                return flext_api.r[p.Api.HttpRequest].from_failure(body_result)
            headers_result = request_utils.merge_headers(headers, request_kwargs)
            if headers_result.failure:
                return flext_api.r[p.Api.HttpRequest].from_failure(headers_result)
            query_result = request_utils.extract_query_params(request_kwargs)
            if query_result.failure:
                return flext_api.r[p.Api.HttpRequest].from_failure(query_result)
            options = request_kwargs or {}
            return flext_api.r[p.Api.HttpRequest].create_from_callable(
                lambda: flext_api.m.Api.HttpRequest.model_validate({
                    "method": method,
                    "url": url,
                    "body": body_result.value,
                    "headers": headers_result.value,
                    "query_params": query_result.value,
                    "timeout": options.get("timeout"),
                    "verify_tls": options.get("verify_tls"),
                }),
            )


__all__: MutableSequence[str] = ["FlextApiUtilitiesRequestUtils"]
