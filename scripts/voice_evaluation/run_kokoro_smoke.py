"""Run one reproducible local Kokoro synthesis for Milestone 2 evaluation."""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--language", default="b", help="Kokoro language code, e.g. b or e")
    parser.add_argument("--voice", default="bm_fable")
    parser.add_argument(
        "--text", default="Good evening. I am ALDEN, your local assistant."
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    started_at = time.perf_counter()
    pipeline = KPipeline(lang_code=args.language, repo_id="hexgrad/Kokoro-82M")
    initialized_at = time.perf_counter()
    parts = list(pipeline(args.text, voice=args.voice))
    audio = np.concatenate([part[2] for part in parts])
    completed_at = time.perf_counter()

    sample_rate = 24_000
    audio_seconds = len(audio) / sample_rate
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        sf.write(args.output, audio, sample_rate)

    print(
        json.dumps(
            {
                "language": args.language,
                "voice": args.voice,
                "segments": len(parts),
                "audio_seconds": round(audio_seconds, 3),
                "initialization_ms": round((initialized_at - started_at) * 1000),
                "synthesis_ms": round((completed_at - initialized_at) * 1000),
                "real_time_factor": round((completed_at - initialized_at) / audio_seconds, 3),
                "output": str(args.output) if args.output else None,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
