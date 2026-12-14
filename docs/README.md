# FLEXT-API

> Updated v1.1 — 2026-12-06. Marlon Costa
> <marlon.costa@datacosmos.com.br> — Datacosmos.

<!-- TOC START -->

- [Overview](#overview)
  - [Core Features](#core-features)
  - [Integration with the FLEXT Ecosystem](#integration-with-the-flext-ecosystem)
- [Current Source Structure](#current-source-structure)
  - [Key Architectural Patterns](#key-architectural-patterns)
- [Documentation Structure](#documentation-structure)
  - [Architecture & Design](#architecture-design)
  - [Development & Integration](#development-integration)
- [Quick Start](#quick-start)
  - [Installation](#installation)
  - [Basic HTTP Client Usage](#basic-http-client-usage)
  - [Settings-Driven Configuration](#settings-driven-configuration)
  - [FastAPI Application Setup](#fastapi-application-setup)
- [Testing](#testing)
- [Current Status](#current-status)
  - [Production Readiness](#production-readiness)
- [Contributing](#contributing)
- [Roadmap](#roadmap)
  - [Immediate (Next Release)](#immediate-next-release)
  - [Short-term (Next Month)](#short-term-next-month)
  - [Long-term (Next Quarter)](#long-term-next-quarter)

<!-- TOC END -->

[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![Current](https://img.shields.io/badge/status-production--ready-brightgreen.svg)](#)
[![HTTP Foundation](https://img.shields.io/badge/http-foundation-green.svg)](#)
[![Documentation](https://img.shields.io/badge/docs-organized-blue.svg)](../)

**HTTP client foundation** for the FLEXT enterprise data integration platform. FLEXT-API
provides a typed HTTP facade (`FlextApi`), a low-level client (`FlextApiClient`),
Pydantic v2 request/response models, and railway-oriented error handling through
`p.Result`.

> **STATUS**: Version 0.12.0-dev — public HTTP facade, settings, and model layer
> implemented. Additional protocols, middleware, and schema generation are not yet part
> of the public API.

---

## Overview

FLEXT-API serves as the **HTTP foundation** for FLEXT's enterprise data integration
platform. It eliminates HTTP implementation duplication while maintaining
enterprise-grade patterns: typed settings, validated request/response models, and
`p.Result`/`r` error handling.

### Core Features

- **HTTP Client Foundation** — `FlextApi` facade with `get/post/put/patch/delete`
- **Typed Settings** — `FlextApiSettings` with env-var support (`FLEXT_API_*`)
- **Pydantic v2 Models** — `m.Api.HttpRequest` and `m.Api.HttpResponse`
- **Railway Pattern** — `p.Result` error handling for every operation
- **Protocol Plugin Foundation** — lifecycle contracts through `p.Api.Manager` and
  `p.Api.Plugin`; concrete protocol implementations remain application-owned

### Integration with the FLEXT Ecosystem

- **flext-core** → Foundation patterns (`c`, `t`, `p`, `m`, `u`, `r`, `s`)
- **FLEXT Data Platform** → HTTP operations for data pipeline orchestration
- **FLEXT Projects** → Shared HTTP facade preventing duplicate implementations

---

## Current Source Structure

```text
src/flext_api/
├── __init__.py              # Public facade exports
├── __version__.py           # Version management
├── api.py                   # FlextApi public facade
├── base.py                  # FlextApiServiceBase
├── _config.py               # Config integration
├── _settings.py             # FlextApiSettings
├── constants.py             # Public constants facade
├── _constants/              # Constant implementations
├── models.py                # Public models facade
├── _models/                 # Model implementations
├── protocols.py             # Public protocols facade
├── _protocols/              # Protocol implementations (HTTP, plugins, transports, etc.)
├── typings.py               # Public typings facade
├── _typings/                # Typing implementations
├── utilities.py             # Public utilities facade
├── _utilities/              # Utility implementations
├── _settings.py             # Settings singleton
└── py.typed                 # Type checking marker
```

### Key Architectural Patterns

The configuration namespace schema is owned by the pure layer-zero
`config_namespace.py` helper using the upstream Core model facade. `_config.py`
consumes that declaration directly;
the public model holder composes the same declaration by MRO. Its open/frozen
Pydantic policy and existing `ConfigNamespace` access remain shared, without a
dependency from config back into `_models`.
Core owns the Pydantic foundation; this helper adds no direct SDK dependency.

- **Clean Architecture** — Clear separation between public facades and private
  implementations
- **Railway Pattern** — `p.Result` error handling through every HTTP path
- **MRO Composition** — Facades composed via mixin classes
- **Plugin Architecture** — Protocol plugin manager ready for future protocols
- **Configuration SSOT** — `config/*.yaml` and `FlextApiSettings` as the single source
  of truth

---

## Documentation Structure

### Architecture & Design

- **[Architecture Overview](architecture/overview.md)** — System design and patterns
- **[API Reference](api-reference/README.md)** — Core API, protocols, middleware,
  schemas, and storage docs

### Development & Integration

- **[Getting Started](guides/getting-started.md)** — Installation and setup guide
- **[Configuration Guide](guides/configuration.md)** — Configuration patterns and best
  practices
- **[HTTP Client Guide](guides/http-client.md)** — HTTP client usage and patterns
- **[Testing Guide](testing.md)** — Public API tests and controlled HTTP examples
- **[Workspace Testing Guide](guides/testing.md)** — Shared workspace testing guidance
- **[Troubleshooting](guides/troubleshooting.md)** — Common issues and solutions

---

## Quick Start

### Installation

```bash
# Provision the declared environment from the FLEXT workspace
make setup
```

### Basic HTTP Client Usage

```python
from __future__ import annotations

from flext_api import FlextApi, FlextApiSettings

settings = FlextApiSettings(Api={"base_url": "https://api.example.com", "timeout": 30})
api = FlextApi(runtime_settings=settings)

result = api.get("/users")
if result.success:
    response = result.unwrap()
    print(f"Status: {response.status_code}")
    print(f"Body: {response.body}")
else:
    print(f"Error: {result.error}")
```

### Settings-Driven Configuration

```python
from __future__ import annotations

from flext_api import FlextApiSettings

settings = FlextApiSettings(
    Api={
        "base_url": "https://api.example.com",
        "timeout": 30.0,
        "max_retries": 3,
        "default_headers": {"User-Agent": "flext-api"},
    },
)

print(settings.Api.base_url)
print(settings.Api.timeout)
```

### FastAPI Application Setup

A FastAPI application factory is **not** currently part of the public API. Use
`FlextApi` and `FlextApiClient` directly in your own FastAPI/Starlette application if
needed.

---

## Testing

```bash
# Run the native quality gates
ai-hub run -- make check

# Run the collected flext-api test suite
ai-hub run -- make tests
```

The Python suite exercises the public models, facade, and controlled loopback HTTP
transport. Markdown examples describe the public interface. Their presence in a guide
does not prove that the test collection executed them. Examples for an application
service require that service's real settings and endpoints.

---

## Current Status

| Metric                 | Status      | Details                                     |
| ---------------------- | ----------- | ------------------------------------------- |
| **Core Functionality** | Complete    | HTTP client facade and settings implemented |
| **Test Coverage**      | In progress | Public model/facade and loopback HTTP tests |
| **Type Safety**        | Strict      | FLEXT patterns and Pydantic v2 models       |
| **Code Quality**       | In progress | Ruff / Pyrefly gates via `make check`       |
| **FLEXT Integration**  | Active      | Full flext-core facade integration          |

### Production Readiness

- **Enterprise Patterns**: `r`, `s`, and MRO composition integrated
- **Error Handling**: Railway-oriented error management on every HTTP path
- **Configuration**: Environment-aware settings with validation
- **Documentation**: User-facing guides and API reference updated to the real API
- **Testing**: Collected Python tests run through `make tests`; external-service
  examples require separate execution evidence

---

## Contributing

1. **Code Standards**: Follow FLEXT patterns (facades `c/t/p/m/u/r`, MRO, Pydantic v2)
2. **Testing**: Add tests that exercise the public facade and real models
3. **Documentation**: Update relevant guides when changing public APIs
4. **Quality Gates**: Run `make check` before opening a PR

---

## Roadmap

### Immediate (Next Release)

- **Documentation Cleanup**: Finish aligning all markdown examples with the real API
- **HTTP Client Hardening**: Timeouts, retries, and error classification improvements
- **Settings Coverage**: Env-var and nested-namespace validation tests

### Short-term (Next Month)

- **Authentication Helpers**: Settings-driven auth headers and credentials
- **Observability Integration**: Structured logging through the existing logger
- **Plugin Ecosystem**: Extend protocol plugin manager examples

### Long-term (Next Quarter)

- **Additional Protocols**: GraphQL, WebSocket, SSE (when the surface is ready)
- **Middleware API**: First-class request/response interception (if added)
- **Schema Generation**: OpenAPI/JSON Schema helpers from public models (if added)

---

**FLEXT-API** — Enterprise HTTP Foundation | Built for reliability and scale

```text

```
