# Storage API Reference

> Updated v1.1 — 2026-12-06. Marlon Costa
> <marlon.costa@datacosmos.com.br> — Datacosmos.

<!-- TOC START -->

- [Modeling File Payloads with HTTP Models](#modeling-file-payloads-with-http-models)
- [What Is Not Implemented](#what-is-not-implemented)

<!-- TOC END -->

This page documents the storage/cache story for `flext-api`.

> **Current status:** `flext-api` does not expose a storage, cache, or file abstraction
> API. File-like payloads are transported as request/response bodies through the public
> `FlextApi` facade and `m.Api.HttpRequest` / `m.Api.HttpResponse` models.

## Modeling File Payloads with HTTP Models

This application example requires the real document service's settings. It sends
UTF-8 file content as JSON through the existing HTTP transport. It does not implement
multipart upload or a storage backend.

```python
from __future__ import annotations

from flext_api import FlextApi, FlextApiSettings, p


class FileUploadApi(FlextApi):
    """Example facade that POSTs a file payload as the request body."""

    def upload_document(
        self,
        filename: str,
        content: bytes,
    ) -> p.Result[p.Api.HttpResponse]:
        return self.post(
            "/documents",
            data={"filename": filename, "content": content.decode("utf-8")},
            headers={"Content-Type": "application/json"},
        )


def upload_report(
    runtime_settings: FlextApiSettings,
) -> p.Result[p.Api.HttpResponse]:
    """Upload through the real facade using the caller's service settings."""
    api = FileUploadApi(runtime_settings=runtime_settings)
    return api.upload_document("report.txt", b"Hello, FLEXT!")
```

`upload_report` returns the actual response to `POST /documents`. Inspect its status,
headers, and body through the result contract. A document ID and returned filename
belong to the service response; the client does not manufacture `id=1` or a successful
status. Request headers and request options follow the same public facade path as
other requests. The controlled POST echo test in `tests/unit/test_response_wire_content.py`
exercises JSON bytes over loopback HTTP; it does not validate an external document
service.

## What Is Not Implemented

The following storage concepts are **not** part of the current public API and are
therefore not documented as executable examples:

- `FlextApiStorage`, `FlextApiCache`, `MultiBackendStorage`
- `FlextFileProcessor`, `FileUploadMiddleware`
- `UploadFile`, `ImageResizer`, `ImageOptimizer`, `VirusScanner`
- File lifecycle helpers such as TTL, clear, or size operations

If a future release adds a storage abstraction, this page will be updated with real,
runnable examples.

```text

```
