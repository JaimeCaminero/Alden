"""HTTP endpoints and SSE encoding for text conversations."""

import json
from collections.abc import AsyncIterator
from datetime import datetime
from typing import cast

from fastapi import APIRouter, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from alden.api.errors import AldenError
from alden.application.conversation_service import ConversationNotFoundError, ConversationService
from alden.domain.conversation import Conversation, Message, StreamEvent

conversation_router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])


class CreateConversationRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=16_000)


class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    created_at: datetime
    generation_id: str | None


class ConversationResponse(BaseModel):
    id: str
    title: str | None
    created_at: datetime
    updated_at: datetime
    messages: list[MessageResponse]


def _conversation_response(
    conversation: Conversation, messages: list[Message]
) -> ConversationResponse:
    return ConversationResponse(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        messages=[
            MessageResponse(
                id=message.id,
                role=message.role,
                content=message.content,
                created_at=message.created_at,
                generation_id=message.generation_id,
            )
            for message in messages
        ],
    )


def _service(request: Request) -> ConversationService:
    return cast(ConversationService, request.app.state.conversation_service)


def _sse(event: StreamEvent) -> str:
    return f"event: {event.event}\ndata: {json.dumps(event.payload)}\n\n"


@conversation_router.post(
    "", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED
)
async def create_conversation(
    request: Request, body: CreateConversationRequest
) -> ConversationResponse:
    conversation = await _service(request).create_conversation(body.title)
    return _conversation_response(conversation, [])


@conversation_router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(request: Request, conversation_id: str) -> ConversationResponse:
    try:
        conversation, messages = await _service(request).get_conversation(conversation_id)
    except ConversationNotFoundError as error:
        raise AldenError(
            404,
            "Conversation not found",
            "The requested conversation does not exist.",
            "https://alden.local/problems/conversation-not-found",
        ) from error
    return _conversation_response(conversation, messages)


@conversation_router.post("/{conversation_id}/messages")
async def send_message(
    request: Request, conversation_id: str, body: SendMessageRequest
) -> StreamingResponse:
    service = _service(request)
    try:
        await service.ensure_conversation_exists(conversation_id)
    except ConversationNotFoundError as error:
        raise AldenError(
            404,
            "Conversation not found",
            "The requested conversation does not exist.",
            "https://alden.local/problems/conversation-not-found",
        ) from error

    async def event_stream() -> AsyncIterator[str]:
        async for event in service.stream_reply(conversation_id, body.content):
            yield _sse(event)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
