"""Transcribe one local audio sample and report Faster-Whisper timing."""

from __future__ import annotations

import argparse
import json
import math
import statistics
import time
from pathlib import Path

import soundfile as sf
from faster_whisper import WhisperModel


def percentile(values: list[float], fraction: float) -> float:
    """Return a linearly interpolated percentile from a non-empty sample."""

    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def transcribe_once(model: WhisperModel, audio_path: Path, language: str) -> tuple[str, str]:
    """Transcribe one file fully, consuming the lazy segment iterator."""

    segments, info = model.transcribe(
        str(audio_path),
        language=language,
        vad_filter=True,
    )
    return "".join(segment.text for segment in segments).strip(), info.language


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="large-v3-turbo")
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--language", default="es")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--compute-type", default="int8")
    parser.add_argument("--cpu-threads", type=int, default=8)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--download-root", type=Path, required=True)
    args = parser.parse_args()

    started = time.perf_counter()
    model = WhisperModel(
        args.model,
        device=args.device,
        compute_type=args.compute_type,
        cpu_threads=args.cpu_threads,
        download_root=str(args.download_root),
    )
    loaded = time.perf_counter()

    audio_seconds = sf.info(args.audio).duration
    warmup_started = time.perf_counter()
    transcribe_once(model, args.audio, args.language)
    warmup_ms = (time.perf_counter() - warmup_started) * 1000

    durations_ms: list[float] = []
    recognized_text = ""
    detected_language = args.language
    for _ in range(args.repeats):
        transcription_started = time.perf_counter()
        recognized_text, detected_language = transcribe_once(
            model, args.audio, args.language
        )
        durations_ms.append((time.perf_counter() - transcription_started) * 1000)

    median_ms = statistics.median(durations_ms)
    p95_ms = percentile(durations_ms, 0.95)

    print(
        json.dumps(
            {
                "model": args.model,
                "language": detected_language,
                "audio_seconds": round(audio_seconds, 3),
                "initialization_ms": round((loaded - started) * 1000),
                "warmup_ms": round(warmup_ms),
                "repeats": len(durations_ms),
                "transcription_ms_p50": round(median_ms),
                "transcription_ms_p95": round(p95_ms),
                "real_time_factor_p50": round(median_ms / 1000 / audio_seconds, 3),
                "text": recognized_text,
                "audio": str(args.audio),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
