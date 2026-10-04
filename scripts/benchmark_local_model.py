"""Measure the local OpenAI-compatible model used by ALDEN M1.

Run from the repository root after starting llama-server. The prompts contain
no private data and are intentionally versioned to make comparisons repeatable.
"""

import argparse
import asyncio
import json
import statistics
import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

import httpx

from alden.config import DEFAULT_SYSTEM_PROMPT
from alden.domain.conversation import Message, MessageRole
from alden.infrastructure.llama_cpp_provider import response_language_instruction

PROMPTS = (
    ("es-corto-01", "Explica en dos frases qué es la fotosíntesis."),
    ("es-corto-02", "Dame una idea sencilla para organizar mi lista de tareas."),
    ("es-corto-03", "¿Cuál es la diferencia entre RAM y almacenamiento?"),
    ("es-corto-04", "Redacta un saludo cordial para empezar un correo."),
    ("es-corto-05", "Sugiere una cena vegetariana rápida para dos personas."),
    ("en-short-01", "Explain in two sentences what photosynthesis is."),
    ("en-short-02", "Suggest a simple way to organise a task list."),
    ("en-short-03", "What is the difference between RAM and storage?"),
    ("en-short-04", "Write a polite opening line for an email."),
    ("en-short-05", "Suggest a quick vegetarian dinner for two people."),
    (
        "razonamiento-01",
        "Tengo 90 minutos, tres tareas de 20, 35 y 45 minutos, y necesito 10 minutos "
        "de descanso. Propón un orden realista y explica el cálculo.",
    ),
    (
        "razonamiento-02",
        "A train leaves at 09:20 and takes 2 hours 45 minutes. What time does it arrive? "
        "Show the calculation briefly.",
    ),
    (
        "razonamiento-03",
        "Compara alquiler y compra de una bicicleta eléctrica para usarla dos veces por "
        "semana. Da los factores que debería considerar, sin inventar precios.",
    ),
    (
        "razonamiento-04",
        "Explica paso a paso por qué una contraseña larga y única es más segura que una "
        "corta reutilizada.",
    ),
    (
        "razonamiento-05",
        "I have a meeting at 14:00 UK time and a colleague is in Madrid. State the main "
        "timezone caveat and how to avoid a scheduling mistake.",
    ),
    (
        "largo-01",
        "Resume en cinco viñetas este texto: Un equipo pequeño mejora su producto mediante "
        "ciclos cortos. Recoge comentarios de usuarios, prioriza el problema más repetido, "
        "publica una mejora limitada y mide si reduce la fricción antes de iniciar el "
        "siguiente ciclo.",
    ),
    (
        "largo-02",
        "Draft a compact plan for learning conversational Spanish over four weeks. Include "
        "daily practice, listening, speaking and a weekly review.",
    ),
    (
        "largo-03",
        "Redacta un plan breve para preparar una presentación de diez minutos: objetivo, "
        "estructura, ensayo y revisión final.",
    ),
    (
        "largo-04",
        "Summarise the advantages and limitations of running an AI assistant locally, in "
        "two short paragraphs.",
    ),
    (
        "largo-05",
        "Escribe una lista priorizada de comprobaciones antes de actualizar el software de "
        "un ordenador personal.",
    ),
)


@dataclass(frozen=True)
class Result:
    name: str
    ttft_ms: int | None
    total_latency_ms: int
    output_tokens: int | None
    tokens_per_second: float | None
    response: str


async def measure_prompt(
    client: httpx.AsyncClient, endpoint: str, model: str, name: str, prompt: str
) -> Result:
    started_at = time.perf_counter()
    first_token_at: float | None = None
    output_tokens: int | None = None
    parts: list[str] = []
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": DEFAULT_SYSTEM_PROMPT},
            {"role": "system", "content": response_language_instruction_from_prompt(prompt)},
            {"role": "user", "content": prompt},
        ],
        "stream": True,
        "stream_options": {"include_usage": True},
        "chat_template_kwargs": {"enable_thinking": False},
        "temperature": 0.2,
        "max_tokens": 256,
    }
    async with client.stream("POST", endpoint, json=payload) as response:
        response.raise_for_status()
        async for line in response.aiter_lines():
            if not line.startswith("data: "):
                continue
            raw = line.removeprefix("data: ")
            if raw == "[DONE]":
                break
            event: dict[str, Any] = json.loads(raw)
            choices = event.get("choices", [])
            text = choices[0].get("delta", {}).get("content") if choices else None
            if text:
                if first_token_at is None:
                    first_token_at = time.perf_counter()
                parts.append(text)
            usage = event.get("usage") or {}
            output_tokens = usage.get("completion_tokens", output_tokens)
    finished_at = time.perf_counter()
    total_latency_ms = round((finished_at - started_at) * 1000)
    ttft_ms = round((first_token_at - started_at) * 1000) if first_token_at else None
    generation_seconds = (finished_at - first_token_at) if first_token_at else 0
    tokens_per_second = (
        round(output_tokens / generation_seconds, 2)
        if output_tokens is not None and generation_seconds > 0
        else None
    )
    return Result(name, ttft_ms, total_latency_ms, output_tokens, tokens_per_second, "".join(parts))


def response_language_instruction_from_prompt(prompt: str) -> str:
    """Build a transient message to reuse the runtime adapter's language policy."""

    synthetic_message = Message(
        "benchmark", "benchmark", MessageRole.USER, prompt, datetime.now(UTC)
    )
    return response_language_instruction([synthetic_message])


def median(values: Sequence[float | int | None]) -> float | None:
    present = [value for value in values if value is not None]
    return round(statistics.median(present), 2) if present else None


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--model", default="Qwen/Qwen3-8B-GGUF:Q4_K_M")
    args = parser.parse_args()
    endpoint = f"{args.base_url.rstrip('/')}/v1/chat/completions"
    async with httpx.AsyncClient(timeout=180) as client:
        results = [
            await measure_prompt(client, endpoint, args.model, name, prompt)
            for name, prompt in PROMPTS
        ]
    report = {
        "model": args.model,
        "prompt_count": len(results),
        "ttft_p50_ms": median([result.ttft_ms for result in results]),
        "generation_speed_p50_tokens_per_second": median(
            [result.tokens_per_second for result in results]
        ),
        "latency_p50_ms": median([result.total_latency_ms for result in results]),
        "results": [asdict(result) for result in results],
    }
    # Keep the artifact readable through the default Windows cp1252 console.
    print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
