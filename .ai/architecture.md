# ALDEN V0 — Milestone 0 Architecture

**Status:** Draft 0.1  
**Last updated:** 2026-10-04

## Architectural intent

Milestone 0 creates boundaries—not premature AI subsystems. The application is
a small HTTP service whose transport, configuration, persistence, and runtime
concerns can change independently.

```text
HTTP client
    |
FastAPI transport (routes, request IDs, error mapping)
    |
Application services (health/readiness only in V0)
    |                         |
Configuration ------------ Persistence adapter
                                  |
                             PostgreSQL
```

## Proposed repository structure

```text
.
├── .ai/
│   ├── specification.md
│   ├── architecture.md
│   ├── implementation-plan.md
│   └── decisions/
├── src/alden/
│   ├── api/                 # HTTP routes, middleware, error presentation
│   ├── application/         # use cases and ports
│   ├── config/              # validated settings and logging setup
│   ├── infrastructure/      # database and external runtime adapters
│   └── main.py              # composition root only
├── migrations/              # versioned database migrations
├── tests/
│   ├── unit/
│   └── integration/
├── docker/
├── docs/
├── .env.example
├── compose.yaml
├── Dockerfile
├── pyproject.toml
├── README.md
└── .gitignore
```

The directories below `src/alden/` are proposed boundaries. Empty abstraction
layers should not be created simply to fill this diagram; each is introduced
only when Milestone 0 needs it.

## Component responsibilities

| Component | Owns | Must not own |
| --- | --- | --- |
| API | HTTP validation, routes, correlation middleware, error serialization | SQL, business policy, LLM/provider details |
| Application | health/readiness use cases and dependency ports | FastAPI objects, concrete database drivers |
| Config | environment parsing, validation, secret-safe settings | request logic |
| Infrastructure | PostgreSQL connection and migration integration | HTTP response formatting |
| Composition root | dependency wiring and process startup | business rules |

## Data and operational design

- PostgreSQL is the only runtime dependency planned for V0.
- Migrations are append-only, reviewed files. No application startup migration is
  assumed; the final migration execution policy remains a decision.
- A named Docker volume preserves local database state.
- The readiness check uses a bounded database probe. Liveness does not query the
  database.
- Log records are structured and include timestamp, level, event, trace ID,
  HTTP method/path/status/duration when relevant. Secret-bearing fields are not
  logged.

## Deferred architecture

No LLM, conversation, memory, tool registry, orchestration, agent, vector
database, websocket, SSE, STT, or TTS interfaces are defined in V0. They need
their own specifications and ADRs when their requirements are known.

## Confirmed future direction

ALDEN is intended to run locally and evolve into a conversational text-and-voice
assistant. Python and FastAPI are the selected backend direction. Future voice
architecture will treat Faster-Whisper as an STT candidate; its suitability must
be benchmarked on the target hardware. MCP servers and internet search are
future controlled integrations and therefore belong behind the future tool and
permission boundaries rather than directly in the orchestrator.
