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

## Terminal voice chat

With PostgreSQL, the ALDEN API, and the local `llama-server` serving Qwen
running, start an interactive conversation from another PowerShell window:

```powershell
uv run python scripts/terminal_voice_chat.py
```

The client creates one conversation and keeps its history for the session. It
prints Qwen's streamed response as text, then synthesizes and plays the complete
reply with the local Piper `en_GB-alan-medium` voice. Piper is loaded once per
session. WAV files are saved outside the repository under
`~/.local/alden/voice-evaluation/outputs/terminal-chat/`.

Alan is the provisional British-English voice, not the selected Spanish voice.
For a meaningful voice test, send English prompts; use `--no-audio` for Spanish
conversation until an `es-ES` voice is selected. Playback begins after Qwen has
finished the reply; this first test client does not yet stream synthesized audio
sentence by sentence.

The default paths match the isolated Piper evaluation environment on Windows.
Override them with `--piper-python`, `--voice-model`, and `--output-dir`, or set
`ALDEN_PIPER_PYTHON`, `ALDEN_TTS_MODEL`, and `ALDEN_TTS_OUTPUT_DIR`. Use
`--no-play` to generate WAVs without playing them, or `--no-audio` to test text
conversation only. The API URL defaults to `http://127.0.0.1:8000` and can be
changed with `--api-base-url` or `ALDEN_API_BASE_URL`.

This is a local test client, not yet the Milestone 2 speech API: audio is
generated after each complete text response, and microphone/STT are not part
of this script.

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
