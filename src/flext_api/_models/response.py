"""API response models.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Mapping, MutableSequence
from types import MappingProxyType
from typing import Annotated, ClassVar

from flext_cli import m, u

from flext_api import c, t


class FlextApiModelsResponse:
    """Response model shard for ``m.Api``."""

    class HttpResponse(m.Value):
        """Immutable HTTP response value object."""

        _flext_enforcement_exempt: ClassVar[bool] = True

        status_code: Annotated[
            t.HttpStatusCode,
            m.Field(
                ...,
                description=(
                    f"HTTP status code ({c.Api.HTTP_STATUS_MIN}-"
                    f"{c.Api.HTTP_STATUS_MAX})"
                ),
            ),
        ]
        headers: Annotated[
            Mapping[str, str],
            m.Field(description="HTTP response headers"),
        ] = m.Field(default_factory=lambda: MappingProxyType[str, str]({}))
        body: Annotated[
            t.Api.ResponseBody | None,
            m.Field(description="Response body"),
        ] = None
        content: Annotated[
            bytes,
            m.Field(description="Exact response body bytes received on the wire"),
        ] = b""
        url: Annotated[
            str,
            m.Field(
                description=(
                    "Address that answered, after any redirect, without user "
                    "information"
                )
            ),
        ] = ""
        request_id: Annotated[
            str,
            m.Field(description="Associated request ID for tracking"),
        ] = ""

        @m.field_validator("body", mode="before")
        @classmethod
        def normalize_body(cls, v: t.JsonValue) -> t.Api.ResponseBody:
            """Normalize the response body before validation.

            Args:
                v: Raw body value supplied to the model.

            Returns:
                Normalized response body, or ``None`` when absent.

            """
            if v is None:
                return None
            validated: t.Api.ResponseBody = u.type_adapter(
                t.Api.ResponseBody
            ).validate_python(
                v,
            )
            return validated

        # Why: bare form (no return_type kwarg) resolves to the positional
        # overload pyrefly's stub actually carries; each property's own
        # `-> bool` annotation already tells pydantic the schema type.
        @m.computed_field
        @property
        def client_error(self) -> bool:
            """Whether the response is a 4xx client error."""
            status_code: int = self.status_code
            result: bool = (
                c.Api.HTTP_CLIENT_ERROR_MIN <= status_code < c.Api.HTTP_CLIENT_ERROR_MAX
            )
            return result

        @m.computed_field
        @property
        def error(self) -> bool:
            """Whether the response is an HTTP error."""
            status_code: int = self.status_code
            result: bool = status_code >= c.Api.HTTP_ERROR_MIN
            return result

        @m.computed_field
        @property
        def redirect(self) -> bool:
            """Whether the response is a redirect."""
            status_code: int = self.status_code
            result: bool = (
                c.Api.HTTP_REDIRECT_MIN <= status_code < c.Api.HTTP_REDIRECT_MAX
            )
            return result

        @m.computed_field
        @property
        def server_error(self) -> bool:
            """Whether the response is a server error."""
            status_code: int = self.status_code
            result: bool = status_code >= c.Api.HTTP_SERVER_ERROR_MIN
            return result

        @m.computed_field
        @property
        def success(self) -> bool:
            """Whether the response is successful."""
            status_code: int = self.status_code
            result: bool = (
                c.Api.HTTP_SUCCESS_MIN <= status_code < c.Api.HTTP_SUCCESS_MAX
            )
            return result

    @classmethod
    def create_response(
        cls,
        status_code: int,
        body: t.Api.ResponseBody | None = None,
        headers: Mapping[str, str] | None = None,
        request_id: str | None = None,
        content: bytes = b"",
    ) -> HttpResponse:
        """Build an ``HttpResponse`` from raw parameters.

        Args:
            status_code: HTTP status code.
            body: Optional response body; defaults to an empty body.
            headers: Optional response headers; defaults to no headers.
            request_id: Optional tracking ID; defaults to an empty ID.
            content: Exact wire bytes; defaults to empty bytes.

        Returns:
            Populated HTTP response value object.

        """
        return cls.HttpResponse(
            status_code=status_code,
            body=body if body is not None else {},
            content=content,
            headers=headers if headers is not None else {},
            request_id=request_id if request_id is not None else "",
        )


__all__: MutableSequence[str] = ["FlextApiModelsResponse"]
