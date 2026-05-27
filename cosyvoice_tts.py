#!/usr/bin/env python3
"""
Generate an MP3 file with Alibaba DashScope CosyVoice.

Usage:
  export DASHSCOPE_API_KEY="sk-..."
  python3 cosyvoice_tts.py --voice "your_voice_id" --text "要合成的文案"

You can also pass the API key with --api-key, but an environment variable is
safer because it avoids saving secrets in shell history.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import dashscope
from dashscope.audio.tts_v2 import AudioFormat, SpeechSynthesizer


DEFAULT_TEXT = "这是一段示例口播文案，可以替换成你自己的内容。"


def normalize_secret(value: str) -> str:
    return value.strip().strip("\"'“”‘’").strip()


def infer_model(voice: str, requested_model: str) -> str:
    model = requested_model.strip()
    if model and model.lower() != "auto":
        if model == "cosyvoice-v1" and voice.startswith("cosyvoice-"):
            return infer_model(voice, "auto")
        return model

    known_prefixes = (
        "cosyvoice-v3.5-plus",
        "cosyvoice-v3.5-flash",
        "cosyvoice-v3-plus",
        "cosyvoice-v3-flash",
        "cosyvoice-v2",
    )
    for prefix in known_prefixes:
        if voice.startswith(prefix):
            return prefix

    if voice.endswith("_v3"):
        return "cosyvoice-v3-flash"
    if voice.endswith("_v2"):
        return "cosyvoice-v2"
    return "cosyvoice-v3.5-plus"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Use DashScope CosyVoice to synthesize text into an MP3 file."
    )
    parser.add_argument(
        "--api-key",
        default=os.getenv("DASHSCOPE_API_KEY"),
        help="DashScope API key. Prefer setting DASHSCOPE_API_KEY instead.",
    )
    parser.add_argument(
        "--voice",
        default=os.getenv("DASHSCOPE_VOICE_ID"),
        help="CosyVoice voice id, or set DASHSCOPE_VOICE_ID.",
    )
    parser.add_argument(
        "--text",
        default=DEFAULT_TEXT,
        help="Text to synthesize.",
    )
    parser.add_argument(
        "--model",
        default="auto",
        help="DashScope TTS model name, or auto to infer it from voice id.",
    )
    parser.add_argument(
        "--output",
        default="cosyvoice_demo.mp3",
        help="Output MP3 path.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not args.api_key:
        print(
            "Missing API key. Set DASHSCOPE_API_KEY or pass --api-key.",
            file=sys.stderr,
        )
        return 2

    if not args.voice:
        print(
            "Missing voice id. Set DASHSCOPE_VOICE_ID or pass --voice.",
            file=sys.stderr,
        )
        return 2

    api_key = normalize_secret(args.api_key)
    os.environ["DASHSCOPE_API_KEY"] = api_key
    dashscope.api_key = api_key
    model = infer_model(args.voice, args.model)

    synthesizer = SpeechSynthesizer(
        model=model,
        voice=args.voice,
        format=AudioFormat.MP3_24000HZ_MONO_256KBPS,
    )
    audio_data = synthesizer.call(args.text)

    if not audio_data:
        print(
            f"Generation failed: {getattr(synthesizer, 'last_response', None)}. "
            f"Used model={model}, voice={args.voice}.",
            file=sys.stderr,
        )
        return 1

    output_path = Path(args.output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(audio_data)
    print(f"CosyVoice audio generated: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
