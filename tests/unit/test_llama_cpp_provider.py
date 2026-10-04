from datetime import UTC, datetime

from alden.domain.conversation import Message, MessageRole
from alden.infrastructure.llama_cpp_provider import response_language_instruction


def _message(content: str) -> Message:
    return Message("message", "conversation", MessageRole.USER, content, datetime.now(UTC))


def test_response_language_instruction_selects_spanish() -> None:
    instruction = response_language_instruction([_message("¿Puedes explicarlo brevemente?")])

    assert "Spanish from Spain" in instruction


def test_response_language_instruction_defaults_to_british_english() -> None:
    instruction = response_language_instruction([_message("Please explain it briefly.")])

    assert "British English" in instruction
