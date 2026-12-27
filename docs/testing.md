# Testing Plan & Strategy

<!-- Revision 2026-12-08.1; Marlon Costa <marlon.costa@datacosmos.com.br>;
Datacosmos. -->

<!-- TOC START -->

- [Overview](#overview)
- [Test Structure](#test-structure)
- [Unit Tests](#unit-tests)
- [Integration Tests](#integration-tests)
- [Running Tests](#running-tests)
- [Test Data and Helpers](#test-data-and-helpers)
- [HTTP Failure Cases](#http-failure-cases)
- [Success Metrics](#success-metrics)
- [Risk Mitigation](#risk-mitigation)

<!-- TOC END -->

## Overview

This document describes the testing strategy for `flext_api`. Exercise the public
`FlextApi` facade and its real HTTP client with injected `runtime_settings`.
Configure API fields under the `Api` namespace.

- `FlextApiSettings` owns configuration.
- `FlextApi.client` exposes the configured HTTP client.
- `FlextApi` provides `get`, `post`, `put`, `patch`, `delete`, and `request`.
- `m.Api.HttpRequest` and `m.Api.HttpResponse` own request and response validation.
- HTTP methods return `p.Result[p.Api.HttpResponse]`. Inspect a successful result
  with `unwrap()` and a failed result with `error`.

A decoded HTTP 404 is a successful exchange with a response whose `client_error`
is true. A validation, transport, or decoding failure produces a failed result.
Do not equate `result.success` with an HTTP 2xx status.

## Test Structure

```text
tests/
├── unit/           # Model, serialization, facade, and loopback HTTP contracts
├── utilities.py    # Shared HTTP peer through the tests u.Tests facade
└── conftest.py     # Shared pytest configuration
```

Keep multi-component and external-service scenarios in their applicable test tiers.
An external service test requires the declared environment and its own runtime proof.

The examples below use the repository's `tests` facade and development environment.
The single `u.Tests.http_server` owner binds `ThreadingHTTPServer` to loopback on
an operating-system-assigned port. It closes the server and joins its thread in
`finally`. The facade and HTTP client are never replaced.

The peer serves the supplied GET response. A POST echoes the received bytes with
status 201; a subsequent GET lists the received JSON documents. This is a bounded
HTTP serialization fixture. It does not implement user or order business rules.

## Unit Tests

Model tests call the public validation boundary directly. A nonempty relative URL is
also valid for a client configured with a base URL.

```python
import pytest

from tests import c, m, tm, u

request = m.Api.HttpRequest(method="GET", url="https://api.example.com/users")
tm.that(request.method, eq=c.Api.Method.GET)
tm.that(request.url, eq="https://api.example.com/users")

with pytest.raises(c.ValidationError):
    m.Api.HttpRequest(method="GET", url="")

response = m.Api.HttpResponse(
    status_code=500,
    headers={"Content-Type": "application/json"},
    body={"error": "server error"},
)
tm.ok(response.server_error)
tm.that(response.success, eq=False)
```

HTTP tests send actual requests through `FlextApi`. The server supplies the HTTP
status and bytes; the production client decodes and classifies them.

```python
from tests import FlextApi, settings, tm, u

with u.Tests.http_server(b'[{"id":1,"name":"Alice"}]') as base_url:
    api = FlextApi(
        runtime_settings=settings.clone(Api={"base_url": base_url}),
    )
    result = api.get("/users")
    tm.ok(result.success)
    response = result.unwrap()
    tm.that(response.status_code, eq=200)
    tm.that(response.body, eq=[{"id": 1, "name": "Alice"}])

with u.Tests.http_server(b'{"error":"not found"}', status=404) as base_url:
    api = FlextApi(
        runtime_settings=settings.clone(Api={"base_url": base_url}),
    )
    result = api.get("/users/404")
    tm.ok(result.success)
    response = result.unwrap()
    tm.that(response.status_code, eq=404)
    tm.ok(response.client_error)
    tm.that(response.success, eq=False)
```

The collected owners are
[`test_model_contract.py`](https://github.com/flext-sh/flext-api/blob/0.12.0-dev/tests/unit/test_model_contract.py) and
[`test_response_wire_content.py`](https://github.com/flext-sh/flext-api/blob/0.12.0-dev/tests/unit/test_response_wire_content.py).
They cover model failures, GET users, a single user, HTTP 404, raw bytes, absolute
query preservation, and the answers without content for HEAD, 204 and 304.

## Integration Tests

A POST followed by GET checks request serialization and response decoding across
real HTTP exchanges. The fixture stores the bytes it receives. It does not invent
an order identifier or replace `FlextApi.request`.

```python
from tests import FlextApi, settings, t, tm, u

order: t.JsonMapping = {"item": "book", "quantity": 2}

with u.Tests.http_server(b"[]") as base_url:
    api = FlextApi(
        runtime_settings=settings.clone(Api={"base_url": base_url}),
    )
    create_result = api.post("/orders", data=order)
    tm.ok(create_result.success)
    created = create_result.unwrap()
    tm.that(created.status_code, eq=201)
    tm.that(created.body, eq=order)

    list_result = api.get("/orders")
    tm.ok(list_result.success)
    listed = list_result.unwrap()
    tm.that(listed.status_code, eq=200)
    tm.that(listed.body, eq=[order])
```

The same scenario belongs to the collected wire-contract test module. Production
order creation, persistence, authorization, and generated identifiers require a real
service with those contracts; this generic HTTP library does not own them.

## Running Tests

Use the canonical Make entrypoints from the declared repository context:

```bash
ai-hub run -- make check
ai-hub run -- make tests
```

`make tests` selects the applicable test inventory through the native runner.
Read its collection and execution receipt before reporting which tests ran.
A Markdown option or a Python fence does not prove that a documentation example was
collected. For a Markdown execution claim, require the actual item identity and
successful setup, call, and teardown for the candidate under review.

The unit tests provide executable coverage of the scenarios described here.
Their results do not establish that the Markdown fences themselves executed.
See the [shared testing guide](guides/testing.md) for selection and receipt rules.

## Test Data and Helpers

Reuse the existing test utilities. Do not introduce a second HTTP server, a facade
subclass that replaces `request`, or a client factory that hides configuration.

`settings.clone(Api={...})` retains the typed settings owner while changing the
scenario's API fields. A new settings instance uses `FlextApiSettings(Api={...})`.
Pass either instance through `runtime_settings=`.

```python
from tests import FlextApi, settings, tm

runtime_settings = settings.clone(Api={"base_url": "https://api.example.com"})
api = FlextApi(runtime_settings=runtime_settings)

tm.that(api.client.base_url, eq=runtime_settings.Api.base_url)
tm.that(api.client.timeout, eq=runtime_settings.Api.timeout)
```

For wire assertions, pass `seen: list[m.Api.HttpRequest]` to
`u.Tests.http_server`. The peer records the received method, path, headers, and
body bytes. The collected HTTP tests use these observations to verify query
parameters, `Api.default_headers`, per-request header overrides, and POST payloads.

## HTTP Failure Cases

Supply malformed JSON over HTTP to exercise the actual response decoder. A
fabricated successful result would bypass this boundary.

```python
from tests import FlextApi, m, settings, tm, u

seen: list[m.Api.HttpRequest] = []
with u.Tests.http_server(b"{", seen) as base_url:
    api = FlextApi(
        runtime_settings=settings.clone(Api={"base_url": base_url}),
    )
    result = api.get("/invalid-json")

tm.ok(result.failure)
tm.that(result.error, has="JSON deserialization")
tm.that([request.url for request in seen], eq=["/invalid-json"])
```

Keep invalid request-input tests at the public boundary, as in
[`test_request_payload.py`](https://github.com/flext-sh/flext-api/blob/0.12.0-dev/tests/unit/test_request_payload.py). Assert the
observed failure instead of replacing it with an empty body, `None`, or `r.ok`.

## Success Metrics

- **Test results:** report the actual collected, selected, executed, and excluded items.
- **Coverage:** use the current configured thresholds and candidate-specific receipts.
- **Determinism:** use the bounded loopback peer for HTTP mechanics and declared
  environments for external services.
- **Maintainability:** exercise public facades, reuse the HTTP owner, and retain
  explicit success and failure assertions.
- **Evidence:** distinguish Python suite results from Markdown execution and
  production-service validation.

## Risk Mitigation

- **Flaky tests:** use loopback and an operating-system-assigned port, with cleanup
  guaranteed by the shared context manager.
- **External dependencies:** retain their declared integration prerequisites and
  report unavailable or unexecuted scenarios explicitly.
- **Coverage gaps:** preserve success paths, HTTP error statuses, model validation,
  request serialization, response decoding, and exact wire content.

Keep this authored guide aligned with the current public API. The member copy of
`docs/guides/testing.md` is generated from the workspace source; update that owner
and regenerate when its shared contract changes.
