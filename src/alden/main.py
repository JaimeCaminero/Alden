"""FastAPI composition root for ALDEN."""

import logging
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import Response
from starlette.middleware.base import RequestResponseEndpoint

from alden.api.conversations import conversation_router
from alden.api.errors import AldenError, problem_response
from alden.api.routes import health_router
from alden.application.conversation_service import ConversationService
from alden.config import Settings, get_settings
from alden.infrastructure.conversation_repository import SqlAlchemyConversationRepository
from alden.infrastructure.database import DatabaseHealth, SqlAlchemyDatabaseHealth
from alden.infrastructure.llama_cpp_provider import LlamaCppProvider
from alden.logging import configure_logging

logger = logging.getLogger(__name__)


def _request_id(request: Request, header_name: str) -> str:
    candidate = request.headers.get(header_name)
    if candidate and len(candidate) <= 128 and candidate.isprintable():
        return candidate
    return str(uuid.uuid4())


def create_app(
    settings: Settings | None = None,
    database_health: DatabaseHealth | None = None,
    conversation_service: ConversationService | None = None,
) -> FastAPI:
    """Create a configured app, allowing controlled dependency injection in tests."""

    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level)
    resolved_database_health = database_health or SqlAlchemyDatabaseHealth(
        resolved_settings.database_url
    )
    resolved_conversation_service = conversation_service
    if resolved_conversation_service is None and isinstance(
        resolved_database_health, SqlAlchemyDatabaseHealth
    ):
        resolved_conversation_service = ConversationService(
            SqlAlchemyConversationRepository(resolved_database_health.engine),
            LlamaCppProvider(
                resolved_settings.llm_base_url,
                resolved_settings.llm_model_name,
                resolved_settings.llm_timeout_seconds,
                resolved_settings.system_prompt,
            ),
            resolved_settings.conversation_context_token_limit,
        )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await resolved_database_health.close()

    app = FastAPI(title="ALDEN", version="0.2.0", lifespan=lifespan)
    app.state.database_health = resolved_database_health
    app.include_router(health_router)
    if resolved_conversation_service is not None:
        app.state.conversation_service = resolved_conversation_service
        app.include_router(conversation_router)

    @app.middleware("http")
    async def request_context(request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = _request_id(request, resolved_settings.request_id_header)
        request.state.request_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        response.headers[resolved_settings.request_id_header] = request_id
        logger.info(
            "request completed",
            extra={
                "event": "http_request",
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            },
        )
        return response

    @app.exception_handler(AldenError)
    async def alden_error_handler(request: Request, error: AldenError) -> Response:
        return problem_response(
            request,
            status_code=error.status_code,
            title=error.title,
            detail=error.detail,
            error_type=error.error_type,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, _: RequestValidationError) -> Response:
        return problem_response(
            request,
            status_code=422,
            title="Validation error",
            detail="The request is invalid.",
            error_type="https://alden.local/problems/validation-error",
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, _: Exception) -> Response:
        logger.exception("unhandled request error", extra={"event": "unhandled_error"})
        return problem_response(
            request,
            status_code=500,
            title="Internal server error",
            detail="An unexpected error occurred.",
            error_type="https://alden.local/problems/internal-error",
        )

    return app


app = create_app()
