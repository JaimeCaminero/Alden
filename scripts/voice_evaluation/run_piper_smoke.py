"""Generate one local Piper TTS smoke sample and report timing metrics."""

from __future__ import annotations

import argparse
import json
import tempfile
import time
import wave
from pathlib import Path

from piper import PiperVoice


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True, help="Path to Piper ONNX voice")
    parser.add_argument("--text", required=True, help="Text to synthesize")
    parser.add_argument("--output", type=Path, help="Optional WAV output path")
    args = parser.parse_args()

    start = time.perf_counter()
    voice = PiperVoice.load(args.model)
    initialized = time.perf_counter()

    output_path = args.output
    if output_path is None:
        output_path = Path(tempfile.gettempdir()) / "alden-piper-smoke.wav"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    synthesis_started = time.perf_counter()
    with wave.open(str(output_path), "wb") as wav_file:
        voice.synthesize_wav(args.text, wav_file)
    finished = time.perf_counter()

    with wave.open(str(output_path), "rb") as wav_file:
        audio_seconds = wav_file.getnframes() / wav_file.getframerate()

    synthesis_seconds = finished - synthesis_started
    print(
        json.dumps(
            {
                "voice": args.model.stem,
                "audio_seconds": round(audio_seconds, 3),
                "initialization_ms": round((initialized - start) * 1000),
                "synthesis_ms": round(synthesis_seconds * 1000),
                "real_time_factor": round(synthesis_seconds / audio_seconds, 3),
                "output": str(output_path),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
