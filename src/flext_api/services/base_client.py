"""Common HTTP client base class shared by sync and async clients.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import MutableSequence
from typing import override

import flext_api
from flext_api import m, p, s, t


class FlextApiClientBase(s[bool], m.Api.CredentialPortOptions):
    """Base HTTP client using FLEXT patterns."""

    @property
    def base_url(self) -> str:
        """The configured API base URL."""
        return self.settings.Api.base_url

    @property
    def timeout(self) -> float:
        """The configured request timeout in seconds."""
        return self.settings.Api.timeout

    @override
    def execute(self, **kwargs: t.Scalar) -> p.Result[bool]:
        """Execute service lifecycle parity.

        Returns:
            The resulting ``p.Result[bool]``.

        """
        if kwargs:
            flext_api.u.fetch_logger(__name__).info(
                "Execute called with kwargs keys: %s",
                list(kwargs.keys()),
            )
        return flext_api.r[bool].ok(value=True)


__all__: MutableSequence[str] = ["FlextApiClientBase"]
