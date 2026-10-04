"""Generate one local Qwen3-TTS custom-voice sample and report timing."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice")
    parser.add_argument("--language", default="Spanish")
    parser.add_argument("--speaker", default="Ryan")
    parser.add_argument("--instruction", required=True)
    parser.add_argument("--text", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    started = time.perf_counter()
    model = Qwen3TTSModel.from_pretrained(
        args.model,
        device_map="cpu",
        dtype=torch.float32,
        attn_implementation="eager",
    )
    loaded = time.perf_counter()

    synthesis_started = time.perf_counter()
    waveforms, sample_rate = model.generate_custom_voice(
        text=args.text,
        language=args.language,
        speaker=args.speaker,
        instruct=args.instruction,
    )
    finished = time.perf_counter()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(args.output, waveforms[0], sample_rate)
    audio_seconds = len(waveforms[0]) / sample_rate
    synthesis_seconds = finished - synthesis_started

    print(
        json.dumps(
            {
                "model": args.model,
                "language": args.language,
                "speaker": args.speaker,
                "audio_seconds": round(audio_seconds, 3),
                "initialization_ms": round((loaded - started) * 1000),
                "synthesis_ms": round(synthesis_seconds * 1000),
                "real_time_factor": round(synthesis_seconds / audio_seconds, 3),
                "output": str(args.output),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
