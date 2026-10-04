"""Compare Piper Alan's model defaults with two noise_w_scale overrides."""

from __future__ import annotations

import argparse
import json
import time
import wave
from datetime import datetime
from pathlib import Path
from typing import Any

from piper import PiperVoice, SynthesisConfig

VOICE_ROOT = Path.home() / ".local" / "alden" / "voice-evaluation"
DEFAULT_MODEL = VOICE_ROOT / "models" / "piper" / "en_GB-alan-medium.onnx"
DEFAULT_OUTPUT_ROOT = VOICE_ROOT / "outputs" / "piper" / "noise-w-scale"
DEFAULT_TEXT = "Good Night Sir. How May I help you in this wonderful night?"
VARIANTS: tuple[tuple[str, float | None], ...] = (
    ("default", None),
    ("noise-w-0.9", 0.9),
    ("noise-w-1.0", 1.0),
)


def synthesize_comparison(
    model_path: Path, output_dir: Path, text: str
) -> tuple[dict[str, float | bool], int, list[dict[str, Any]]]:
    """Load the voice once and render all variants, overriding only noise_w_scale."""
    if not model_path.is_file():
        raise FileNotFoundError(f"No se encuentra el modelo Piper: {model_path}")
    config_path = model_path.with_suffix(model_path.suffix + ".json")
    if not config_path.is_file():
        raise FileNotFoundError(f"No se encuentra la configuración de la voz: {config_path}")
    if not text.strip():
        raise ValueError("El texto no puede estar vacío.")

    load_started = time.perf_counter()
    voice = PiperVoice.load(model_path)
    initialization_ms = round((time.perf_counter() - load_started) * 1000)
    model_defaults: dict[str, float | bool] = {
        "noise_scale": voice.config.noise_scale,
        "length_scale": voice.config.length_scale,
        "noise_w_scale": voice.config.noise_w_scale,
        "volume": 1.0,
        "normalize_audio": True,
    }
    output_dir.mkdir(parents=True, exist_ok=False)
    results: list[dict[str, Any]] = []

    for variant_name, noise_w_scale in VARIANTS:
        output_path = output_dir / f"alan-{variant_name}.wav"
        synthesis_config = (
            None if noise_w_scale is None else SynthesisConfig(noise_w_scale=noise_w_scale)
        )
        started = time.perf_counter()
        with wave.open(str(output_path), "wb") as wav_file:
            voice.synthesize_wav(text, wav_file, syn_config=synthesis_config)
        synthesis_seconds = time.perf_counter() - started

        with wave.open(str(output_path), "rb") as wav_file:
            audio_seconds = wav_file.getnframes() / wav_file.getframerate()

        results.append(
            {
                "variant": variant_name,
                "noise_w_scale": (
                    noise_w_scale if noise_w_scale is not None else voice.config.noise_w_scale
                ),
                "audio_seconds": round(audio_seconds, 3),
                "synthesis_ms": round(synthesis_seconds * 1000),
                "real_time_factor": round(synthesis_seconds / audio_seconds, 3),
                "output": str(output_path),
            }
        )
    return model_defaults, initialization_ms, results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--text", default=DEFAULT_TEXT)
    args = parser.parse_args()

    run_dir = args.output_root / datetime.now().strftime("run-%Y%m%d-%H%M%S-%f")
    model_defaults, initialization_ms, results = synthesize_comparison(
        args.model, run_dir, args.text
    )
    print(
        json.dumps(
            {
                "voice": args.model.stem,
                "text": args.text,
                "model_defaults": model_defaults,
                "initialization_ms": initialization_ms,
                "results": results,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
