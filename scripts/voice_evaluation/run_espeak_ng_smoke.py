"""Generate one eSpeak NG sample and report synthesis timing metrics."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import time
import wave
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, help="Path to espeak-ng executable")
    parser.add_argument("--voice", default="en-gb-x-rp", help="eSpeak NG voice name")
    parser.add_argument("--speed", type=int, default=145, help="Words per minute")
    parser.add_argument("--pitch", type=int, default=35, help="Pitch, 0-99")
    parser.add_argument("--amplitude", type=int, default=160, help="Amplitude, 0-200")
    parser.add_argument("--text", required=True, help="Text to synthesize")
    parser.add_argument("--output", type=Path, required=True, help="Output WAV path")
    args = parser.parse_args()

    binary = args.binary
    if binary is None:
        discovered = shutil.which("espeak-ng")
        if discovered is None:
            raise SystemExit("espeak-ng was not found; pass --binary with its path")
        binary = Path(discovered)
    if not binary.is_file():
        raise SystemExit(f"eSpeak NG executable does not exist: {binary}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(binary),
        "-v",
        args.voice,
        "-s",
        str(args.speed),
        "-p",
        str(args.pitch),
        "-a",
        str(args.amplitude),
        "-w",
        str(args.output),
        args.text,
    ]
    start = time.perf_counter()
    subprocess.run(command, check=True, capture_output=True, text=True)
    finished = time.perf_counter()

    with wave.open(str(args.output), "rb") as wav_file:
        audio_seconds = wav_file.getnframes() / wav_file.getframerate()

    synthesis_seconds = finished - start
    print(
        json.dumps(
            {
                "runtime": "eSpeak NG",
                "voice": args.voice,
                "speed_wpm": args.speed,
                "pitch": args.pitch,
                "amplitude": args.amplitude,
                "audio_seconds": round(audio_seconds, 3),
                "synthesis_ms_including_process_start": round(synthesis_seconds * 1000),
                "real_time_factor": round(synthesis_seconds / audio_seconds, 3),
                "output": str(args.output),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
