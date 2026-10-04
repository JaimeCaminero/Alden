"""Generate one Parler-TTS voice-design sample and report timing metrics."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import soundfile as sf
import torch
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-path", type=Path, required=True)
    parser.add_argument(
        "--voice-tokenizer-path",
        type=Path,
        help="Optional local text-encoder tokenizer path for offline use",
    )
    parser.add_argument("--description", required=True, help="Natural-language voice design")
    parser.add_argument("--text", required=True, help="Text to synthesize")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA was requested, but PyTorch cannot access a CUDA device")
    if not args.model_path.is_dir():
        parser.error(f"Model directory does not exist: {args.model_path}")

    dtype = torch.float16 if args.device == "cuda" else torch.float32
    torch.manual_seed(args.seed)
    if args.device == "cuda":
        torch.cuda.manual_seed_all(args.seed)

    started = time.perf_counter()
    model = ParlerTTSForConditionalGeneration.from_pretrained(
        args.model_path,
        torch_dtype=dtype,
    ).to(args.device)
    voice_tokenizer_path = (
        args.voice_tokenizer_path or model.config.text_encoder._name_or_path
    )
    voice_tokenizer = AutoTokenizer.from_pretrained(voice_tokenizer_path)
    text_tokenizer = AutoTokenizer.from_pretrained(args.model_path)
    loaded = time.perf_counter()

    voice_tokens = voice_tokenizer(args.description, return_tensors="pt")
    text_tokens = text_tokenizer(args.text, return_tensors="pt")
    voice_ids = voice_tokens.input_ids.to(args.device)
    voice_mask = voice_tokens.attention_mask.to(args.device)
    text_ids = text_tokens.input_ids.to(args.device)
    text_mask = text_tokens.attention_mask.to(args.device)

    synthesis_started = time.perf_counter()
    with torch.inference_mode():
        generated = model.generate(
            input_ids=voice_ids,
            attention_mask=voice_mask,
            prompt_input_ids=text_ids,
            prompt_attention_mask=text_mask,
        )
    finished = time.perf_counter()

    audio = generated.detach().cpu().numpy().squeeze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(args.output, audio, model.config.sampling_rate)
    audio_seconds = len(audio) / model.config.sampling_rate
    synthesis_seconds = finished - synthesis_started

    print(
        json.dumps(
            {
                "model": str(args.model_path),
                "description": args.description,
                "device": args.device,
                "dtype": str(dtype),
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
