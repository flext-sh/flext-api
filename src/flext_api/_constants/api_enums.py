"""API enum constants.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from enum import StrEnum, unique


class FlextApiConstantsEnums:
    """API enum constants mixed into ``c.Api``."""

    @unique
    class Method(StrEnum):
        """HTTP method enumeration."""

        GET = "GET"
        POST = "POST"
        PUT = "PUT"
        DELETE = "DELETE"
        PATCH = "PATCH"
        HEAD = "HEAD"
        OPTIONS = "OPTIONS"
        CONNECT = "CONNECT"
        TRACE = "TRACE"

    @unique
    class Status(StrEnum):
        """HTTP operation status enumeration."""

        IDLE = "idle"
        PENDING = "pending"
        RUNNING = "running"
        COMPLETED = "completed"
        FAILED = "failed"
        ERROR = "error"
        SUCCESS = "success"

    @unique
    class ContentType(StrEnum):
        """Content type enumeration."""

        JSON = "application/json"
        XML = "application/xml"
        TEXT = "text/plain"
        HTML = "text/html"

    @unique
    class HttpProtocol(StrEnum):
        """HTTP protocol enumeration."""

        HTTP = "http"
        HTTPS = "https"


__all__: list[str] = ["FlextApiConstantsEnums"]
