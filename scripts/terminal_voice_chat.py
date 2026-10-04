"""Chat with the local ALDEN API from a terminal and speak replies with Piper."""

from __future__ import annotations

import argparse
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Iterable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

DEFAULT_VOICE_ROOT = Path.home() / ".local" / "alden" / "voice-evaluation"
DEFAULT_API_BASE_URL = os.getenv("ALDEN_API_BASE_URL", "http://127.0.0.1:8000")
DEFAULT_PIPER_PYTHON = Path(
    os.getenv(
        "ALDEN_PIPER_PYTHON",
        str(
            DEFAULT_VOICE_ROOT
            / "venvs"
            / "piper"
            / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        ),
    )
)
DEFAULT_VOICE_MODEL = Path(
    os.getenv(
        "ALDEN_TTS_MODEL",
        str(DEFAULT_VOICE_ROOT / "models" / "piper" / "en_GB-alan-medium.onnx"),
    )
)
DEFAULT_OUTPUT_ROOT = Path(
    os.getenv("ALDEN_TTS_OUTPUT_DIR", str(DEFAULT_VOICE_ROOT / "outputs" / "terminal-chat"))
)
PIPER_WORKER = Path(__file__).resolve().parent / "voice_evaluation" / "piper_worker.py"


def parse_sse_events(lines: Iterable[str]) -> Iterator[tuple[str, dict[str, Any]]]:
    """Yield event names and JSON payloads from an SSE line stream."""
    event_name = "message"
    data_lines: list[str] = []

    def dispatch() -> tuple[str, dict[str, Any]] | None:
        nonlocal event_name, data_lines
        if not data_lines:
            event_name = "message"
            return None
        try:
            payload = json.loads("\n".join(data_lines))
        except json.JSONDecodeError as error:
            raise ValueError("ALDEN devolvió un evento SSE con JSON no válido.") from error
        event = (event_name, payload if isinstance(payload, dict) else {"value": payload})
        event_name = "message"
        data_lines = []
        return event

    for raw_line in lines:
        line = raw_line.rstrip("\r")
        if not line:
            item = dispatch()
            if item is not None:
                yield item
        elif line.startswith(":"):
            continue
        elif line.startswith("event:"):
            event_name = line[6:].strip()
        elif line.startswith("data:"):
            data_lines.append(line[5:].lstrip())

    item = dispatch()
    if item is not None:
        yield item


def api_error_detail(response: httpx.Response) -> str:
    """Extract a useful message from an HTTP problem response."""
    response.read()
    try:
        body = response.json()
    except ValueError:
        return f"La API respondió HTTP {response.status_code}: {response.text[:500]}"
    if isinstance(body, dict):
        title = body.get("title")
        detail = body.get("detail")
        if title and detail:
            return f"{title}: {detail}"
        if detail:
            return str(detail)
    return f"La API respondió HTTP {response.status_code}."


class PiperWorker:
    """Keep a separate Piper environment and loaded voice alive for the session."""

    def __init__(
        self,
        python: Path,
        model: Path,
        output_dir: Path,
        startup_timeout: float = 45.0,
        request_timeout: float = 120.0,
    ) -> None:
        if not python.is_file():
            raise FileNotFoundError(f"No encuentro el Python del entorno Piper: {python}")
        if not model.is_file() or not model.with_suffix(model.suffix + ".json").is_file():
            raise FileNotFoundError(
                f"No encuentro el modelo Piper y su configuración .json: {model}"
            )
        if not PIPER_WORKER.is_file():
            raise FileNotFoundError(f"No encuentro el worker de Piper: {PIPER_WORKER}")

        output_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir = output_dir
        self.request_timeout = request_timeout
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        self.process = subprocess.Popen(
            [
                str(python),
                str(PIPER_WORKER),
                "--model",
                str(model),
                "--output-dir",
                str(output_dir),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=None,
            text=True,
            encoding="utf-8",
            bufsize=1,
            creationflags=creationflags,
        )
        self.messages: queue.Queue[str | None] = queue.Queue()
        self.reader = threading.Thread(target=self._read_stdout, daemon=True)
        self.reader.start()
        try:
            ready = self._read_message(startup_timeout)
            if ready.get("event") != "ready":
                raise RuntimeError(str(ready.get("detail", "El worker Piper no pudo iniciarse.")))
        except Exception:
            self.close()
            raise

    def _read_stdout(self) -> None:
        assert self.process.stdout is not None
        for line in self.process.stdout:
            self.messages.put(line)
        self.messages.put(None)

    def _read_message(self, timeout: float) -> dict[str, Any]:
        try:
            line = self.messages.get(timeout=timeout)
        except queue.Empty as error:
            raise TimeoutError("Piper tardó demasiado en cargar la voz Alan.") from error
        if line is None:
            raise RuntimeError(
                "El proceso Piper terminó inesperadamente. Comprueba que el entorno aislado "
                "tiene instalado piper-tts."
            )
        try:
            message = json.loads(line)
        except json.JSONDecodeError as error:
            raise RuntimeError("El worker Piper devolvió una respuesta no válida.") from error
        if not isinstance(message, dict):
            raise RuntimeError("El worker Piper devolvió una respuesta no válida.")
        return message

    def synthesize(self, request_id: str, text: str) -> dict[str, Any]:
        if self.process.poll() is not None or self.process.stdin is None:
            raise RuntimeError("El proceso Piper ya no está disponible.")
        request = json.dumps({"request_id": request_id, "text": text}, ensure_ascii=False)
        try:
            self.process.stdin.write(request + "\n")
            self.process.stdin.flush()
        except OSError as error:
            raise RuntimeError("No se pudo enviar el texto al proceso Piper.") from error
        result = self._read_message(self.request_timeout)
        if result.get("event") == "error":
            raise RuntimeError(str(result.get("detail", "Error de síntesis Piper.")))
        if result.get("event") != "synthesized":
            raise RuntimeError("El worker Piper devolvió un evento inesperado.")
        return result

    def close(self) -> None:
        if self.process.poll() is None:
            try:
                if self.process.stdin is not None:
                    self.process.stdin.write('{"event":"shutdown"}\n')
                    self.process.stdin.flush()
                    self.process.wait(timeout=5)
            except OSError, subprocess.TimeoutExpired:
                self.process.terminate()
                try:
                    self.process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
        if self.process.stdin is not None:
            self.process.stdin.close()
        if self.process.stdout is not None:
            self.reader.join(timeout=1)
            self.process.stdout.close()


def create_conversation(client: httpx.Client, title: str | None) -> str:
    response = client.post("/api/v1/conversations", json={"title": title})
    if not response.is_success:
        raise RuntimeError(api_error_detail(response))
    try:
        conversation_id = response.json()["id"]
    except (ValueError, KeyError, TypeError) as error:
        raise RuntimeError("La API no devolvió el identificador de la conversación.") from error
    return str(conversation_id)


def stream_reply(
    client: httpx.Client, conversation_id: str, prompt: str
) -> tuple[str, dict[str, Any]]:
    """Stream a reply to the terminal and return its full text and metrics."""
    with client.stream(
        "POST",
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": prompt},
    ) as response:
        if not response.is_success:
            raise RuntimeError(api_error_detail(response))
        if "text/event-stream" not in response.headers.get("content-type", ""):
            raise RuntimeError("La API no devolvió una respuesta SSE como se esperaba.")
        print("ALDEN> ", end="", flush=True)
        chunks: list[str] = []
        completed: dict[str, Any] = {}
        for event_name, payload in parse_sse_events(response.iter_lines()):
            if event_name == "response.delta":
                text = payload.get("text", "")
                if isinstance(text, str):
                    print(text, end="", flush=True)
                    chunks.append(text)
            elif event_name == "response.completed":
                completed = payload
            elif event_name == "response.error":
                detail = payload.get("detail", payload.get("title", "Error al generar respuesta."))
                print()
                raise RuntimeError(str(detail))
        print()
    if not completed:
        raise RuntimeError("La conexión terminó antes de que ALDEN completara la respuesta.")
    return "".join(chunks), completed


def play_wav(path: Path) -> bool:
    """Play a WAV with the host's standard player; return False if unavailable."""
    if os.name == "nt":
        import winsound

        winsound.PlaySound(str(path), winsound.SND_FILENAME)
        return True
    player = "afplay" if sys.platform == "darwin" else "aplay"
    if not shutil.which(player):
        return False
    subprocess.run([player, str(path)], check=True)
    return True


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-base-url", default=DEFAULT_API_BASE_URL)
    parser.add_argument("--piper-python", type=Path, default=DEFAULT_PIPER_PYTHON)
    parser.add_argument("--voice-model", type=Path, default=DEFAULT_VOICE_MODEL)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--timeout-seconds", type=float, default=180.0)
    parser.add_argument("--title", default="Prueba por terminal")
    parser.add_argument(
        "--no-audio", action="store_true", help="No sintetizar ni reproducir audio."
    )
    parser.add_argument("--no-play", action="store_true", help="Generar WAV, pero no reproducirlo.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.timeout_seconds <= 0:
        print("--timeout-seconds debe ser mayor que cero.", file=sys.stderr)
        return 2

    output_dir = args.output_dir / datetime.now().strftime("session-%Y%m%d-%H%M%S-%f")
    timeout = httpx.Timeout(args.timeout_seconds, connect=5.0)
    worker: PiperWorker | None = None

    try:
        with httpx.Client(base_url=args.api_base_url.rstrip("/"), timeout=timeout) as client:
            health = client.get("/health/ready")
            if not health.is_success:
                raise RuntimeError(api_error_detail(health))
            if not args.no_audio:
                print("Cargando Piper Alan una vez para esta sesión…", flush=True)
                worker = PiperWorker(args.piper_python, args.voice_model, output_dir)
                print("Voz lista. WAV de la sesión:", output_dir)
            conversation_id = create_conversation(client, args.title)
            print(f"Conectado a ALDEN. Conversación: {conversation_id}")
            print("Escribe «salir» para terminar. Ctrl+C también cierra la sesión.")

            turn = 0
            while True:
                try:
                    prompt = input("Tú> ").strip()
                except EOFError:
                    print()
                    break
                if prompt.lower() in {"salir", "exit", "quit"}:
                    break
                if not prompt:
                    continue

                turn += 1
                started = time.perf_counter()
                answer, metrics = stream_reply(client, conversation_id, prompt)
                if worker is not None and answer.strip():
                    request_id = f"turn-{turn:04d}"
                    try:
                        result = worker.synthesize(request_id, answer)
                    except Exception as error:
                        print(f"[TTS no disponible: {error}]")
                        continue
                    print(
                        "[Audio Alan: "
                        f"{result['audio_seconds']:.1f} s; síntesis "
                        f"{result['synthesis_ms']} ms; {result['path']}]"
                    )
                    if not args.no_play:
                        try:
                            if not play_wav(Path(result["path"])):
                                print(
                                    "[No hay reproductor WAV compatible; el archivo se conserva.]"
                                )
                        except (OSError, subprocess.CalledProcessError) as error:
                            print(f"[No se pudo reproducir el WAV: {error}]")
                api_latency = metrics.get("total_latency_ms")
                elapsed_ms = round((time.perf_counter() - started) * 1000)
                if api_latency is not None:
                    print(f"[Qwen/API: {api_latency} ms; turno completo: {elapsed_ms} ms]")
    except (httpx.HTTPError, OSError, RuntimeError, TimeoutError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        print(
            "Comprueba que PostgreSQL, la API de ALDEN y llama-server estén activos.",
            file=sys.stderr,
        )
        return 1
    except KeyboardInterrupt:
        print("\nSesión terminada.")
    finally:
        if worker is not None:
            worker.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
