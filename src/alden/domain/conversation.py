"""Conversation domain entities independent of HTTP and persistence."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class MessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"


class GenerationStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class Conversation:
    id: str
    created_at: datetime
    updated_at: datetime
    title: str | None


@dataclass(frozen=True)
class Message:
    id: str
    conversation_id: str
    role: MessageRole
    content: str
    created_at: datetime
    generation_id: str | None = None


@dataclass(frozen=True)
class Generation:
    id: str
    conversation_id: str
    provider: str
    model: str
    status: GenerationStatus
    created_at: datetime


@dataclass(frozen=True)
class StreamEvent:
    event: str
    payload: dict[str, object]
