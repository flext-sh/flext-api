# HTTP client published at the root: flext-api requirements

- **Status:** Approved for A-01 to A-05; A-06 is Draft
- **Owner:** FLEXT operator
- **Decision date:** 2026-12-24
- **Target phase:** 0.12.x (integration `0.12.0-dev`)
- **Parent PRD:** [root publication and import routes](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/plans/2026-12-24-root-publication/plan.md),
  owner of the publication forms (P-02) and of the consumers; replacing the `flext-web`
  base with `flext-cli` is one "rebuilds today" line of the
  [hierarchical reuse PRD](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/plans/2026-12-24-hierarchical-reuse/plan.md)
- **Outbound HTTP requirements:** [outbound HTTP PRD](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/plans/2026-12-24-outbound-http/plan.md)
  (R-01 to R-12) and [ADR-040](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/architecture/adr/040-outbound-http-capability-ownership.md),
  accepted on 2026-12-24 through [flext #1000](https://github.com/flext-sh/flext/pull/1000).
  This document does not repeat them.
- **Owning ADRs:** [ADR-019 Decision 2](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/architecture/adr/019-service-contract-ports-operations.md#decision),
  [ADR-028 Decision 10](https://github.com/flext-sh/flext/blob/0.12.0-dev/docs/architecture/adr/028-facade-boundary-orchestrators-declarative-enforcement.md#decision-10)

<!-- TOC START -->

- [Problem](#problem)
- [Goals](#goals)
- [Non-goals](#non-goals)
- [Users](#users)
- [Requirements](#requirements)
  - [Functional](#functional)
  - [Non-functional](#non-functional)
- [Architecture](#architecture)
- [Migration and rollout](#migration-and-rollout)
- [Acceptance criteria](#acceptance-criteria)
- [Risks](#risks)
- [Decisions](#decisions)
- [Open question for the operator](#open-question-for-the-operator)
- [References](#references)

<!-- TOC END -->

## Problem

Until 2026-12-24 the `flext_api` root published the synchronous facade `FlextApi` and
neither of the two clients. A consumer that needed asynchronous HTTP imported the
`services` subpackage; when the import rule refused that path, the consumer had no route.
The two parts define the same `request` method, one with `def` and the other with
`async def`, so they cannot share one MRO. The letters also came from `flext-web`, so
the client installed a server.

One structural point remains: `FlextApi` builds its own client in a property
([`api.py`](../../src/flext_api/api.py)). ADR-019, Decision 2, says that the owning
service selects its implementation (A-06).

## Goals

- Every use of outbound HTTP enters through `from flext_api import …`.
- The asynchronous client has a route at the root with the same result contract as the
  synchronous one.
- The client inherits only from `flext-cli`.

## Non-goals

- The client behavior requirements (credential, deadline, TLS, connections): they belong
  to the outbound HTTP PRD.
- Retry, circuit breaker, cache, HTTP/3, GraphQL, WebSocket, OpenAPI discovery.
- A second client for the same mode (synchronous or asynchronous).

## Users

| User                                              | Need                                                             |
| ------------------------------------------------- | ---------------------------------------------------------------- |
| Upper packages (`flext-auth`, Oracle OIC and WMS) | Send requests through the port, without knowing the client class |
| Synchronous consumer service                      | `FlextApi` at the root                                           |
| Asynchronous consumer service                     | An asynchronous class or port at the root                        |

## Requirements

### Functional

| ID   | Priority | Requirement                                                                                                                                            | Source                                             |
| ---- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------- |
| A-01 | Must     | `FlextApi` is the synchronous entry at the root; no consumer needs `FlextApiClient` to send requests                                                   | Parent PRD P-01, P-05                              |
| A-02 | Must     | The asynchronous client is published at the root by a class declared in a root module, which composes the asynchronous part and the common base by MRO | Parent PRD P-02 (b)                                |
| A-03 | Should   | `p.Api` declares the asynchronous port beside `p.Api.Requester`, so the consumer service declares `t.Port[...]` without naming the class               | Parent PRD P-02 (c), ADR-019 D2                    |
| A-04 | Must     | After A-01 to A-03, the `services` subpackage has no consumer route: the codemod rewrites every import of it to the root                               | Parent PRD P-03                                    |
| A-05 | Must     | The letters and the service base inherit from `flext-cli`; no module reads a `Web` name                                                                | ADR-040 item 11 (accepted); hierarchical reuse PRD |
| A-06 | Should   | The facade receives the requester as a port, with the synchronous implementation as the factory, instead of building it in a property                  | ADR-019 D2                                         |

### Non-functional

| ID    | Priority | Requirement                                                                                 |
| ----- | -------- | ------------------------------------------------------------------------------------------- |
| AN-01 | Must     | `from flext_api import FlextApi` loads fewer than 100 modules in a fresh process            |
| AN-02 | Must     | Importing the root does not load the HTTP library; it loads on the first call               |
| AN-03 | Must     | Installing `flext-api` does not bring a web server                                          |

## Architecture

```mermaid
flowchart BT
    cli[flext-cli: letters and base] --> letters[flext_api c, t, p, m, u, s]
    letters --> base[common part: codec, URL, response]
    base --> sync[synchronous part]
    base --> async[asynchronous part]
    sync --> facade[FlextApi at the root]
    async --> asyncroot[asynchronous class at the root]
    ports[p.Api.Requester and asynchronous port] -.-> facade
    ports -.-> asyncroot
```

- The parts stay where they are (`services/_services`); what changes is the public route.
- The root asynchronous class is form (b) of the parent PRD: the same MRO as
  `FlextApiAsyncClient` today, declared in a module the root publishes.
- The port (A-03) is form (c): the upper package declares `t.Port[p.Api...]` and the
  owning service chooses the implementation; the class name does not appear in a letter.
- The synchronous side gets no new class: `FlextApi` already covers the HTTP verbs.

Measured on 2026-12-24 in a fresh process, after step 2: `from flext_api import FlextApi`
loads 975 modules and `u` 963, with no server among them. It was 703 before the import
rule required each letter at module level. AN-01 is not met; the loading form and slices
2 and 3 of the hierarchical reuse PRD own the cure.

## Migration and rollout

| Step | Delivers                                                                                    | State                                                                     |
| ---- | ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| 1    | Credential and requester ports, effective settings, reused connections                      | done: [#265](https://github.com/flext-sh/flext-api/pull/265)              |
| 2    | A-05: the letters inherit from `flext-cli`                                                  | done: [#270](https://github.com/flext-sh/flext-api/pull/270)              |
| 3    | A-01 to A-03: `FlextApiAsyncClient` in a root module and `p.Api.AsyncRequester`             | done with this revision                                                   |
| 4    | A-04: each consumer moves its lock, imports from the root and deletes its own HTTP protocol | one pull request per consumer                                             |
| 5    | A-06: the facade receives the client as a port                                              | waits for the decision below                                              |

## Acceptance criteria

| ID    | Requirement | Observable condition                                                                                          |
| ----- | ----------- | ------------------------------------------------------------------------------------------------------------- |
| AC-01 | A-01, A-02  | The `flext-api` tests make synchronous and asynchronous calls to a loopback server importing only the root    |
| AC-02 | A-04        | After `make mod`, no known consumer imports `flext_api.services`, and its `make gen` passes                   |
| AC-03 | A-05, AN-03 | The locked `flext-api` install contains neither `flext-web`, FastAPI nor Uvicorn                              |
| AC-04 | AN-01       | The fresh-process import gate passes for `FlextApi`                                                           |
| AC-05 | all         | `make check` and `make tests` pass in `flext-api` and in the members above it                                 |

## Risks

| Risk                                                                              | Response                                                         |
| --------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| Another lane had unpublished patches in the same files as #265                    | Redo them on top of `3db9c909`                                   |
| `verify_ssl=False` takes effect with #265                                         | Search each consumer for the option before `make upg`            |
| The asynchronous port without a consumer would be unused code                     | A-03 lands only with the first service that declares it          |

## Decisions

The operator ordered on 2026-12-24 to finish the plan with no violation kept. The
recommendations became:

1. The asynchronous client has a class **and** a port. The port lets a consumer delete
   its own protocol; the class is the factory of the port.
2. The class keeps the name `FlextApiAsyncClient`, so a consumer changes only the path of
   its import.

## Open question for the operator

A-06 changes how the facade receives its client, and `FlextApi.client` is public. Accept
it as a separate breaking change? Recommendation: yes, after step 4.

## References

- Code at revision `3db9c909`: [`api.py`](../../src/flext_api/api.py),
  [`__init__.py`](../../src/flext_api/__init__.py),
  [`services/`](../../src/flext_api/services/), [`pyproject.toml`](../../pyproject.toml).
- [flext-api #265](https://github.com/flext-sh/flext-api/pull/265), integrated at `3db9c909`.
- [flext #1000](https://github.com/flext-sh/flext/pull/1000): ADR-040 and outbound HTTP PRD, integrated.
- Parent PRD: requirements P-01, P-02, P-03 and P-05.
