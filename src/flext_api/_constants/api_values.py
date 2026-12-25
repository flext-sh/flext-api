"""API scalar constants.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Mapping
from http import HTTPMethod, HTTPStatus
from types import MappingProxyType
from typing import ClassVar

from flext_cli import t
from flext_core import c

from flext_api._constants import FlextApiConstantsEnums


class FlextApiConstantsValues(FlextApiConstantsEnums):
    """API scalar constants mixed into ``c.Api``."""

    SAFE_METHODS: ClassVar[frozenset[str]] = frozenset(
        member.value
        for member in (
            HTTPMethod.GET,
            HTTPMethod.HEAD,
            HTTPMethod.OPTIONS,
            HTTPMethod.TRACE,
        )
    )
    TERMINAL_STATUSES: ClassVar[frozenset[str]] = frozenset(
        member.value
        for member in (
            FlextApiConstantsEnums.Status.COMPLETED,
            FlextApiConstantsEnums.Status.FAILED,
            FlextApiConstantsEnums.Status.ERROR,
        )
    )
    VALID_STATUSES: ClassVar[frozenset[str]] = frozenset(
        member.value for member in FlextApiConstantsEnums.Status.__members__.values()
    )
    MAX_REPORTED_ERRORS: ClassVar[int] = 5
    MAX_HOSTNAME_LENGTH: ClassVar[int] = 253
    MAX_URL_LENGTH: ClassVar[int] = 2048
    MIN_PORT: ClassVar[int] = c.MIN_PORT
    MAX_PORT: ClassVar[int] = c.MAX_PORT
    VALID_HTTP_METHODS: ClassVar[frozenset[str]] = frozenset(
        member.value for member in HTTPMethod
    )
    HTTP_SUCCESS_MIN: ClassVar[int] = 200
    HTTP_SUCCESS_MAX: ClassVar[int] = 300
    HTTP_REDIRECT_MIN: ClassVar[int] = 300
    HTTP_REDIRECT_MAX: ClassVar[int] = 400
    HTTP_CLIENT_ERROR_MIN: ClassVar[int] = 400
    HTTP_CLIENT_ERROR_MAX: ClassVar[int] = 500
    HTTP_STATUS_MIN: ClassVar[int] = 100
    HTTP_STATUS_MAX: ClassVar[int] = 599
    HTTP_SERVER_ERROR_MIN: ClassVar[int] = 500
    HTTP_ERROR_MIN: ClassVar[int] = 400
    HEADER_CONTENT_TYPE: ClassVar[str] = "Content-Type"
    HEADER_AUTHORIZATION: ClassVar[str] = "Authorization"
    HEADER_ACCEPT: ClassVar[str] = "Accept"
    HEADERS_SENT_TO_ANY_ORIGIN: ClassVar[frozenset[str]] = frozenset({
        "accept",
        "accept-language",
        "user-agent",
    })
    URL_PATH_SEPARATOR: ClassVar[str] = "/"
    URL_PATH_EMPTY_ERROR: ClassVar[str] = "URL path cannot be empty"
    URL_INVALID_ERROR: ClassVar[str] = "URL is not valid"
    HEADER_LOCATION: ClassVar[str] = "Location"
    REDIRECT_STATUSES: ClassVar[frozenset[int]] = frozenset({
        HTTPStatus.MOVED_PERMANENTLY,
        HTTPStatus.FOUND,
        HTTPStatus.SEE_OTHER,
        HTTPStatus.TEMPORARY_REDIRECT,
        HTTPStatus.PERMANENT_REDIRECT,
    })
    REDIRECT_LIMIT_ERROR: ClassVar[str] = "redirect limit exceeded"
    DEFAULT_PORTS: ClassVar[Mapping[str, int]] = MappingProxyType({
        FlextApiConstantsEnums.HttpProtocol.HTTP.value: 80,
        FlextApiConstantsEnums.HttpProtocol.HTTPS.value: 443,
    })
    REQUEST_EXTENSION_SNI_HOSTNAME: ClassVar[str] = "sni_hostname"
    VALIDATION_LIMITS: ClassVar[Mapping[str, t.Numeric]] = MappingProxyType({
        "MAX_URL_LENGTH": MAX_URL_LENGTH,
        "MIN_TIMEOUT": 0.1,
        "MAX_TIMEOUT": 300.0,
        "MIN_RETRIES": 0,
        "MAX_RETRIES": 10,
    })


__all__: list[str] = ["FlextApiConstantsValues"]
