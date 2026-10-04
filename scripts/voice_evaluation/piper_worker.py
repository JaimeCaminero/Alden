"""Persistent subprocess that loads Piper once and synthesizes JSONL requests."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import wave
from pathlib import Path
from typing import Any

from piper import PiperVoice

REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")


def send(message: dict[str, Any]) -> None:
    print(json.dumps(message, ensure_ascii=False), flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    try:
        voice = PiperVoice.load(args.model)
    except Exception as error:
        send({"event": "error", "detail": f"No se pudo cargar la voz Piper: {error}"})
        return 1
    send({"event": "ready"})

    for raw_line in sys.stdin:
        try:
            request = json.loads(raw_line)
        except json.JSONDecodeError:
            send({"event": "error", "detail": "Solicitud JSON no válida."})
            continue
        if not isinstance(request, dict):
            send({"event": "error", "detail": "La solicitud debe ser un objeto JSON."})
            continue
        if request.get("event") == "shutdown":
            break

        request_id = request.get("request_id")
        text = request.get("text")
        if not isinstance(request_id, str) or REQUEST_ID.fullmatch(request_id) is None:
            send({"event": "error", "detail": "Identificador de petición no válido."})
            continue
        if not isinstance(text, str) or not text.strip() or len(text) > 16_000:
            send(
                {
                    "event": "error",
                    "detail": "Texto vacío o por encima del límite de 16000 caracteres.",
                }
            )
            continue

        output_path = args.output_dir / f"{request_id}.wav"
        started = time.perf_counter()
        try:
            with wave.open(str(output_path), "wb") as wav_file:
                voice.synthesize_wav(text, wav_file)
            synthesis_ms = round((time.perf_counter() - started) * 1000)
            with wave.open(str(output_path), "rb") as wav_file:
                audio_seconds = wav_file.getnframes() / wav_file.getframerate()
        except Exception as error:
            send({"event": "error", "detail": f"Error al sintetizar audio: {error}"})
            continue
        send(
            {
                "event": "synthesized",
                "request_id": request_id,
                "path": str(output_path),
                "audio_seconds": round(audio_seconds, 3),
                "synthesis_ms": synthesis_ms,
            }
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
