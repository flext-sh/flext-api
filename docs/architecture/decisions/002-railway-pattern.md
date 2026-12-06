# 002. Railway-Oriented Error Handling

<!-- TOC START -->

- [Status](#status)
- [Context](#context)
- [Decision](#decision)
- [Consequences](#consequences)
  - [Positive](#positive)
  - [Negative](#negative)
- [Alternatives Considered](#alternatives-considered)
  - [Option 1: Traditional Exceptions](#option-1-traditional-exceptions)
  - [Option 2: Result Pattern (Custom Implementation)](#option-2-result-pattern-custom-implementation)
  - [Option 3: Hybrid Approach](#option-3-hybrid-approach)
- [Implementation Examples](#implementation-examples)
  - [Basic HTTP Operation](#basic-http-operation)
  - [Usage in Application Code](#usage-in-application-code)
  - [Testing Railway Code](#testing-railway-code)
- [Migration Strategy](#migration-strategy)
- [Best Practices](#best-practices)
  - [Railway Pattern Guidelines](#railway-pattern-guidelines)
  - [Error Message Standards](#error-message-standards)
- [References](#references)

<!-- TOC END -->

Date: 2025-01-01

> Example update v1.1 — 2026-12-06. Marlon Costa
> <marlon.costa@datacosmos.com.br> — Datacosmos. Current examples use namespaced
> settings, the real public HTTP contract, and the shared loopback peer. The original
> decision, alternatives, and decision date remain unchanged.

## Status

Accepted

## Context

HTTP operations are inherently unreliable: network failures, server errors, timeouts,
and malformed responses are common. Traditional exception-based error handling makes
code complex and error-prone. The FLEXT ecosystem needed a consistent approach to error
handling that makes errors explicit, composable, and testable.

## Decision

FLEXT-API uses **Railway-Oriented Programming** with `r[T]` for all HTTP operations.
Every public method returns `p.Result[T]`. Operations are composed using `flat_map`,
`map`, and `map_error` methods.

## Consequences

### Positive

- **Explicit Error Handling**: Errors are visible in type signatures and cannot be
  ignored
- **Composable Operations**: HTTP operations can be chained without nested try/catch
  blocks
- **Testable Code**: Railway pattern makes testing success and failure paths
  straightforward
- **Type Safety**: Type signatures catch unhandled error cases

### Negative

- **Learning Curve**: Developers must learn railway pattern concepts
- **Verbose Code**: Some operations require more lines than exception-based code

## Alternatives Considered

### Option 1: Traditional Exceptions

```python
from __future__ import annotations

import httpx


def get_user(user_id: int) -> dict:
    """Traditional exception-based example (not used in FLEXT-API)."""
    response = httpx.get(f"https://api.example.com/users/{user_id}")
    response.raise_for_status()
    return response.json()
```

### Option 2: Result Pattern (Custom Implementation)

```python
from __future__ import annotations

from flext_core import t


class Result:
    """Minimal custom result type (not used in FLEXT-API)."""

    def __init__(
        self,
        *,
        success: bool,
        value: t.JsonValue = None,
        error: str | None = None,
    ) -> None:
        self.success = success
        self.value = value
        self.error = error

    @property
    def outcome(self) -> str:
        """Describe the outcome for logging."""
        return "success" if self.success else f"failure: {self.error}"
```

### Option 3: Hybrid Approach

- **Description**: Use railway pattern internally but expose traditional APIs
- **Rejected**: Would undermine the architectural benefits

## Implementation Examples

### Basic HTTP Operation

The application supplies real settings. `UserApi` delegates to the public HTTP
facade, then deliberately maps a non-success HTTP status into the application's
failure policy. The base `FlextApi.get` preserves decoded HTTP responses, including
404, inside a successful outer result; transport or decoding failures use the
failure channel. The wrapper does not replace a request with a manufactured response.

```python
from __future__ import annotations

from flext_api import FlextApi, FlextApiSettings, p, r


class UserApi(FlextApi):
    def fetch_user(self, user_id: int) -> p.Result[p.Api.HttpResponse]:
        return (
            self
            .get(f"/users/{user_id}")
            .flat_map(self._validate_ok)
            .map_error(lambda err: f"User fetch failed: {err}")
        )

    def _validate_ok(
        self,
        response: p.Api.HttpResponse,
    ) -> p.Result[p.Api.HttpResponse]:
        if response.success:
            return r[p.Api.HttpResponse].ok(response)
        return r[p.Api.HttpResponse].fail(
            f"HTTP {response.status_code}: request failed",
        )


def fetch_example_user(
    runtime_settings: FlextApiSettings,
) -> p.Result[p.Api.HttpResponse]:
    api = UserApi(runtime_settings=runtime_settings)
    return api.fetch_user(123)
```

### Usage in Application Code

Pass a configured `FlextApi` and the real user identifier, such as `123`, to this
application function. The service supplies the profile's `bio`; the local model
validates that response before it is displayed. No external call runs merely by
defining this function.

```python
from __future__ import annotations

from flext_api import FlextApi, m


class UserProfile(m.BaseModel):
    """Application-owned shape expected from the profile service."""

    bio: str


def show_user_profile(api: FlextApi, user_id: int) -> None:
    result = api.get(f"/users/{user_id}/profile")
    if result.failure:
        print(f"Error: {result.error}")
        return
    response = result.unwrap()
    if not response.success:
        print(f"HTTP {response.status_code}: {response.body}")
        return
    profile = UserProfile.model_validate(response.body)
    print(f"Found profile: {profile.bio}")
```

### Testing Railway Code

These repository examples use the single loopback HTTP peer from `tests/utilities.py`.
When executed, they send real HTTP through `FlextApi` and its native transport. The
peer controls the response bytes and status; it does not replace the client. This
is local transport evidence, not an external user-service integration.

```python
from __future__ import annotations

from tests import FlextApi, settings, tm, u


def test_get_user_success() -> None:
    payload = b'{"id":123,"name":"John"}'
    with u.Tests.http_server(payload) as base_url:
        api = FlextApi(
            runtime_settings=settings.clone(Api={"base_url": base_url}),
        )
        result = api.get("/users/123")

    response = result.unwrap()
    tm.that(response.body, eq={"id": 123, "name": "John"})
    tm.ok(response.success)


def test_get_user_not_found() -> None:
    with u.Tests.http_server(b"{}", status=404) as base_url:
        api = FlextApi(
            runtime_settings=settings.clone(Api={"base_url": base_url}),
        )
        result = api.get("/users/999")

    response = result.unwrap()
    tm.that(response.status_code, eq=404)
    tm.ok(response.client_error)
```

The not-found case asserts the actual public HTTP classification. Applications that
need a failure result for HTTP status errors can use the `UserApi.fetch_user` policy
shown above. The collected Python tests, rather than the existence of these Markdown
fences, provide CI execution evidence.

## Migration Strategy

- [x] Implement `r` integration in all HTTP operations
- [x] Update `FlextApi` and `FlextApiClient` to return `p.Result[T]`
- [ ] Update all remaining markdown examples to use real APIs

## Best Practices

### Railway Pattern Guidelines

1. Always return `p.Result[T]` from public HTTP methods
2. Use descriptive errors
3. Chain operations with `flat_map` and `map`
4. Test both success and failure paths

### Error Message Standards

The following strings illustrate error formatting; they are not reported outcomes
of executed HTTP requests.

```python
from __future__ import annotations

from flext_api import r

r[str].fail("Invalid user ID: must be a positive integer")
r[str].fail("HTTP request timeout after 30 seconds")
r[str].fail("JSON parsing failed: invalid response format")
```

## References

- [Railway-Oriented Programming](https://fsharpforfunandprofit.com/rop/)
- GitHub Issue: #156 - Railway Pattern Implementation
