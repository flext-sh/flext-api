"""FlextApiConfig — frozen config singleton for flext-api (ADR-005 §7).

Business rules live in ``config/*.yaml`` under the ``Api:`` key and are exposed
through the shared layer-zero namespace schema. Access is
``config.Api.<domain>[<key>...]``.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import Annotated

from flext_core import FlextConfig, FlextSettings

from flext_api import FlextApiConfigNamespace, m


class FlextApiConfig(FlextSettings, FlextConfig):
    """Api config auto-loaded from YAML through its layer-zero schema.

    MRO carries ``FlextSettings`` FIRST (ENFORCE-042); unlike never-instantiated
    namespace holders, this class IS instantiated by ``fetch_global``, so the
    instance-inert holder contract does not apply and pydantic settings
    construction machinery stays intact.
    """

    Api: Annotated[
        FlextApiConfigNamespace.ConfigNamespace,
        m.Field(description="Open namespace exposing ``config/*.yaml`` under ``Api``."),
    ] = FlextApiConfigNamespace.ConfigNamespace()


config: FlextApiConfig
"""The process-wide frozen config singleton; resolved on first read."""


def __getattr__(name: str) -> FlextApiConfig:
    """Resolve the config singleton only when it is read.

    Returns:
        The validated process-wide singleton.

    Raises:
        AttributeError: For any other name.

    """
    if name == "config":
        return FlextApiConfig.fetch_global()
    raise AttributeError(name)


__all__: list[str] = ["FlextApiConfig", "config"]
