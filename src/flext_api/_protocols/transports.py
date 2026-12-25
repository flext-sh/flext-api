"""FLEXT API Transports - Transport protocol contracts.

This module provides the transport protocol namespace for owner-derived HTTP
status contracts. Transport implementations live outside the protocols layer.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT

"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping

    from flext_api import t


class FlextApiProtocolsTransports:
    """FLEXT API transport protocol namespace."""

    @runtime_checkable
    class HttpWireRequest(Protocol):
        """Minimum request wire contract: what is asked, and where."""

        @property
        def method(self) -> str: ...

        @property
        def url(self) -> t.Api.WireUrl: ...

    @runtime_checkable
    class HttpWireResponse(Protocol):
        """Minimum response wire contract consumed by API services."""

        @property
        def content(self) -> bytes: ...

        @property
        def headers(self) -> Mapping[str, str]: ...

        @property
        def request(self) -> FlextApiProtocolsTransports.HttpWireRequest: ...

        @property
        def next_request(self) -> FlextApiProtocolsTransports.HttpWireRequest | None:
            """The request that a redirect asks for, when it was not followed."""
            ...

        @property
        def status_code(self) -> int: ...

        @property
        def url(self) -> t.Api.WireUrl: ...

        @property
        def text(self) -> str: ...

        def raise_for_status(self) -> FlextApiProtocolsTransports.HttpWireResponse: ...


__all__: list[str] = ["FlextApiProtocolsTransports"]
