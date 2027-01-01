"""Collaborator ports of the generic HTTP client.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

from flext_cli import FlextCliProtocols

if TYPE_CHECKING:
    from collections.abc import Mapping

    from flext_cli import p

    from flext_api._protocols import FlextApiProtocolsRequest, FlextApiProtocolsResponse


class FlextApiProtocolsPorts:
    """Capabilities injected into, and offered by, the generic HTTP client."""

    @runtime_checkable
    class CallCredentials(Protocol):
        """Source of the headers that authenticate one outbound call."""

        def call_headers(self) -> p.Result[Mapping[str, str]]:
            """Return the authentication headers valid for the next call."""
            ...

    @runtime_checkable
    class Requester(Protocol):
        """Smallest capability needed to execute one prepared HTTP request."""

        def request(
            self, request: (FlextApiProtocolsRequest.HttpRequest)
        ) -> p.Result[FlextApiProtocolsResponse.HttpResponse]:
            """Execute one prepared request."""
            ...

    @runtime_checkable
    class AsyncRequester(Protocol):
        """Awaitable form of ``Requester``, for a service that runs on an event loop."""

        async def request(
            self, request: (FlextApiProtocolsRequest.HttpRequest)
        ) -> p.Result[FlextApiProtocolsResponse.HttpResponse]:
            """Execute one prepared request."""
            ...

    @runtime_checkable
    class CredentialPortOptions(FlextCliProtocols.BaseModel, Protocol):
        """Structural data contract projected from the owning model."""

        credentials: FlextApiProtocolsPorts.CallCredentials | None


__all__: list[str] = ["FlextApiProtocolsPorts"]
