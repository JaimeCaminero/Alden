FROM ghcr.io/astral-sh/uv:0.12.18 AS uv
FROM python:3.14.0-slim

COPY --from=uv /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

RUN addgroup --system alden && adduser --system --ingroup alden alden

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
RUN uv sync --frozen --no-dev

USER alden
EXPOSE 8000

CMD ["/app/.venv/bin/uvicorn", "alden.main:app", "--host", "0.0.0.0", "--port", "8000"]
