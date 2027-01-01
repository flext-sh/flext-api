"""Collaborator options of the HTTP client services.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from flext_cli import m

from flext_api import p, t


class FlextApiModelsPorts:
    """Port option shard for ``m.Api``."""

    class CredentialPortOptions(m.ArbitraryTypesModel):
        """Optional credential source of an HTTP client."""

        credentials: t.Port[p.Api.CallCredentials] | None = m.Field(
            default=None,
            exclude=True,
            repr=False,
            description="Authenticates requests sent to the configured origin only",
        )


__all__: list[str] = ["FlextApiModelsPorts"]
