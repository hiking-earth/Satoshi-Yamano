"""拍照识别装备服务（vision.py）

职责：POST /api/agent/gear-scan 的业务实现：图片内存校验 → 限流 → 平台多模态模型（OpenAI 兼容 /chat/completions，
image_url data URL）→ 严格 JSON 校验 → 结构化装备条目。
红线：
- 图片仅在请求内存处理，不落盘、不入库、不写日志正文、不返回 base64；日志只记 owner 哈希/字节数/耗时/条数。
- 未配置、超时、限流或返回无法解析时明确报错，绝不编造识别结果；识别结果需用户确认后才入库。
- 模型名/密钥/地址全部来自环境变量（VISION_MODEL / VISION_API_KEY / VISION_BASE_URL），代码不写死型号。
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import re
import time
import uuid
from typing import Any

from ..config import Settings
from ..errors import ApiError
from .gear import GEAR_CATEGORIES
from .ratelimit import limiter

logger = logging.getLogger("shanyezhitu.vision")

MAX_IMAGE_BYTES = 8 * 1024 * 1024
VISION_SEMAPHORE = asyncio.Semaphore(2)
VISION_SYSTEM_PROMPT = (
    "你是户外装备识别助手。只识别图片中的户外运动装备（鞋靴、鞋垫、袜子、背包、服装、照明、导航、急救、露营装备等）。"
    "只输出一个 JSON 对象，不要输出 Markdown、解释、货币符号、购买链接、商家推荐或任何医疗、健康功效、安全承诺。"
    "JSON 结构：{\"items\":[{\"name\":\"装备名\",\"category\":\"鞋靴|鞋垫|匹配袜|背负|服装|照明|导航|急救|露营|其他\","
    "\"brand\":\"\",\"model\":\"\",\"condition\":\"new|good|worn|unknown\",\"confidence\":0.0到1.0,"
    "\"estimatedPrice\":数值或null,\"notes\":\"\"}],\"sceneNote\":\"画面补充\",\"uncertain\":[\"不确定项\"]}。"
    "items 最多 10 条；name 不超过 40 字；notes 不超过 200 字；看不清的字段留空并把疑点写入 uncertain；不要猜测品牌。"
)
# 健康状态：最近一次调用失败后 60 秒内 meta 标记 available=false，避免用户反复点到故障服务
_last_failure: dict[str, float] = {}


def _owner_tag(owner: str) -> str:
    return hashlib.sha256(owner.encode("utf-8")).hexdigest()[:12]


def status(settings: Settings) -> dict[str, Any]:
    model = settings.vision_model.strip()
    key = settings.vision_api_key or settings.deepseek_api_key
    enabled = bool(model and key)
    recently_failed = time.time() - _last_failure.get("vision", 0) < 60
    return {"enabled": enabled, "available": enabled and not recently_failed, "model": model}


def sniff_image(data: bytes) -> str | None:
    """按魔数识别允许的图片类型（jpg/png/webp/heic），扩展名与前端声明均不可信。"""
    if len(data) < 12:
        return None
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[4:8] == b"ftyp" and data[8:12] in (b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1"):
        return "image/heic"
    return None


def _parse_json_block(text: str) -> dict[str, Any] | None:
    """容忍模型把 JSON 包在 ```json 代码块或前后说明中：提取首个平衡的 { ... } 对象。"""
    raw = (text or "").strip()
    if not raw:
        return None
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw, re.IGNORECASE)
    candidates = [fence.group(1).strip()] if fence else []
    candidates.append(raw)
    start = raw.find("{")
    if start >= 0:
        depth = 0
        in_str = False
        escape = False
        for index in range(start, len(raw)):
            ch = raw[index]
            if in_str:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidates.append(raw[start:index + 1])
                    break
    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except (ValueError, TypeError):
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def _complete_vision(settings: Settings, data_url: str, hint: str) -> str:
    """同步调用平台多模态模型（独立函数便于单测 mock）；仅用官方 openai SDK。"""
    from openai import OpenAI  # type: ignore

    api_key = settings.vision_api_key or settings.deepseek_api_key
    base_url = settings.vision_base_url or settings.deepseek_base_url or "https://api.deepseek.com/v1"
    client = OpenAI(api_key=api_key, base_url=base_url, timeout=settings.vision_timeout_seconds, max_retries=0)
    user_text = "识别图片中的户外装备并按约定 JSON 返回。" + (f"用户补充：{hint}" if hint else "")
    messages = [
        {"role": "system", "content": VISION_SYSTEM_PROMPT},
        {"role": "user", "content": [
            {"type": "text", "text": user_text},
            {"type": "image_url", "image_url": {"url": data_url}},
        ]},
    ]
    try:
        response = client.chat.completions.create(
            model=settings.vision_model,
            messages=messages,  # type: ignore[arg-type]
            temperature=0.1,
            max_tokens=900,
            response_format={"type": "json_object"},
        )
    except Exception as error:  # noqa: BLE001 部分兼容服务不支持 response_format，去掉后重试一次
        if "response_format" not in str(error).lower() and "json_object" not in str(error).lower():
            raise
        response = client.chat.completions.create(
            model=settings.vision_model,
            messages=messages,  # type: ignore[arg-type]
            temperature=0.1,
            max_tokens=900,
        )
    content = response.choices[0].message.content if response.choices else ""
    if not content or not str(content).strip():
        raise RuntimeError("empty completion")
    return str(content)


def _normalize(payload: dict[str, Any]) -> dict[str, Any]:
    """严格校验并归一模型输出：类别必须命中 10 类枚举，置信度/价格仅取数值，超长截断。"""
    uncertain = []
    for entry in payload.get("uncertain") or []:
        text = str(entry).strip()[:100]
        if text and text not in uncertain and len(uncertain) < 10:
            uncertain.append(text)
    raw_items = payload.get("items")
    if not isinstance(raw_items, list):
        raw_items = []
    items: list[dict[str, Any]] = []
    for raw in raw_items[:10]:
        if not isinstance(raw, dict):
            continue
        name = str(raw.get("name") or "").strip()[:40]
        if not name:
            continue
        category = str(raw.get("category") or "").strip()
        if category not in GEAR_CATEGORIES:
            category = "其他"
            note = f"「{name}」类别无法判断，已归为其他"
            if note not in uncertain:
                uncertain.append(note)
        try:
            confidence = float(raw.get("confidence"))
        except (TypeError, ValueError):
            confidence = 0.5
        confidence = max(0.0, min(1.0, confidence))
        estimated = raw.get("estimatedPrice")
        try:
            estimated_price = round(float(estimated), 2) if estimated is not None and str(estimated).strip() != "" else None
            if estimated_price is not None and (estimated_price < 0 or estimated_price != estimated_price):
                estimated_price = None
        except (TypeError, ValueError):
            estimated_price = None
        condition = str(raw.get("condition") or "").strip().lower()
        if condition not in {"new", "good", "worn", "unknown"}:
            condition = "unknown"
        items.append({
            "name": name,
            "category": category,
            "brand": str(raw.get("brand") or "").strip()[:40],
            "model": str(raw.get("model") or "").strip()[:40],
            "condition": condition,
            "confidence": round(confidence, 2),
            "estimatedPrice": estimated_price,
            "notes": str(raw.get("notes") or "").strip()[:200],
        })
    return {
        "items": items,
        "sceneNote": str(payload.get("sceneNote") or "").strip()[:200],
        "uncertain": uncertain[:10],
    }


async def scan_gear(settings: Settings, owner: str, image: bytes, hint: str = "") -> dict[str, Any]:
    started = time.monotonic()
    if not image:
        raise ApiError(400, "INVALID_IMAGE", "请选择一张装备照片")
    if len(image) > MAX_IMAGE_BYTES:
        raise ApiError(413, "IMAGE_TOO_LARGE", "图片超过 8MB，请压缩后重试")
    mime = sniff_image(image)
    if not mime:
        raise ApiError(400, "INVALID_IMAGE", "仅支持 JPG / PNG / WebP / HEIC 图片")
    current = status(settings)
    if not current["enabled"]:
        raise ApiError(503, "VISION_UNAVAILABLE", "识别服务暂不可用，可手动登记装备")
    allowed, retry = limiter.check(f"vision:{_owner_tag(owner)}", 10, 100)
    if not allowed:
        raise ApiError(429, "RATE_LIMITED", f"识别太频繁，请约 {retry} 秒后再试", {"retryAfter": retry})
    data_url = f"data:{mime};base64,{base64.b64encode(image).decode('ascii')}"
    hint_text = hint.strip()[:100]
    async with VISION_SEMAPHORE:
        try:
            text = await asyncio.wait_for(
                asyncio.to_thread(_complete_vision, settings, data_url, hint_text),
                timeout=settings.vision_timeout_seconds + 2,
            )
        except asyncio.TimeoutError as error:
            _last_failure["vision"] = time.time()
            logger.warning("gear-scan owner=%s bytes=%d timeout", _owner_tag(owner), len(image))
            raise ApiError(502, "VISION_FAILED", "识别超时，请重试或手动登记") from error
        except Exception as error:  # noqa: BLE001 不记录图片与完整响应正文
            _last_failure["vision"] = time.time()
            logger.warning("gear-scan owner=%s bytes=%d model=%s error=%s", _owner_tag(owner), len(image), settings.vision_model, type(error).__name__)
            raise ApiError(502, "VISION_FAILED", "识别服务调用失败，请重试或手动登记") from error
    payload = _parse_json_block(text)
    if payload is None:
        _last_failure["vision"] = time.time()
        logger.warning("gear-scan owner=%s unreadable model=%s", _owner_tag(owner), settings.vision_model)
        raise ApiError(422, "VISION_UNREADABLE", "没看清，换个角度再拍一张或手动登记")
    _last_failure.pop("vision", None)
    normalized = _normalize(payload)
    elapsed = int((time.monotonic() - started) * 1000)
    logger.info("gear-scan owner=%s bytes=%d elapsedMs=%d items=%d model=%s", _owner_tag(owner), len(image), elapsed, len(normalized["items"]), settings.vision_model)
    return {
        "scanId": uuid.uuid4().hex,
        "items": normalized["items"],
        "sceneNote": normalized["sceneNote"],
        "uncertain": normalized["uncertain"],
        "model": settings.vision_model,
        "provider": "deepseek-vision",
        "elapsedMs": elapsed,
    }
