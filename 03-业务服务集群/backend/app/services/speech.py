"""语音转写服务（speech.py）

职责：POST /api/agent/transcribe 的业务实现：音频内存校验 → 限流 → 平台语音/多模态模型
（openai SDK `audio.transcriptions.create`，或 ASR_MODE=chat_audio 时走 chat/completions 的 input_audio）→ 文本清洗。
红线：音频不落盘、不入库、不写日志正文；模型名/密钥/地址全部来自环境变量（ASR_MODEL / ASR_API_KEY / ASR_BASE_URL）；
未配置、超时、限流或空结果都必须明确报错，绝不编造转写文本。
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import re
import time
from typing import Any

from ..config import Settings
from ..errors import ApiError
from .ratelimit import limiter

logger = logging.getLogger("shanyezhitu.speech")

MAX_AUDIO_BYTES = 5 * 1024 * 1024
MIN_DURATION_MS = 600
MAX_DURATION_MS = 60000
ASR_SEMAPHORE = asyncio.Semaphore(2)
_last_failure: dict[str, float] = {}

# 扩展名与 content-type 映射：白名单 webm/mp4/m4a/mp3/wav/ogg/opus/aac
_AUDIO_TYPES = {
    "audio/webm": "webm",
    "video/webm": "webm",
    "audio/mp4": "mp4",
    "audio/m4a": "m4a",
    "audio/x-m4a": "m4a",
    "video/mp4": "mp4",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/ogg": "ogg",
    "audio/opus": "opus",
    "audio/aac": "aac",
}


def _owner_tag(owner: str) -> str:
    return hashlib.sha256(owner.encode("utf-8")).hexdigest()[:12]


def status(settings: Settings) -> dict[str, Any]:
    model = settings.asr_model.strip()
    key = settings.asr_api_key or settings.vision_api_key or settings.deepseek_api_key
    enabled = bool(model and key)
    recently_failed = time.time() - _last_failure.get("asr", 0) < 60
    return {"enabled": enabled, "available": enabled and not recently_failed, "model": model}


def sniff_audio(data: bytes, declared_mime: str = "", filename: str = "") -> str:
    """按魔数识别音频格式并返回扩展名；魔数不认识时若声明 MIME/扩展名在白名单内且非空则按声明处理。"""
    if len(data) >= 4:
        if data[:4] == b"\x1a\x45\xdf\xa3":
            return "webm"
        if data[:4] == b"OggS":
            return "ogg"
        if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
            return "wav"
        if data[4:8] == b"ftyp":
            brand = data[8:12]
            return "m4a" if brand in (b"M4A ", b"M4B ", b"mp42", b"isom", b"iso5", b"f4v ") else "mp4"
        if data[:3] == b"ID3" or (data[0] == 0xFF and (data[1] & 0xE0) == 0xE0):
            # ADTS AAC 帧同样以 0xFFF 开头：第二个字节低 4 位 0x1 / 0x9 判定为 AAC，其余按 MP3
            if (data[1] & 0xF6) == 0xF0:
                return "aac"
            return "mp3"
    declared = (declared_mime or "").split(";")[0].strip().lower()
    if declared in _AUDIO_TYPES:
        return _AUDIO_TYPES[declared]
    ext = (filename.rsplit(".", 1)[-1] if "." in (filename or "") else "").lower()
    if ext in {"webm", "mp4", "m4a", "mp3", "wav", "ogg", "opus", "aac"}:
        return ext
    return ""


def clean_transcript(text: str) -> str:
    """去首尾空白、合并连续空白、过滤纯标点结果，并按输入框上限截断 500 字。"""
    cleaned = re.sub(r"\s+", " ", str(text or "")).strip()
    if not re.search(r"[\w\u4e00-\u9fff]", cleaned):
        return ""
    return cleaned[:500]


def _complete_transcribe(settings: Settings, audio: bytes, ext: str, mime: str, filename: str) -> str:
    """同步调用 ASR 模型（独立函数便于单测 mock）；仅用官方 openai SDK。"""
    from openai import OpenAI  # type: ignore

    api_key = settings.asr_api_key or settings.vision_api_key or settings.deepseek_api_key
    base_url = settings.asr_base_url or settings.vision_base_url or settings.deepseek_base_url or "https://api.deepseek.com/v1"
    client = OpenAI(api_key=api_key, base_url=base_url, timeout=settings.asr_timeout_seconds, max_retries=0)
    mode = (settings.asr_mode or "transcriptions").strip().lower()
    if mode == "chat_audio":
        audio_b64 = base64.b64encode(audio).decode("ascii")
        response = client.chat.completions.create(
            model=settings.asr_model,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": "请把这段中文语音逐字转写为纯文本，只输出转写结果，不要解释。"},
                {"type": "input_audio", "input_audio": {"data": audio_b64, "format": ext}},
            ]}],  # type: ignore[arg-type]
            temperature=0,
            max_tokens=300,
        )
        content = response.choices[0].message.content if response.choices else ""
        return str(content or "")
    upload = (filename or f"speech.{ext}", audio, mime or f"audio/{ext}")
    response = client.audio.transcriptions.create(model=settings.asr_model, file=upload, language="zh")  # type: ignore[arg-type]
    text = getattr(response, "text", None)
    if text is None and isinstance(response, dict):
        text = response.get("text")
    return str(text or "")


async def transcribe(
    settings: Settings,
    owner: str,
    audio: bytes,
    declared_mime: str = "",
    filename: str = "",
    duration_ms: int | None = None,
    platform: str = "",
) -> dict[str, Any]:
    started = time.monotonic()
    if not audio:
        raise ApiError(400, "INVALID_AUDIO", "没有收到录音，请重新录制")
    if len(audio) > MAX_AUDIO_BYTES:
        raise ApiError(413, "AUDIO_TOO_LARGE", "录音文件过大，请控制在 60 秒内")
    ext = sniff_audio(audio, declared_mime, filename)
    if not ext:
        raise ApiError(400, "INVALID_AUDIO", "不支持的音频格式，请重录或直接用文字输入")
    if duration_ms is not None:
        if duration_ms < MIN_DURATION_MS:
            raise ApiError(400, "AUDIO_TOO_SHORT", "说话时间太短")
        if duration_ms > MAX_DURATION_MS:
            raise ApiError(400, "INVALID_AUDIO", "录音超过 60 秒，请分段录制")
    current = status(settings)
    if not current["enabled"]:
        raise ApiError(503, "ASR_UNAVAILABLE", "语音转写暂不可用，请直接用键盘输入")
    allowed, retry = limiter.check(f"asr:{_owner_tag(owner)}", 10, 200)
    if not allowed:
        raise ApiError(429, "RATE_LIMITED", f"语音转写太频繁，请约 {retry} 秒后再试", {"retryAfter": retry})
    mime = (declared_mime or "").split(";")[0].strip() or f"audio/{ext}"
    async with ASR_SEMAPHORE:
        try:
            raw = await asyncio.wait_for(
                asyncio.to_thread(_complete_transcribe, settings, audio, ext, mime, filename),
                timeout=settings.asr_timeout_seconds + 2,
            )
        except asyncio.TimeoutError as error:
            _last_failure["asr"] = time.time()
            logger.warning("transcribe owner=%s bytes=%d timeout", _owner_tag(owner), len(audio))
            raise ApiError(502, "ASR_FAILED", "语音转写超时，请重试或直接输入文字") from error
        except Exception as error:  # noqa: BLE001 不记录音频与完整响应正文
            _last_failure["asr"] = time.time()
            logger.warning("transcribe owner=%s bytes=%d model=%s platform=%s error=%s", _owner_tag(owner), len(audio), settings.asr_model, platform[:20], type(error).__name__)
            raise ApiError(502, "ASR_FAILED", "语音转写失败，请重试或直接输入文字") from error
    text = clean_transcript(raw)
    elapsed = int((time.monotonic() - started) * 1000)
    if not text:
        _last_failure.pop("asr", None)
        raise ApiError(422, "ASR_NO_SPEECH", "没听清，再说一次")
    _last_failure.pop("asr", None)
    logger.info("transcribe owner=%s bytes=%d durationMs=%d elapsedMs=%d model=%s", _owner_tag(owner), len(audio), duration_ms or 0, elapsed, settings.asr_model)
    return {
        "text": text,
        "language": "zh",
        "durationMs": int(duration_ms) if duration_ms is not None else 0,
        "model": settings.asr_model,
        "provider": "deepseek-asr",
        "elapsedMs": elapsed,
    }
