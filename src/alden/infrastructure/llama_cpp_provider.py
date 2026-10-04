"""Adapter for a local llama.cpp OpenAI-compatible HTTP server."""

import json
import re
from collections.abc import AsyncIterator
from typing import Any

import httpx

from alden.application.ports import (
    LlmProviderError,
    LlmProviderUnavailable,
    ProviderDelta,
)
from alden.domain.conversation import Message

SPANISH_SIGNAL = re.compile(
    r"[áéíóúüñ¿¡]|\b(que|qué|cómo|cuál|cuáles|para|con|una|uno|del|las|los|"
    r"por|gracias|hola|puedes|puedo|necesito|dame|explica|escribe|responde|"
    r"tengo|quiero|quieres|está|estoy)\b",
    re.IGNORECASE,
)


def response_language_instruction(messages: list[Message]) -> str:
    """Return a deterministic instruction for ALDEN's two supported languages."""

    latest_user_message = next(
        (message.content for message in reversed(messages) if message.role == "user"), ""
    )
    if SPANISH_SIGNAL.search(latest_user_message):
        return (
            "CRITICAL OUTPUT RULE: The user's most recent message is in Spanish. "
            "Reply only in Spanish from Spain. Do not use English or any other language."
        )
    return (
        "CRITICAL OUTPUT RULE: The user's most recent message is in English. "
        "Reply only in British English. Do not use Spanish or any other language."
    )


class LlamaCppProvider:
    """Stream chat-completion deltas from a separately managed llama-server."""

    provider_name = "llama.cpp"

    def __init__(
        self, base_url: str, model_name: str, timeout_seconds: float, system_prompt: str
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self.model_name = model_name
        self._timeout_seconds = timeout_seconds
        self._system_prompt = system_prompt

    async def stream_chat(self, messages: list[Message]) -> AsyncIterator[ProviderDelta]:
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": self._system_prompt},
                {"role": "system", "content": response_language_instruction(messages)},
            ] + [{"role": message.role, "content": message.content} for message in messages],
            "stream": True,
            "stream_options": {"include_usage": True},
            # Qwen3 can expose a reasoning mode. ALDEN's conversational path
            # prioritises an immediate user-facing answer; reasoning controls
            # belong to a later, explicit task mode.
            "chat_template_kwargs": {"enable_thinking": False},
        }
        timeout = httpx.Timeout(self._timeout_seconds, connect=5.0)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream(
                    "POST", f"{self._base_url}/v1/chat/completions", json=payload
                ) as response:
                    if response.status_code >= 500:
                        raise LlmProviderUnavailable(
                            "Runtime LLM no disponible",
                            "El servidor local de llama.cpp no está disponible.",
                            "https://alden.local/problems/llm-runtime-unavailable",
                        )
                    if response.is_error:
                        raise LlmProviderError(
                            "Error del runtime LLM",
                            "El servidor local de llama.cpp rechazó la generación.",
                            "https://alden.local/problems/llm-runtime-error",
                        )
                    async for line in response.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        data = line.removeprefix("data: ")
                        if data == "[DONE]":
                            return
                        yield self._parse_delta(data)
        except httpx.RequestError as error:
            raise LlmProviderUnavailable(
                "Runtime LLM no disponible",
                "No se pudo conectar con el servidor local de llama.cpp.",
                "https://alden.local/problems/llm-runtime-unavailable",
            ) from error

    @staticmethod
    def _parse_delta(data: str) -> ProviderDelta:
        try:
            payload: dict[str, Any] = json.loads(data)
        except json.JSONDecodeError as error:
            raise LlmProviderError(
                "Respuesta inválida del runtime LLM",
                "El servidor local devolvió un evento de streaming inválido.",
                "https://alden.local/problems/llm-runtime-protocol-error",
            ) from error
        choices = payload.get("choices", [])
        text = ""
        if choices:
            text = choices[0].get("delta", {}).get("content") or ""
        usage = payload.get("usage") or {}
        return ProviderDelta(
            text,
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
        )
