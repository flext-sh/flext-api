# Core API Reference

> Updated v1.2 — 2026-12-06. Marlon Costa
> <marlon.costa@datacosmos.com.br> — Datacosmos.

<!-- TOC START -->

- [Core HTTP Client](#core-http-client)
  - [FlextApiClient - Main HTTP Client](#flextapiclient-main-http-client)
  - [FlextApi - Unified Facade](#flextapi-unified-facade)
  - [HTTP Methods](#http-methods)
- [Configuration](#configuration)
  - [FlextApiSettings - Configuration Model](#flextapisettings-configuration-model)
- [HTTP Models](#http-models)
  - [Request/Response Models](#requestresponse-models)
- [HTTP Utilities](#http-utilities)
  - [RequestUtils - Helper Functions](#requestutils-helper-functions)
- [Usage Examples](#usage-examples)
  - [Complete HTTP Client Example](#complete-http-client-example)

<!-- TOC END -->

This section covers the core HTTP client and configuration types that form the public
surface of `flext-api`.

## Core HTTP Client

### FlextApiClient - Main HTTP Client

`FlextApi.client` exposes the low-level `FlextApiClient`. It is bound to typed
settings and executes validated `m.Api.HttpRequest` instances through
`request(...)`. It does not expose `get/post/put/delete/patch` directly; those
methods live on the `FlextApi` facade.

```python
from __future__ import annotations

from flext_api import FlextApi, FlextApiSettings, c, m, p

# Settings are the only constructor argument.
settings = FlextApiSettings(
    Api={
        "base_url": "https://api.example.com",
        "timeout": 30.0,
        "max_retries": 3,
        "default_headers": {"User-Agent": "flext-api"},
    },
)

client = FlextApi(runtime_settings=settings).client

# The client exposes configured values as properties.
print(client.base_url)  # https://api.example.com
print(client.timeout)  # 30.0

# Build and execute a validated request model.
request = m.Api.HttpRequest(
    method=c.Api.Method.GET,
    url="/users",
    headers={"Accept": "application/json"},
    query_params={"limit": "10"},
)
result: p.Result[p.Api.HttpResponse] = client.request(request)

if result.success:
    response = result.unwrap()
    print(response.status_code)
    print(response.body)
else:
    print(f"Transport error: {result.error}")
```

**Key Features:**

- Type-safe HTTP operations via Pydantic models
- Monadic error handling through `p.Result`
- Settings-driven configuration (env vars, `FLEXT_API_*` prefix)
- Request validation before any network call

**Configuration Options:**

- `base_url`: Base URL for relative requests
- `timeout`: Request timeout in seconds
- `max_retries`: Maximum retry attempts
- `verify_ssl`: Enable TLS certificate verification
- `default_headers`: Headers applied to all requests

### FlextApi - Unified Facade

`FlextApi` is the public entry point. It creates and owns a `FlextApiClient` lazily and
exposes convenience methods for each HTTP verb.

```python
from __future__ import annotations

from flext_api import FlextApi, FlextApiSettings, p

api = FlextApi(
    runtime_settings=FlextApiSettings(Api={"base_url": "https://api.example.com"})
)

result: p.Result[p.Api.HttpResponse] = api.get(
    "/users",
    headers={"Accept": "application/json"},
    request_kwargs={"params": {"limit": 10}},
)

if result.success:
    response = result.unwrap()
    print(f"Status: {response.status_code}")
    print(f"Body: {response.body}")
else:
    print(f"Error: {result.error}")
```

### HTTP Methods

All methods return `p.Result[p.Api.HttpResponse]`.

**GET Requests:**

```python
from __future__ import annotations

from flext_api import FlextApi, FlextApiSettings, p

api = FlextApi(
    runtime_settings=FlextApiSettings(Api={"base_url": "https://api.example.com"})
)

result: p.Result[p.Api.HttpResponse] = api.get("/users")

result = api.get("/users", request_kwargs={"params": {"limit": 10, "offset": 0}})

result = api.get("/users", headers={"Accept": "application/json"})
```

**POST/PUT/PATCH/DELETE Requests:**

```python
from __future__ import annotations

from flext_api import FlextApi, FlextApiSettings, p

api = FlextApi(
    runtime_settings=FlextApiSettings(Api={"base_url": "https://api.example.com"})
)

post_result: p.Result[p.Api.HttpResponse] = api.post(
    "/users",
    data={"name": "Alice", "email": "alice@example.com"},
)

put_result = api.put("/users/123", data={"name": "Updated Name"})

patch_result = api.patch("/users/123", data={"email": "new@example.com"})

delete_result = api.delete("/users/123")
```

## Configuration

### FlextApiSettings - Configuration Model

`FlextApiSettings` is a Pydantic settings model. Project-specific fields are nested
under the `Api` namespace. Use `Api={...}` or a typed
`FlextApiSettings.ApiSettings` value to configure HTTP options.
`Api.default_headers` supplies headers applied to every request; headers supplied
on a request override matching defaults.

```python
from __future__ import annotations

from flext_api import FlextApiSettings

# Namespaced mapping constructor
settings = FlextApiSettings(
    Api={
        "base_url": "https://api.example.com",
        "timeout": 30.0,
        "max_retries": 3,
        "verify_ssl": True,
        "default_headers": {"User-Agent": "flext-api"},
    },
)

# Typed namespace constructor
settings_typed = FlextApiSettings(
    Api=FlextApiSettings.ApiSettings(
        base_url="https://api.example.com",
        timeout=30.0,
        max_retries=3,
    ),
)

# Access the resolved namespace values.
print(settings.Api.base_url)
print(settings.Api.timeout)
```

To extend settings with custom fields, subclass `FlextApiSettings` and add fields
outside the `Api` namespace or declare an additional nested group.

```python
from __future__ import annotations

from flext_tests import tm
from flext_api import FlextApiSettings, m


class MyApiConfig(FlextApiSettings):
    """Custom API configuration with an extra scalar flag."""

    custom_setting: str = m.Field(default="default_value")


config = MyApiConfig(
    Api={"base_url": "https://api.example.com"}, custom_setting="custom"
)
tm.that(config.custom_setting, eq="custom")
tm.that(config.Api.base_url, eq="https://api.example.com")
```

## HTTP Models

### Request/Response Models

HTTP payloads are represented by immutable Pydantic value models under `m.Api`.

```python
from __future__ import annotations

from flext_tests import tm

from flext_api import c, m

request = m.Api.HttpRequest(
    method=c.Api.Method.POST,
    url="https://api.example.com/users",
    headers={"Content-Type": "application/json"},
    body={"name": "Alice", "email": "alice@example.com"},
)

json_data = request.model_dump_json(exclude={"content_type"})
deserialized = m.Api.HttpRequest.model_validate_json(json_data)
tm.that(deserialized.method, eq="POST")

response = m.Api.create_response(
    status_code=201,
    headers={"Content-Type": "application/json"},
    body={"id": 1, "name": "Alice"},
)
assert response.success
tm.that(response.status_code, eq=201)
```

## HTTP Utilities

### RequestUtils - Helper Functions

`u.Api.RequestUtils` provides small, pure helpers for normalizing request components
before they are validated into `m.Api.HttpRequest`.

```python
from __future__ import annotations

from flext_api import c, u

# Build the validated HTTP request from raw call-site arguments.
request_result = u.Api.RequestUtils.build_request_payload(
    method=c.Api.Method.GET,
    url="/users",
    headers={"Accept": "application/json"},
    request_kwargs={"params": {"limit": 10}},
)
assert request_result.success
request = request_result.unwrap()
print(request.method, request.url, request.query_params)

# Merge headers.
merged_result = u.Api.RequestUtils.merge_headers(
    {"Content-Type": "application/json"},
    {"headers": {"Authorization": "Bearer token123"}},
)
assert merged_result.success
print(merged_result.unwrap())

# Coerce and validate timeouts.
timeout_result = u.Api.RequestUtils.coerce_positive_timeout(5.0)
assert timeout_result.success
print(timeout_result.unwrap())
```

## Usage Examples

### Complete HTTP Client Example

This application example requires a real `FlextApiSettings` value and a valid user
identifier supplied by the caller. Construct `UserApiClient(runtime_settings)` and
pass it to `show_user_operations`. The service owns the returned users, IDs, status
codes, and bodies. Transport failures escape through the real result's `unwrap()`;
HTTP error responses remain visible in the printed status and body. The functions
below define usage; they do not execute an external service during documentation
collection.

```python
from __future__ import annotations

from collections.abc import Mapping

from flext_api import FlextApi, FlextApiSettings, p, t


class UserApiClient:
    """Thin wrapper over the FlextApi facade for a user-management API."""

    def __init__(self, runtime_settings: FlextApiSettings) -> None:
        self.api = FlextApi(runtime_settings=runtime_settings)

    def list_users(self, limit: int = 10) -> p.Result[p.Api.HttpResponse]:
        return self.api.get("/users", request_kwargs={"params": {"_limit": limit}})

    def get_user(self, user_id: int) -> p.Result[p.Api.HttpResponse]:
        return self.api.get(f"/users/{user_id}")

    def create_user(
        self, user_data: Mapping[str, t.JsonValue]
    ) -> p.Result[p.Api.HttpResponse]:
        return self.api.post("/users", data=dict(user_data))

    def update_user(
        self, user_id: int, user_data: Mapping[str, t.JsonValue]
    ) -> p.Result[p.Api.HttpResponse]:
        return self.api.put(f"/users/{user_id}", data=dict(user_data))

    def delete_user(self, user_id: int) -> p.Result[p.Api.HttpResponse]:
        return self.api.delete(f"/users/{user_id}")


def show_user_operations(client: UserApiClient, user_id: int) -> None:
    """Send real requests to the caller's service and display its responses."""
    users = client.list_users(limit=5).unwrap()
    print(f"List users: HTTP {users.status_code}, body={users.body}")

    user = client.get_user(user_id).unwrap()
    print(f"Get user: HTTP {user.status_code}, body={user.body}")

    created = client.create_user({
        "name": "John Doe",
        "email": "john@example.com",
    }).unwrap()
    print(f"Create user: HTTP {created.status_code}, body={created.body}")

    updated = client.update_user(user_id, {"name": "Jane Doe"}).unwrap()
    print(f"Update user: HTTP {updated.status_code}, body={updated.body}")

    deleted = client.delete_user(user_id).unwrap()
    print(f"Delete user: HTTP {deleted.status_code}, body={deleted.body}")
```

This core API provides the public HTTP surface for `flext-api`: typed settings, a
validated request model, a monadic response model, and the `FlextApi` facade for
convenient HTTP verbs.
