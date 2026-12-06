# Middleware API Reference

> Updated v1.1 — 2026-12-06. Marlon Costa
> <marlon.costa@datacosmos.com.br> — Datacosmos.

<!-- TOC START -->

- [Wrapping the Public Facade](#wrapping-the-public-facade)
- [What Is Not Implemented](#what-is-not-implemented)

<!-- TOC END -->

This page documents the current middleware story for `flext-api`.

> **Current status:** `flext-api` does not expose a dedicated middleware pipeline API.
> Cross-cutting concerns such as logging, authentication, and request/response
> transformation are handled through the public `FlextApi` facade, typed settings, and
> the `m.Api.HttpRequest` / `m.Api.HttpResponse` models.

## Wrapping the Public Facade

A subclass can add behavior around an HTTP verb and delegate the request to
`super().get(...)`. The example logs the request and the actual response metadata.
It uses the shared client and transport. `fetch_users` requires the caller's real
service settings; no subclass replaces the HTTP call with a predetermined result.

```python
from __future__ import annotations

from collections.abc import Mapping

from flext_api import FlextApi, FlextApiSettings, c, p, t


class LoggingApi(FlextApi):
    """Facade that logs every outgoing request and response metadata."""

    def get(
        self,
        url: str,
        headers: Mapping[str, str] | None = None,
        request_kwargs: t.Api.RequestKwargs | None = None,
    ) -> p.Result[p.Api.HttpResponse]:
        self.logger.info(c.ContextScope.REQUEST, url=url, method="GET")
        result = super().get(url, headers=headers, request_kwargs=request_kwargs)
        if result.success:
            response = result.unwrap()
            self.logger.info("response", url=url, status_code=response.status_code)
        else:
            self.logger.warning("request_failed", url=url, error=result.error)
        return result


def fetch_users(
    runtime_settings: FlextApiSettings,
) -> p.Result[p.Api.HttpResponse]:
    """Call the real logging wrapper with the caller's service settings."""
    api = LoggingApi(runtime_settings=runtime_settings)
    return api.get("/users")
```

A decoded HTTP error, such as status 404, still has an HTTP response to log. A
transport failure takes the `request_failed` branch. Both outcomes retain the
original result for the caller. This example does not assert a fixed status or
claim that logging has been verified by the Markdown test collection.

## What Is Not Implemented

The following middleware concepts are **not** part of the current public API and are
therefore not documented as executable examples:

- `FlextApiMiddleware` base class
- `MiddlewarePipeline` chain
- `AuthenticationMiddleware`, `RequestMiddleware`, `ResponseMiddleware`,
  `ErrorHandlingMiddleware`, `PerformanceMonitoringMiddleware`
- Decorators such as `require_roles` or `require_permissions`
- FastAPI `app.add_middleware(...)` integration

If a future release adds a first-class middleware API, this page will be updated with
real, runnable examples.

```text

```
