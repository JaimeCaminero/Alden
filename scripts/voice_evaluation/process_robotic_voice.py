"""Apply a light synthetic/metallic post-process to an existing PCM WAV."""

from __future__ import annotations

import argparse
import json
import math
import time
import wave
from pathlib import Path

import numpy as np

PROFILES = {
    "subtle": {
        "center_hz": 2100.0,
        "gain_db": 1.2,
        "q": 0.8,
        "mod_hz": 38.0,
        "depth": 0.035,
        "ring_hz": 0.0,
        "ring_mix": 0.0,
        "echo_ms": 0.0,
        "echo_mix": 0.0,
    },
    "metallic": {
        "center_hz": 2500.0,
        "gain_db": 2.0,
        "q": 0.9,
        "mod_hz": 52.0,
        "depth": 0.07,
        "ring_hz": 0.0,
        "ring_mix": 0.0,
        "echo_ms": 17.0,
        "echo_mix": 0.025,
    },
    "metallic-strong": {
        "center_hz": 2850.0,
        "gain_db": 2.8,
        "q": 1.15,
        "mod_hz": 54.0,
        "depth": 0.10,
        "ring_hz": 68.0,
        "ring_mix": 0.16,
        "echo_ms": 15.0,
        "echo_mix": 0.06,
    },
}


def apply_presence_eq(
    samples: np.ndarray, sample_rate: int, profile: dict[str, float]
) -> np.ndarray:
    """Apply one RBJ peaking-EQ biquad without adding audio dependencies."""
    center_hz = profile["center_hz"]
    amplitude = 10 ** (profile["gain_db"] / 40)
    omega = 2 * math.pi * center_hz / sample_rate
    alpha = math.sin(omega) / (2 * profile["q"])
    cosine = math.cos(omega)

    b0 = (1 + alpha * amplitude) / (1 + alpha / amplitude)
    b1 = (-2 * cosine) / (1 + alpha / amplitude)
    b2 = (1 - alpha * amplitude) / (1 + alpha / amplitude)
    a1 = (-2 * cosine) / (1 + alpha / amplitude)
    a2 = (1 - alpha / amplitude) / (1 + alpha / amplitude)

    filtered = np.empty_like(samples)
    x1 = x2 = y1 = y2 = 0.0
    for index, x0 in enumerate(samples):
        y0 = b0 * x0 + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        filtered[index] = y0
        x2, x1 = x1, x0
        y2, y1 = y1, y0
    return filtered


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Source PCM WAV")
    parser.add_argument("--output", type=Path, required=True, help="Processed WAV path")
    parser.add_argument("--profile", choices=PROFILES, required=True)
    args = parser.parse_args()

    started = time.perf_counter()
    with wave.open(str(args.input), "rb") as input_wav:
        params = input_wav.getparams()
        if params.sampwidth != 2 or params.comptype != "NONE":
            raise SystemExit("Input must be uncompressed 16-bit PCM WAV")
        if params.nframes == 0:
            raise SystemExit("Input WAV has no frames")
        samples = np.frombuffer(input_wav.readframes(params.nframes), dtype="<i2")

    profile = PROFILES[args.profile]
    channels = params.nchannels
    samples = samples.astype(np.float64).reshape(-1, channels) / 32768.0
    processed = np.column_stack(
        [
            apply_presence_eq(samples[:, channel], params.framerate, profile)
            for channel in range(channels)
        ]
    )

    frame_count = len(processed)
    time_axis = np.arange(frame_count, dtype=np.float64) / params.framerate
    modulation = 1.0 + profile["depth"] * np.sin(2 * math.pi * profile["mod_hz"] * time_axis)
    processed *= modulation[:, None]

    ring_mix = profile["ring_mix"]
    if ring_mix:
        carrier = np.sin(2 * math.pi * profile["ring_hz"] * time_axis)
        ring_modulated = processed * carrier[:, None]
        processed = (1.0 - ring_mix) * processed + ring_mix * ring_modulated

    echo_frames = round(profile["echo_ms"] * params.framerate / 1000)
    if echo_frames and profile["echo_mix"]:
        reflected = np.zeros_like(processed)
        reflected[echo_frames:] = processed[:-echo_frames]
        processed = (1.0 - profile["echo_mix"]) * processed + profile["echo_mix"] * reflected

    peak = float(np.max(np.abs(processed)))
    if peak > 0.999:
        processed *= 0.999 / peak
    pcm = np.round(np.clip(processed, -1.0, 0.999969) * 32768).astype("<i2")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(args.output), "wb") as output_wav:
        output_wav.setparams(params)
        output_wav.writeframes(pcm.tobytes())

    elapsed = time.perf_counter() - started
    print(
        json.dumps(
            {
                "profile": args.profile,
                "audio_seconds": round(frame_count / params.framerate, 3),
                "processing_ms": round(elapsed * 1000),
                "real_time_factor": round(elapsed / (frame_count / params.framerate), 3),
                "output": str(args.output),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
