# HTTP Client Guide

> Updated v1.1 — 2026-12-06. Marlon Costa
> <marlon.costa@datacosmos.com.br> — Datacosmos.

<!-- TOC START -->

- [Facade Usage](#facade-usage)
- [Client Usage](#client-usage)
  - [Connections and Credentials](#connections-and-credentials)
- [Request Body](#request-body)
- [Error Handling](#error-handling)

<!-- TOC END -->

FLEXT-API exposes two HTTP entry points:

- `FlextApi` is the public facade for convenience methods such as `get`, `post`, `put`,
  `patch`, and `delete`.
- `FlextApi.client` exposes the lower-level `FlextApiClient`, bound to the facade's
  `runtime_settings`. It executes a validated `m.Api.HttpRequest` through `request(...)`.

## Facade Usage

The URLs below are configuration examples. Requests require a reachable service;
these snippets are not evidence of a successful external integration. Supply the
service's real settings under `Api` before executing the calls.

```python
from __future__ import annotations

from flext_api import FlextApi, FlextApiSettings

settings = FlextApiSettings(Api={"base_url": "https://api.example.com"})
api = FlextApi(runtime_settings=settings)

result = api.get(
    "/users",
    headers={"Accept": "application/json"},
    request_kwargs={"params": {"limit": 10, "active": True}},
)

if result.success:
    response = result.value
    print(response.status_code)
else:
    print(result.error)
```

## Client Usage

```python
from __future__ import annotations

from flext_api import FlextApi, FlextApiSettings, c, m

settings = FlextApiSettings(Api={"base_url": "https://api.example.com"})
client = FlextApi(runtime_settings=settings).client

request = m.Api.HttpRequest.model_validate({
    "method": c.Api.Method.GET,
    "url": "/users",
    "headers": {"Accept": "application/json"},
    "query_params": {"limit": "10"},
    "timeout": settings.Api.timeout,
})

result = client.request(request)
```

### Connections and Credentials

- Calls inside `with FlextApi(...)` share connections. A request with its own
  `sni_hostname`, or with a `verify_tls` that differs from the settings, opens a new one:
  a connection is verified once, for one name.
- Those shared connections keep the cookies they receive: a later call of the same block
  sends them back, within the scope each cookie declares, and the end of the block drops
  them. A request with its own connection, or outside a block, sends and keeps none.
  `async with FlextApiAsyncClient(...)` follows the same rule.
- `Authorization` comes from the first source that declares it: the request, the injected
  credential, the default headers, then the user information of the URL.
- A URL or a header that cannot be sent is a failure. The error never quotes the URL or
  the header value.

## Request Body

Use the facade for typical application code:

```python
from __future__ import annotations

from flext_api import FlextApi

api = FlextApi()
result = api.post(
    "/users",
    data={"name": "Alice", "email": "alice@example.com"},
    headers={"Content-Type": "application/json"},
)
```

Use `request_kwargs` for query parameters and request options that belong to
`m.Api.HttpRequest` normalization.

## Error Handling

Every call returns `p.Result[p.Api.HttpResponse]`.

The wire response boundary is `p.Api.HttpTransportResponse`, distinct from the
domain response contract `p.Api.HttpResponse`. Both are runtime-checkable
protocols. Transport adapters import `FlextApiTransport` from `flext_api` and read
`FlextApiTransport.nodes`; opening the letters does not load the HTTP library. Its
`Client` and `AsyncClient` are the native HTTPX classes. The existing domain HTTP ports
remain separate from these transport implementation details.
Wire protocols annotate existing responses; the service constructs returned
values with `m.Api.HttpResponse`, since protocols are never constructors.
Native Rope rewires the transport declaration and its actual consumers together;
domain response annotations retain their model-derived protocol identity.
Consumers bind the API protocol facade once; inherited contracts arrive through
that facade's MRO. Runtime service specializations bind the same facade at runtime.

```python
from __future__ import annotations

from flext_api import FlextApi

result = FlextApi().get("/health")
if result.failure:
    print(result.error)
else:
    response = result.value
    print(response.status_code)
```

The result contract is the canonical FLEXT railway contract: inspect `success` or
`failure`, then use `value`, `error`, `unwrap()`, or higher-order methods such as `map`
and `flat_map`.
