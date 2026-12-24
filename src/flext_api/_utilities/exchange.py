"""Request and response rules every HTTP consumer repeats.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from base64 import b64encode
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from flext_cli import u

import flext_api

if TYPE_CHECKING:
    from flext_api import p


class FlextApiUtilitiesExchange:
    """HTTP exchange utility shard for ``u.Api``."""

    @staticmethod
    def basic_authorization(username: str, password: str) -> str:
        """Build the RFC 7617 ``Authorization`` value of one credential pair.

        Args:
            username: Account or client identifier; a colon is not allowed.
            password: Account or client secret.

        Returns:
            The header value.

        Raises:
            ValueError: If the username contains a colon.

        """
        if ":" in username:
            msg = "basic authentication usernames cannot contain a colon"
            raise ValueError(msg)
        token = f"{username}:{password}".encode(flext_api.c.DEFAULT_ENCODING)
        return f"Basic {b64encode(token).decode('ascii')}"

    @staticmethod
    def same_origin(left: str, right: str) -> bool:
        """Compare scheme, host and effective port of two absolute URLs.

        Args:
            left: First absolute URL.
            right: Second absolute URL.

        Returns:
            Whether both URLs address the same origin.

        """
        ports = flext_api.c.Api.DEFAULT_PORTS
        first, second = (
            (parts.scheme, parts.hostname, parts.port or ports.get(parts.scheme))
            for parts in (urlsplit(left), urlsplit(right))
        )
        return first[1] is not None and first == second

    @staticmethod
    def decode_response[TModel: p.BaseModel](
        response: p.Api.HttpResponse, model: type[TModel]
    ) -> p.Result[TModel]:
        """Require a 2xx status, then parse the wire bytes once into ``model``.

        The failure names the status, or the location and kind of each invalid
        field. It never quotes the body, which may hold a token or echo what the
        request carried.

        Args:
            response: Received response.
            model: Declared model of the successful payload.

        Returns:
            The parsed model, or the status or validation failure.

        """
        if not response.success:
            return flext_api.r[TModel].fail(
                f"HTTP {response.status_code}",
                error_data={"status_code": response.status_code},
            )
        try:
            return flext_api.r[TModel].ok(
                u.type_adapter(model).validate_json(response.content)
            )
        except flext_api.c.ValidationError as exc:
            # A location may repeat keys of the payload: keep it short and printable.
            shown = flext_api.c.Api.MAX_REPORTED_ERRORS
            found = ", ".join(
                f"{ascii('.'.join(map(str, error['loc'])) or 'body')[1:-1][:80]}"
                f" ({error['type']})"
                for error in exc.errors(
                    include_url=False, include_context=False, include_input=False
                )[:shown]
            )
        return flext_api.r[TModel].fail(
            f"response is not a valid {model.__name__}: {found}"
        )


__all__: list[str] = ["FlextApiUtilitiesExchange"]
