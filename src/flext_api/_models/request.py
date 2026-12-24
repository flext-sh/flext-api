"""API request models.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Mapping, MutableSequence
from types import MappingProxyType
from typing import Annotated, ClassVar

import flext_web
from flext_web import m

from flext_api import c, t


class FlextApiModelsRequest:
    """Request model shard for ``m.Api``."""

    class HttpRequest(m.Value):
        """Immutable HTTP request value object."""

        _flext_enforcement_exempt: ClassVar[bool] = True

        method: Annotated[
            c.Api.Method | str,
            m.Field(
                description="HTTP method",
                pattern=r"^(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS|CONNECT|TRACE)$",
            ),
        ] = "GET"
        url: Annotated[
            t.NonEmptyStr,
            m.Field(..., max_length=c.Api.MAX_URL_LENGTH, description="Request URL"),
        ]
        headers: Annotated[
            Mapping[str, str],
            m.Field(description="HTTP request headers"),
        ] = m.Field(default_factory=lambda: MappingProxyType[str, str]({}))
        body: Annotated[
            t.Api.RequestBody | None,
            m.Field(description="Request body"),
        ] = None
        query_params: Annotated[
            t.Api.WebParams | None,
            m.Field(description="Query parameters"),
        ] = None
        timeout: Annotated[
            float | None,
            m.Field(
                gt=0,
                allow_inf_nan=False,
                description=(
                    "Request timeout in seconds; the client settings apply when "
                    "absent, and long transfers are not capped"
                ),
            ),
        ] = None
        verify_tls: Annotated[
            bool | None,
            m.Field(
                description=(
                    "Verify the TLS certificate chain and hostname; the client "
                    "settings apply when absent. Disable only for a service that "
                    "declares a self-signed certificate."
                ),
            ),
        ] = None
        sni_hostname: Annotated[
            str | None,
            m.Field(
                description=(
                    "TLS SNI / certificate hostname to verify when the URL "
                    "targets an explicit IP (httpx sni_hostname extension)."
                ),
            ),
        ] = None

        @m.field_validator("body", mode="before")
        @classmethod
        def normalize_body(cls, v: t.JsonValue) -> t.Api.RequestBody:
            """Normalize the request body before validation.

            Args:
                v: Raw body value supplied to the model.

            Returns:
                Normalized request body.

            """
            if v is None:
                return {}
            validated: t.Api.RequestBody = flext_web.u.type_adapter(
                t.Api.RequestBody
            ).validate_python(
                v,
            )
            return validated

        # Why: bare form (no return_type kwarg) resolves to the positional
        # overload pyrefly's stub actually carries; the property's own `-> str`
        # annotation already tells pydantic the computed field's schema type.
        @m.computed_field
        @property
        def content_type(self) -> str:
            """Content type resolved from the request headers."""
            if c.Api.HEADER_CONTENT_TYPE in self.headers:
                header_value: str = self.headers[c.Api.HEADER_CONTENT_TYPE]
                return header_value
            lower_name = c.Api.HEADER_CONTENT_TYPE.lower()
            if lower_name in self.headers:
                lowercase_header_value: str = self.headers[lower_name]
                return lowercase_header_value
            return str(c.Api.ContentType.JSON)


__all__: MutableSequence[str] = ["FlextApiModelsRequest"]
