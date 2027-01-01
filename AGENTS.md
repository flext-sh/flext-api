# AGENTS.md — flext-api

Law: `~/.agents/rules/law.md`. Workspace contract: the branch-matched
[FLEXT root](https://github.com/flext-sh/flext/blob/0.12.0-dev/AGENTS.md)
(`../AGENTS.md` inside the workspace). This file holds only this package's facts.

**Package:** `flext_api` · deps: `flext-core`, `flext-cli`

## Overview

Typed outbound HTTP client of the FLEXT fleet. It owns the HTTP library, the request and
response models and the rules every consumer repeats. It serves nothing: inbound HTTP
belongs to `flext-web`. Consumers in FLEXT, measured on 2026-12-24: `flext-auth`,
`flext-oracle-oic`, `flext-oracle-wms`, `flext-quality` and `flext-tap-oracle-oic`.

## Structure

```text
src/flext_api/
├── api.py            # FlextApi facade: typed HTTP methods over one client
├── async_client.py   # FlextApiAsyncClient, published at the root
├── transport.py      # the only runtime import of the HTTP library
├── services/         # FlextApiClient (sync) and the shared parts
├── constants.py typings.py protocols.py models.py utilities.py   # AUTO-GENERATED facets
└── _config.py _settings.py _constants/ _models/ _protocols/ _typings/ _utilities/
```

## Code Map

| Need                              | Owner                                             |
| --------------------------------- | ------------------------------------------------- |
| One call                          | `FlextApi.get/post/put/patch/delete/request`      |
| Many calls on one connection pool | `with FlextApi(...) as api:` or `api.close()`     |
| Depend on HTTP without a library  | port `p.Api.Requester`, or `p.Api.AsyncRequester` |
| Calls on an event loop            | `async with FlextApiAsyncClient(...) as client:`  |
| Authenticate calls                | port `p.Api.CallCredentials`, injected            |
| OAuth 2.0 client credentials      | `flext_auth.services.FlextAuthClientCredentials`  |
| Basic header (RFC 7617)           | `u.Api.basic_authorization`                       |
| 2xx check plus typed payload      | `u.Api.decode_response(response, Model)`          |
| Exact wire bytes                  | `FlextApiClient.request_wire`                     |

## Conventions (specific to this package)

- Consumers never import the HTTP library. A missing capability is added here with the
  consumer that needs it, never worked around there.
- Credentials authenticate the `settings.Api.base_url` origin only; an explicit request
  header wins. Do not put `Authorization` in `default_headers`: those follow absolute
  URLs to any origin.
- `settings.Api.timeout`, `verify_ssl` and `trust_env` apply to facade calls;
  `request_kwargs` overrides the first two per call. A hand-built `HttpRequest` states its
  own `timeout` and `verify_tls`.
- An HTTP error status is a successful exchange (`response.error`), and
  `decode_response` turns it into a failure. Redirects are not followed.
- No retry, circuit breaker, cache or API discovery: no consumer needs one, and
  implicit retry is forbidden ([ADR-040][adr-040]).
- `settings.Api.max_retries`, `log_requests`, `log_responses` and `headers` have no
  effect; do not set them in new code.
- Config/settings canonical pattern: ADR-005 (SSOT) and ADR-024 (DI config contract).
- Codemod governance (ast-grep + make mod): ADR-014.

[adr-040]: https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/architecture/adr/040-outbound-http-capability-ownership.md

## Commands

```bash
make check
make tests
```
