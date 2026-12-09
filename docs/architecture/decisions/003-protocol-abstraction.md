# 003. Protocol Plugin Architecture

<!-- Revision 2026-12-08.2; Marlon Costa <marlon.costa@datacosmos.com.br>;
Datacosmos. -->

<!-- TOC START -->

- [Status](#status)
- [Context](#context)
- [Decision](#decision)
- [Consequences](#consequences)
  - [Positive](#positive)
  - [Negative](#negative)
- [Implementation Examples](#implementation-examples)
  - [Protocol Plugin Manager](#protocol-plugin-manager)
  - [HTTP Protocol Facade](#http-protocol-facade)
- [What Is Not Implemented](#what-is-not-implemented)
- [References](#references)

<!-- TOC END -->

Date: 2025-01-01

> Example update v1.1 — 2026-12-06. Marlon Costa
> <marlon.costa@datacosmos.com.br> — Datacosmos. Current examples use the actual
> public `p.Api` and HTTP facades with caller-provided implementations/settings.
> The original architectural decision and its date remain unchanged.

## Status

Accepted

## Context

Enterprise applications consume diverse APIs, but `flext-api` currently focuses on
HTTP/REST. The architecture keeps the HTTP surface clean while leaving room for future
protocol support through a plugin-style boundary.

## Decision

`flext-api` exposes a single HTTP-focused facade (`FlextApi`) and a typed protocol layer
(`p.Api`) for HTTP operations. Protocol plugins are managed by the exported
`FlextApiProtocolPluginManager` and `FlextApiTypesProtocolPlugin` shards, which provide
a railway result-oriented lifecycle contract.

**Current surface clarification (2026-12-06):** the shard names in the original
decision are not package-level exports. Their supported public entry points are
`p.Api.Manager`, `p.Api.Plugin`, `p.Api.Protocol`, `p.Api.Schema`,
`p.Api.Transport`, and `p.Api.Authentication`. Do not import private shards or add
compatibility exports for the earlier example.

## Consequences

### Positive

- Extensibility without changing `FlextApi`
- Unified `p.Result` error handling across boundaries
- Plugin and HTTP clients can be tested independently

### Negative

- Only HTTP is implemented today
- Plugin lifecycle adds a small amount of boilerplate

## Implementation Examples

### Protocol Plugin Manager

The manager accepts an actual plugin implementation supplied by the application.
The earlier `json-schema` example advertised version `1.0.0`, schema validation,
and serialization but only returned constant lifecycle success. Those names are
application capabilities, not a built-in JSON Schema validator. This example
preserves loading, listing, resolving, version inspection, and unloading through
the current public owner without manufacturing a plugin implementation.

```python
from __future__ import annotations

from flext_api import p


def run_plugin_lifecycle(plugin: p.Api.Plugin) -> p.Result[bool]:
    """Use the real manager with an application-provided plugin implementation."""
    manager = p.Api.Manager()
    manager.load_plugin(plugin).unwrap()
    print(manager.list_loaded_plugins())

    resolved = manager.resolve_plugin(plugin.name).unwrap()
    print(resolved.name, resolved.version)

    return manager.unload_plugin(plugin.name)
```

**Lifecycle repair (2026-12-08):** `unload_plugin` now propagates a failed
`plugin.shutdown` result with its original message, error code, structured data,
and exception. The plugin remains registered because shutdown did not complete.
The API neither logs that failure nor declares recovery. The calling service or
CLI owns recovery and final severity under its declared policy; the manager adds
no retry or fallback. Only successful shutdown removes the registration and
reports successful unloading. This resolves the earlier limitation in the
[current owner](https://github.com/flext-sh/flext-api/blob/0.12.0-dev/src/flext_api/_protocols/plugin_manager.py),
which discarded shutdown failure after emitting a warning.

The bulk `shutdown_all` API still attempts every registered plugin. Successful
shutdowns remove their registrations; failed ones remain registered. Its batch
result currently names the failed plugins but discards each shutdown's original
error code, structured data and exception. That aggregation remains a separate
limitation; the individual unload repair does not establish causal propagation
for the batch result.

### HTTP Protocol Facade

The HTTP extension adds an application method and delegates to the existing
`get` method. The caller must supply real namespaced settings. The service owns
the returned status and payload, including a health body such as
`{"status": "healthy"}`; the example does not synthesize that response.

```python
from __future__ import annotations

from flext_api import FlextApi, FlextApiSettings, p


class HttpOnlyApi(FlextApi):
    def health_check(self) -> p.Result[p.Api.HttpResponse]:
        return self.get("/health")


def check_health(
    runtime_settings: FlextApiSettings,
) -> p.Result[p.Api.HttpResponse]:
    """Call the configured service through the native HTTP client."""
    api = HttpOnlyApi(runtime_settings=runtime_settings)
    return api.health_check()
```

Inspect the returned HTTP response and its `success`/`client_error`/`server_error`
classification. Transport failures remain failure results. A controlled loopback
test can verify this HTTP path; it cannot qualify an external service's health.

## What Is Not Implemented

The following protocols are **not** currently exposed by `flext-api`:

- GraphQL
- WebSocket
- Server-Sent Events (SSE)
- gRPC / Protocol Buffers
- MQTT

If a future release adds support for additional protocols, this page will be updated
with real, runnable examples.

## References

- GitHub Issue: #159 - Protocol Plugin Architecture

```text

```
