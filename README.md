# ALDEN

ALDEN is a local-first personal AI assistant. Milestone 0 provides the
engineering foundation only; it does not yet include LLM, speech, MCP, web
search, memory, tools, or agents.

## Prerequisites

- Windows 11, Docker Desktop, and Git.
- Python 3.14 and [uv](https://docs.astral.sh/uv/).

## Local setup

```powershell
uv sync --all-groups
Copy-Item .env.example .env
docker compose up -d db
uv run alembic upgrade head
uv run uvicorn alden.main:app --reload
```

The service exposes:

- `GET /health/live` — process liveness.
- `GET /health/ready` — PostgreSQL dependency readiness.

## Quality checks

```powershell
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest -m "not integration"
uv run pytest -m integration
```

The integration suite starts a disposable PostgreSQL container through
testcontainers; Docker Desktop must be running.

## Containers

To run the full local stack:

```powershell
docker compose up --build
```

Apply migrations explicitly from the local `uv` environment after a new
deployment or schema change:

```powershell
uv run alembic upgrade head
```

## Specification and decisions

The source of truth is under [`.ai/`](.ai/): the Milestone 0 specification,
architecture, implementation plan, and ADRs.
