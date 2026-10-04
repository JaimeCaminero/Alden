"""Benchmark one local CPU MeloTTS British-English sample."""

from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

import soundfile as sf
import torch
from huggingface_hub import hf_hub_download

MODEL_REPOSITORY = "myshell-ai/MeloTTS-English"
MODEL_REVISION = "bb4fb7346d566d277ba8c8c7dbfdf6786139b8ef"
DEFAULT_TEXT = (
    "Good evening. I am ALDEN, your local assistant. I can help organise your "
    "day and answer questions. Shall we begin?"
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Output WAV path")
    parser.add_argument("--text", default=DEFAULT_TEXT, help="Text to synthesize")
    parser.add_argument("--runs", type=int, default=3, help="Measured synthesis runs")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least 1")

    from melo.api import TTS

    download_started = time.perf_counter()
    config_path = hf_hub_download(
        repo_id=MODEL_REPOSITORY,
        filename="config.json",
        revision=MODEL_REVISION,
    )
    checkpoint_path = hf_hub_download(
        repo_id=MODEL_REPOSITORY,
        filename="checkpoint.pth",
        revision=MODEL_REVISION,
    )
    asset_download_ms = round((time.perf_counter() - download_started) * 1000)

    load_started = time.perf_counter()
    model = TTS(
        language="EN",
        device="cpu",
        config_path=config_path,
        ckpt_path=checkpoint_path,
    )
    model_load_ms = round((time.perf_counter() - load_started) * 1000)

    speaker_ids = model.hps.data.spk2id
    if "EN-BR" not in speaker_ids:
        raise RuntimeError(f"MeloTTS checkpoint has no EN-BR speaker: {speaker_ids}")
    speaker_id = speaker_ids["EN-BR"]

    warmup_started = time.perf_counter()
    model.tts_to_file(
        "This is a brief voice warm-up.",
        speaker_id,
        output_path=None,
        quiet=True,
    )
    warmup_ms = round((time.perf_counter() - warmup_started) * 1000)

    durations_ms: list[float] = []
    final_audio = None
    for _ in range(args.runs):
        started = time.perf_counter()
        final_audio = model.tts_to_file(
            args.text,
            speaker_id,
            output_path=None,
            quiet=True,
        )
        durations_ms.append((time.perf_counter() - started) * 1000)

    if final_audio is None:
        raise RuntimeError("MeloTTS did not return audio")
    sample_rate = model.hps.data.sampling_rate
    audio_seconds = len(final_audio) / sample_rate
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(args.output), final_audio, sample_rate)

    median_ms = statistics.median(durations_ms)
    print(
        json.dumps(
            {
                "runtime": "MeloTTS",
                "runtime_revision": "209145371cff8fc3bd60d7be902ea69cbdb7965a",
                "model_repository": MODEL_REPOSITORY,
                "model_revision": MODEL_REVISION,
                "speaker": "EN-BR",
                "device": "cpu",
                "torch_version": torch.__version__,
                "asset_download_ms": asset_download_ms,
                "model_load_ms": model_load_ms,
                "first_inference_warmup_ms": warmup_ms,
                "measured_runs_ms": [round(duration) for duration in durations_ms],
                "median_synthesis_ms": round(median_ms),
                "audio_seconds": round(audio_seconds, 3),
                "real_time_factor_median": round(median_ms / (audio_seconds * 1000), 3),
                "sample_rate": sample_rate,
                "output": str(args.output),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
