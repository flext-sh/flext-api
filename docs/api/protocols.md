# Protocols API Reference

<!-- Revision 2026-12-08.3; Marlon Costa <marlon.costa@datacosmos.com.br>;
Datacosmos. -->

<!-- TOC START -->

- [Protocol Architecture](#protocol-architecture)
- [HTTP Protocol Implementation](#http-protocol-implementation)
  - [FlextApiClient Implementation](#flextapiclient-implementation)
  - [HTTP Request/Response Models](#http-requestresponse-models)
- [GraphQL Protocol Implementation](#graphql-protocol-implementation)
  - [GraphQL Support](#graphql-support)
- [WebSocket Protocol Implementation](#websocket-protocol-implementation)
  - [WebSocket Communication](#websocket-communication)
- [Server-Sent Events Protocol](#server-sent-events-protocol)
  - [Server-Sent Event Streaming](#server-sent-event-streaming)
- [Storage Backend Protocol](#storage-backend-protocol)
  - [Storage Backend Object Storage](#storage-backend-object-storage)
- [Protocol Stubs](#protocol-stubs)
  - [gRPC Stub - gRPC Protocol Buffers](#grpc-stub-grpc-protocol-buffers)
  - [Protobuf Stub - Binary Serialization](#protobuf-stub-binary-serialization)
- [Quality Metrics](#quality-metrics)
- [Usage Examples](#usage-examples)
  - [HTTP API Client](#http-api-client)
  - [Protocol Plugin System](#protocol-plugin-system)

<!-- TOC END -->

This section distinguishes the public HTTP implementation, typed extension contracts,
and protocols that have no concrete public implementation.

## Protocol Architecture

The public HTTP path is `FlextApi` and its configured `client`. Request and response
contracts are exposed through `p.Api` and validated through `m.Api`.
`p.Api.Manager` is the concrete plugin registry and lifecycle manager. It requires
no subclass implementation. It does not itself implement HTTP, GraphQL, WebSocket,
or schema validation.

```text
Protocol Layer
├── Protocol Implementations
│   ├── HTTP (REST APIs via FlextApi / FlextApiClient)
│   ├── GraphQL (not implemented in public API)
│   ├── WebSocket (not implemented in public API)
│   └── Server-Sent Events (not implemented in public API)
└── Protocol Plugin System (p.Api.Manager)
```

## HTTP Protocol Implementation

### FlextApiClient Implementation

Primary protocol implementation for REST APIs and HTTP-based communication.

These repository examples reuse the loopback peer from
[the testing guide](../testing.md). They exercise the real facade and client; the
peer does not implement user-management business rules.

```python
from tests import FlextApi, settings, tm, u

with u.Tests.http_server(b'{"users":[{"id":1,"name":"Alice"}]}') as base_url:
    runtime_settings = settings.clone(
        Api={
            "base_url": base_url,
            "default_headers": {"X-Client": "protocol-example"},
        },
    )
    api = FlextApi(runtime_settings=runtime_settings)
    result = api.get("/users", request_kwargs={"params": {"limit": "10"}})
    tm.ok(result.success)
    response = result.unwrap()
    tm.that(response.status_code, eq=200)
    tm.that(response.body, eq={"users": [{"id": 1, "name": "Alice"}]})
```

**Key Features:**

- Standard HTTP methods (GET, POST, PUT, PATCH, DELETE)
- Request/response validation via Pydantic models
- Monadic error handling through `p.Result`
- Settings-driven configuration

### HTTP Request/Response Models

Constructing a model validates data. It does not send a request or prove that a
remote server returned the response.

```python
from flext_api import c, m

request = m.Api.HttpRequest(
    method=c.Api.Method.POST,
    url="https://api.example.com/users",
    headers={"Content-Type": "application/json"},
    body={"name": "Alice", "email": "alice@example.com"},
)
response = m.Api.HttpResponse(
    status_code=201,
    headers={"Content-Type": "application/json"},
    body={"id": "1", "name": "Alice", "email": "alice@example.com"},
)

print(f"Method: {request.method}")
print(f"Status: {response.status_code}")
print(f"Body: {response.body}")
print(f"Success: {response.success}")
```

Actual client calls return `p.Result[p.Api.HttpResponse]`. Inspect both the result
and the HTTP status. A decoded 404 is a response with `client_error=True`;
validation, transport, and decoding failures remain failed results.

## GraphQL Protocol Implementation

### GraphQL Support

Protocol implementation for GraphQL APIs with query and mutation support.

This feature is not currently implemented in the public API.

## WebSocket Protocol Implementation

### WebSocket Communication

Protocol implementation for WebSocket connections and real-time messaging.

This feature is not currently implemented in the public API.

## Server-Sent Events Protocol

### Server-Sent Event Streaming

Protocol implementation for Server-Sent Events (SSE) for real-time data streaming.

This feature is not currently implemented in the public API.

## Storage Backend Protocol

### Storage Backend Object Storage

Protocol implementation for various storage backends (local filesystem, cloud storage,
etc.).

This feature is not currently implemented in the public API.

## Protocol Stubs

### gRPC Stub - gRPC Protocol Buffers

Stub implementation for gRPC services using Protocol Buffers.

This feature is not currently implemented in the public API.

### Protobuf Stub - Binary Serialization

Stub for Protocol Buffer serialization/deserialization.

This feature is not currently implemented in the public API.

## Quality Metrics

Coverage percentages require a report for the source candidate being reviewed.
The presence of an example or extension interface does not establish coverage or
a working transport.

| Public surface                            | Implementation or contract        |
| ----------------------------------------- | --------------------------------- |
| `FlextApi`                                | HTTP facade in `api.py`           |
| `FlextApi.client`                         | HTTP execution in `services/`     |
| `m.Api.HttpRequest`, `m.Api.HttpResponse` | Validated HTTP models             |
| `p.Api.Manager`                           | Plugin registry and lifecycle     |
| `p.Api.Protocol`, `p.Api.Schema`          | Abstract extension contracts      |
| GraphQL, WebSocket, SSE                   | No concrete public implementation |
| Storage, gRPC, Protobuf                   | No concrete public implementation |

The collected wire tests are in
[`test_response_wire_content.py`](https://github.com/flext-sh/flext-api/blob/0.12.0-dev/tests/unit/test_response_wire_content.py).
A passing Python suite does not prove execution of this Markdown page. Require the
collector's actual item identities and setup, call, and teardown outcomes before
claiming that its examples ran.

## Usage Examples

### HTTP API Client

Use the public methods directly. Keep the real `FlextApi` instance and its
`runtime_settings`; do not replace `request`, assign a substitute client, or
convert a failed result into `None`.

```python
from tests import FlextApi, settings, t, tm, u

user_payload = b'{"id":"123","name":"Alice","email":"alice@example.com"}'
new_user: t.JsonMapping = {"name": "Bob", "email": "bob@example.com"}

with u.Tests.http_server(user_payload) as base_url:
    api = FlextApi(
        runtime_settings=settings.clone(Api={"base_url": base_url}),
    )
    get_result = api.get("/users/123")
    tm.ok(get_result.success)
    user = get_result.unwrap()
    tm.that(user.status_code, eq=200)
    tm.that(
        user.body,
        eq={"id": "123", "name": "Alice", "email": "alice@example.com"},
    )

    create_result = api.post("/users", data=new_user)
    tm.ok(create_result.success)
    created = create_result.unwrap()
    tm.that(created.status_code, eq=201)
    tm.that(created.body, eq=new_user)
```

This checks GET and POST over HTTP. The peer echoes the submitted document. An
identifier generated during user creation belongs to the actual service contract;
this fixture does not fabricate one.

### Protocol Plugin System

Use the public `p.Api` namespace for plugin contracts.

| Contract         | Responsibilities                                              |
| ---------------- | ------------------------------------------------------------- |
| `p.Api.Plugin`   | Plugin identity, initialization, and shutdown                 |
| `p.Api.Protocol` | Supported protocols and actual request transmission           |
| `p.Api.Schema`   | Schema loading and request/response validation                |
| `p.Api.Manager`  | Load, resolve, list, unload, and shut down registered plugins |

A protocol implementation must perform its declared communication. A schema
implementation must use a real validator for its declared schema dialect. Returning
a fixed success or checking only whether keys exist does not establish either
contract. `load_plugin` receives an implementation of `p.Api.Plugin`; registry
success alone does not prove that implementation's transport or validator works.

For a loaded plugin, `unload_plugin` propagates a failed shutdown as a failed
Result and keeps the registry entry. The result preserves the original message,
code, structured data, exception and traceback. The API does not select recovery
or emit that failure; the calling service or CLI owns its handling policy. A
closed logging sink is not used by this failure path. Successful shutdown removes
the registration. An absent plugin still returns a failed Result.

The following example exercises only an empty registry and its missing-plugin
failure. It does not claim HTTP transmission or JSON Schema validation.

```python
from flext_api import p

manager = p.Api.Manager()
assert not manager.list_loaded_plugins()

missing = manager.resolve_plugin("not-loaded")
assert missing.failure
assert missing.error is not None

shutdown_result = manager.shutdown_all()
assert shutdown_result.success
```

HTTP behavior is exercised through the real facade and client. Plugin contracts define
extension points; each concrete implementation needs its own public runtime proof.
Do not infer additional protocol support from an interface or a successful registry
operation.
