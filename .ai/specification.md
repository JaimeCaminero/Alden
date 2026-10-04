# ALDEN V0 — Milestone 0: Engineering Foundation

**Status:** Draft 0.2 — baseline decisions recorded  
**Owner:** ALDEN project  
**Last updated:** 2026-10-04

## 1. Purpose

Milestone 0 establishes a repeatable engineering foundation for ALDEN. It does
not deliver an AI assistant, LLM integration, tools, memory, voice, or agent
execution. Its outcome is a small, runnable service skeleton and the project
controls needed to evolve it safely.

## 1.1 Confirmed product direction

The following direction is approved for subsequent milestone specifications:

- ALDEN runs locally as a personal assistant.
- It supports fluent, ongoing text and voice conversation, including simple and
  complex questions and user-assigned tasks.
- It will use Python and FastAPI for its backend.
- It will eventually use local speech-to-text and text-to-speech capabilities.
  Faster-Whisper is the initial speech-to-text candidate and must be evaluated
  against the target hardware before adoption as the default implementation.
- It will connect to external services through MCP servers and be able to search
  the internet, subject to future permission and safety specifications.

These statements describe future milestones; they do not introduce voice, MCP,
web search, or model code into Milestone 0.

## 2. Scope

### In scope

- A Python project with reproducible dependency management.
- A minimal FastAPI application with versioned HTTP routing.
- Health endpoints suitable for local development and container orchestration.
- Environment-based configuration with validation and no committed secrets.
- Structured application logging, request correlation, and consistent API error
  responses.
- PostgreSQL connectivity, a migration mechanism, and an initial non-domain
  migration that proves the workflow.
- Docker and Docker Compose configuration for local application and database
  development.
- pytest-based automated tests.
- CI that runs formatting/linting, type checks if adopted, and tests.
- Baseline documentation and this SDD artifact set.

### Explicitly out of scope

- Any LLM provider, prompting, conversation endpoint, streaming, or model usage.
- User accounts, authentication, authorization, or a production secrets vault.
- Tool execution, filesystem access, web access, memory, RAG, agents, voice,
  embeddings, or vector storage.
- Production deployment, cloud infrastructure, monitoring backends, or cost
  tracking.

## 3. Users and stakeholders

- **Primary user:** the ALDEN developer, who needs a reliable local development
  environment and clear contribution path.
- **Future user:** the person interacting with ALDEN; no user-facing capability
  is delivered in this milestone.
- **Operator:** the developer running containers and CI locally or in a hosted
  source-control environment.

## 4. Functional requirements

| ID | Requirement |
| --- | --- |
| FR-01 | The repository shall document setup, configuration, test, lint, migration, and container commands. |
| FR-02 | The service shall expose `GET /health/live`, returning success when the process can serve requests. |
| FR-03 | The service shall expose `GET /health/ready`, returning success only when required startup dependencies (initially PostgreSQL) are usable. |
| FR-04 | Configuration shall be loaded from environment variables, validated at startup, and have documented safe development defaults where appropriate. |
| FR-05 | The service shall emit structured logs that include a request/trace identifier for HTTP requests. |
| FR-06 | API failures shall use one documented, consistent JSON error shape and shall not expose secrets or internal tracebacks to clients. |
| FR-07 | Database schema changes shall be versioned and applied through one documented migration command. |
| FR-08 | Docker Compose shall run the service and a PostgreSQL instance locally with durable database storage. |
| FR-09 | The project shall include automated tests for configuration validation, health behavior, error handling, and a database/migration smoke path. |
| FR-10 | CI shall execute the agreed quality gates on pull requests and the default branch. |

## 5. Non-functional requirements

| Area | Requirement |
| --- | --- |
| Maintainability | Application, configuration, persistence, and transport code shall have explicit boundaries; no future LLM provider assumptions belong in Milestone 0. |
| Reproducibility | A new developer shall be able to start the documented local stack using only documented prerequisites and configuration. |
| Security | Secrets shall be supplied only through ignored local environment files or CI secret storage; example files shall contain placeholders only. |
| Reliability | Liveness and readiness must be distinct so an unavailable database does not make a live process appear ready. |
| Observability | Logs must be machine-readable and correlate request lifecycle events; sensitive values must be redacted or excluded. |
| Performance | The local health endpoints should complete within 500 ms under normal local conditions, excluding an unavailable-dependency timeout. |
| Compatibility | The supported Python and PostgreSQL versions shall be declared and CI-tested. |

## 6. Constraints and assumptions

- Python, FastAPI, PostgreSQL, Docker Compose, pytest, asynchronous I/O where
  useful, and environment-based configuration are the proposed technology
  direction, not yet irreversible product commitments.
- The foundation must preserve an LLM-provider-neutral architecture once model
  work begins.
- The project begins as a backend service; no web, desktop, or mobile client is
  part of this milestone.
- PostgreSQL must be usable without pgvector in this milestone. Vector support
  is deferred until the RAG/memory specification requires it.
- The local development target is Windows 11 with Docker Desktop. The primary
  development machine has an Intel i5-13400F, 32 GB RAM, and an NVIDIA GTX
  1080 Ti with 11 GB VRAM. Local, offline LLM operation is the initial product
  requirement; CUDA availability must be verified before voice/LLM benchmarks.
- Spanish (Spain) and English (British accent) are the initial conversation
  languages. Future voice interaction must support both push-to-talk and a
  user-controlled continuous-conversation mode.

## 7. Security and privacy requirements

- Commit a `.env.example` only; ignore actual `.env` files and credentials.
- Validate configuration without logging raw secret values.
- Limit CORS to an explicit development policy; do not default to an unrestricted
  production policy.
- Health endpoints must not return database URLs, credentials, stack traces, or
  internal topology.
- Container images and dependencies must use declared, reviewable versions.

## 8. Acceptance criteria

Milestone 0 passes only when all criteria below are demonstrably met.

1. A clean checkout can follow the README to run the service and PostgreSQL
   locally.
2. `GET /health/live` returns HTTP 200 with a documented success body while the
   process is running.
3. `GET /health/ready` returns HTTP 200 after the database is available and a
   safe non-200 response when it is not.
4. Missing or invalid required configuration fails clearly at startup without
   revealing sensitive data.
5. A request produces structured logs containing the returned/request-provided
   correlation ID, method, path, status, and duration.
6. An intentionally raised application error produces the documented error JSON
   contract and does not expose a traceback.
7. Bringing up the Compose stack, applying migrations, and restarting the stack
   preserves the database volume and completes without manual schema edits.
8. The complete automated test suite passes from the documented command,
   including the migration/database smoke path.
9. CI runs the agreed checks successfully from a clean environment.
10. `README.md`, `.ai/architecture.md`, `.ai/implementation-plan.md`, and this
    specification accurately describe the delivered foundation.

## 9. Test and evaluation plan

| Requirement area | Verification |
| --- | --- |
| Configuration | Unit tests covering defaults, missing values, invalid values, and redaction. |
| HTTP health | API tests covering liveness and readiness with database available/unavailable. |
| Error contract | API tests for validation and controlled unexpected-error paths. |
| Observability | Tests asserting a correlation ID is returned/propagated and present in emitted log records. |
| Persistence | Integration test applying migrations to an ephemeral PostgreSQL database and checking schema state. |
| Containers | Documented manual smoke test plus CI/build validation as selected in the implementation plan. |
| Regression | CI runs all automated gates on every pull request. |

## 10. Completion and change control

Changes to scope, technology selections, or acceptance criteria require an
update to this specification before implementation. Significant, reversible
architecture choices shall be captured in an ADR under `.ai/decisions/`.
