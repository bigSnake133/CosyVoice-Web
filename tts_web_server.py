#!/usr/bin/env python3
"""
Local web server for the CosyVoice TTS page.

Run:
  cd CosyVoice-Web
  python3 tts_web_server.py

Then open:
  http://127.0.0.1:8765
"""

from __future__ import annotations

import json
import os
import re
import zipfile
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import dashscope
from dashscope.audio.tts_v2 import AudioFormat, SpeechSynthesizer


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765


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


def normalize_secret(value: str) -> str:
    return value.strip().strip("\"'“”‘’").strip()


def clamp_int(value: Any, minimum: int, maximum: int, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, parsed))


def clamp_float(value: Any, minimum: float, maximum: float, default: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, parsed))


def parse_audio_controls(payload: dict[str, Any]) -> dict[str, float | int]:
    return {
        "volume": clamp_int(payload.get("volume"), 0, 100, 70),
        "speech_rate": clamp_float(payload.get("speechRate"), 0.5, 2.0, 1.0),
        "pitch_rate": clamp_float(payload.get("pitchRate"), 0.5, 2.0, 1.0),
    }


def mask_secret(value: str) -> str:
    if len(value) <= 10:
        return f"{value[:2]}***"
    return f"{value[:6]}...{value[-4:]}"


def format_generation_error(response: Any, model: str, voice: str, api_key: str) -> str:
    raw = response
    try:
        parsed = json.loads(response) if isinstance(response, str) else response
    except json.JSONDecodeError:
        parsed = None

    if isinstance(parsed, dict) and str(parsed.get("code")) == "401":
        return (
            "生成失败：API Key 鉴权失败。"
            f"当前传入 Key={mask_secret(api_key)}，长度={len(api_key)}。"
            "请确认它是阿里云百炼 Model Studio 的 DashScope API Key，"
            "不是 AccessKey ID/Secret，也不是旧的测试 Key。"
            f"本次使用 model={model}，voice={voice}。原始返回：{json.dumps(parsed, ensure_ascii=False)}"
        )

    return f"生成失败：{raw}。本次使用 model={model}，voice={voice}。"


def safe_filename(name: str) -> str:
    cleaned = re.sub(r"[/\\]+", "_", name.strip())
    cleaned = re.sub(r"[^\w.\-\u4e00-\u9fff]+", "_", cleaned)
    stem, dot, suffix = cleaned.rpartition(".")
    if dot and suffix.lower() == "mp3":
        cleaned = f"{stem.strip('._')}.mp3"
    else:
        cleaned = cleaned.strip("._")
    if not cleaned:
        cleaned = "cosyvoice_output"
    if not cleaned.lower().endswith(".mp3"):
        cleaned += ".mp3"
    return cleaned


def prepare_batch_items(raw_items: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_items, list):
        raise ValueError("批量任务必须是数组。")

    items: list[dict[str, Any]] = []
    used_names: set[str] = set()
    for index, raw_item in enumerate(raw_items):
        if not isinstance(raw_item, dict):
            continue

        text = str(raw_item.get("text") or "").strip()
        if not text:
            continue

        raw_name = str(raw_item.get("outputName") or "").strip()
        output_name = safe_filename(raw_name or f"cosyvoice_{index + 1:03d}.mp3")
        stem = output_name[:-4] if output_name.lower().endswith(".mp3") else output_name
        dedupe_index = 2
        while output_name in used_names:
            output_name = f"{stem}_{dedupe_index}.mp3"
            dedupe_index += 1
        used_names.add(output_name)

        items.append({"index": index, "outputName": output_name, "text": text})

    if not items:
        raise ValueError("请至少填写一条需要合成的文案。")
    return items


def prepare_download_files(
    raw_files: Any,
    output_dir: Path = OUTPUT_DIR,
) -> list[tuple[str, Path]]:
    if not isinstance(raw_files, list):
        raise ValueError("批量下载文件必须是数组。")

    base_dir = output_dir.resolve()
    files: list[tuple[str, Path]] = []
    used_names: set[str] = set()
    for raw_name in raw_files:
        file_name = safe_filename(str(raw_name or ""))
        if file_name in used_names:
            continue
        used_names.add(file_name)

        candidate = (output_dir / file_name).resolve()
        if not str(candidate).startswith(str(base_dir)) or not candidate.is_file():
            continue
        files.append((file_name, candidate))

    if not files:
        raise ValueError("没有找到可批量下载的音频，请先生成成功后再下载。")
    return files


def delete_output_files(
    raw_files: Any,
    output_dir: Path = OUTPUT_DIR,
) -> list[dict[str, str]]:
    try:
        files = prepare_download_files(raw_files, output_dir)
    except ValueError as exc:
        raise ValueError("没有找到可删除的本地音频文件，请确认文件仍在 outputs 目录下。") from exc
    deleted = []
    for file_name, path in files:
        path.unlink()
        deleted.append({"fileName": file_name, "absolutePath": str(path)})
    return deleted


def synthesize_audio(
    api_key: str,
    voice: str,
    requested_model: str,
    text: str,
    audio_controls: dict[str, float | int],
) -> tuple[bytes, str]:
    model = infer_model(voice, requested_model)
    os.environ["DASHSCOPE_API_KEY"] = api_key
    dashscope.api_key = api_key
    synthesizer = SpeechSynthesizer(
        model=model,
        voice=voice,
        format=AudioFormat.MP3_24000HZ_MONO_256KBPS,
        volume=audio_controls["volume"],
        speech_rate=audio_controls["speech_rate"],
        pitch_rate=audio_controls["pitch_rate"],
    )
    audio_data = synthesizer.call(text)
    if not audio_data:
        response = getattr(synthesizer, "last_response", None)
        raise RuntimeError(format_generation_error(response, model, voice, api_key))
    return audio_data, model


class TTSHandler(SimpleHTTPRequestHandler):
    server_version = "CosyVoiceLocalServer/1.0"

    def translate_path(self, path: str) -> str:
        path = unquote(path.split("?", 1)[0].split("#", 1)[0])
        if path == "/" or path == "/index.html":
            return str(BASE_DIR / "index.html")
        if path.startswith("/outputs/"):
            candidate = (BASE_DIR / path.lstrip("/")).resolve()
            if str(candidate).startswith(str(OUTPUT_DIR.resolve())):
                return str(candidate)
        return str(BASE_DIR / "__not_found__")

    def do_POST(self) -> None:
        if self.path not in (
            "/api/synthesize",
            "/api/synthesize-batch",
            "/api/download-batch",
            "/api/delete-files",
        ):
            self.send_error(HTTPStatus.NOT_FOUND, "Unknown endpoint")
            return

        try:
            payload = self.read_json()
            if self.path == "/api/delete-files":
                deleted = delete_output_files(payload.get("files"))
                self.write_json({"ok": True, "deleted": deleted})
                return
            if self.path == "/api/download-batch":
                files = prepare_download_files(payload.get("files"))
                self.write_zip(files)
                return
            if self.path == "/api/synthesize-batch":
                response = self.synthesize_batch(payload)
            else:
                response = self.synthesize(payload)
            self.write_json(response)
        except ValueError as exc:
            self.write_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            self.write_json({"ok": False, "error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            raise ValueError("Request body is empty.")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError("Request body must be valid JSON.") from exc
        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object.")
        return data

    def synthesize(self, payload: dict[str, Any]) -> dict[str, Any]:
        api_key = normalize_secret(str(payload.get("apiKey") or os.getenv("DASHSCOPE_API_KEY") or ""))
        voice = str(payload.get("voice") or os.getenv("DASHSCOPE_VOICE_ID") or "").strip()
        requested_model = str(payload.get("model") or "auto").strip()
        audio_controls = parse_audio_controls(payload)
        text = str(payload.get("text") or "").strip()
        output_name = safe_filename(str(payload.get("outputName") or "cosyvoice_demo.mp3"))

        if not api_key:
            raise ValueError("请填写 DashScope API Key，或先设置 DASHSCOPE_API_KEY。")
        if not voice:
            raise ValueError("请填写克隆音色 ID，或先设置 DASHSCOPE_VOICE_ID。")
        if not text:
            raise ValueError("请填写需要合成的文案。")

        audio_data, model = synthesize_audio(api_key, voice, requested_model, text, audio_controls)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        output_path = OUTPUT_DIR / output_name
        output_path.write_bytes(audio_data)

        return {
            "ok": True,
            "fileName": output_name,
            "audioUrl": f"/outputs/{output_name}",
            "absolutePath": str(output_path),
            "model": model,
        }

    def synthesize_batch(self, payload: dict[str, Any]) -> dict[str, Any]:
        api_key = normalize_secret(str(payload.get("apiKey") or os.getenv("DASHSCOPE_API_KEY") or ""))
        voice = str(payload.get("voice") or os.getenv("DASHSCOPE_VOICE_ID") or "").strip()
        requested_model = str(payload.get("model") or "auto").strip()
        audio_controls = parse_audio_controls(payload)
        items = prepare_batch_items(payload.get("items"))

        if not api_key:
            raise ValueError("请填写 DashScope API Key，或先设置 DASHSCOPE_API_KEY。")
        if not voice:
            raise ValueError("请填写克隆音色 ID，或先设置 DASHSCOPE_VOICE_ID。")

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        results = []
        last_model = infer_model(voice, requested_model)
        for item in items:
            try:
                audio_data, model = synthesize_audio(
                    api_key,
                    voice,
                    requested_model,
                    item["text"],
                    audio_controls,
                )
                output_path = OUTPUT_DIR / item["outputName"]
                output_path.write_bytes(audio_data)
                last_model = model
                results.append(
                    {
                        "ok": True,
                        "index": item["index"],
                        "fileName": item["outputName"],
                        "audioUrl": f"/outputs/{item['outputName']}",
                        "absolutePath": str(output_path),
                        "model": model,
                    }
                )
            except Exception as exc:
                results.append(
                    {
                        "ok": False,
                        "index": item["index"],
                        "fileName": item["outputName"],
                        "error": str(exc),
                        "model": last_model,
                    }
                )

        return {
            "ok": any(result["ok"] for result in results),
            "results": results,
            "model": last_model,
        }

    def write_json(self, data: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def write_zip(self, files: list[tuple[str, Path]]) -> None:
        buffer = BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for file_name, path in files:
                archive.write(path, arcname=file_name)
        encoded = buffer.getvalue()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", 'attachment; filename="cosyvoice_batch.zip"')
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def main() -> int:
    server = ThreadingHTTPServer((DEFAULT_HOST, DEFAULT_PORT), TTSHandler)
    print(f"CosyVoice web UI: http://{DEFAULT_HOST}:{DEFAULT_PORT}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
