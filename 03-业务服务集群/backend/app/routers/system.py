"""系统接口（system.py）：健康检查、平台元信息与多端功能矩阵。"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request

from ..config import APP_NAME
from ..deps import get_settings
from ..data import get_activities, get_routes
from ..errors import ApiError
from ..services import dsh_runtime, insole, platforms, speech, vision
from ..services.gear import GEAR_CATEGORIES
from ..services.planner import BOUNDARY_NOTES

router = APIRouter(prefix="/api", tags=["system"])


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


@router.get("/health")
def health(request: Request):
    settings = get_settings(request)
    return {"status": "ok", "name": "山野智途", "version": settings.version, "stage": settings.stage, "time": _now()}


@router.get("/meta")
def meta(request: Request):
    settings = get_settings(request)
    return {
        "name": "山野智途",
        "version": settings.version,
        "stage": settings.stage,
        "versionScheme": "主版本.预发布版本.测试版本",
        "technology": {
            "frontend": "uni-app + Vue 3 + TypeScript + Vite",
            "backend": "FastAPI + Pydantic + SQLite",
            "agent": "DeepSeek Harness (DSH) Python SDK",
            "desktop": "Tauri 2 (wrapper for uni-app H5)",
        },
        "activities": get_activities(),
        "gearCategories": GEAR_CATEGORIES,
        "insoleProtocol": insole.INSOLE_PROTOCOL,
        "insoleDisclaimer": insole.INSOLE_DISCLAIMER,
        "boundaries": BOUNDARY_NOTES,
        "routeCount": len(get_routes()),
        "platforms": platforms.get_platform_matrix(),
        "auth": {
            "emailVerification": True,
            "smtpConfigured": settings.smtp_configured,
            "devMode": settings.auth_dev_mode,
            "codeTtlSeconds": settings.code_ttl_seconds,
            "tokenTtlHours": settings.token_ttl_hours,
            "providers": ["email-code", "password"],
        },
        "agent": {
            **dsh_runtime.status(settings),
            "mode": "dsh-sdk+rule-fallback",
            "deepseekConfigured": bool(settings.deepseek_api_key),
            "dashscopeConfigured": bool(settings.dashscope_api_key),
            "openaiConfigured": bool(settings.llm_api_key),
            "customLlm": True,
            "sdk": ["dsh-sdk", "custom-openai-sdk", "dashscope-sdk", "openai-sdk"],
            "fallback": "rule-agent",
            # v0.5 多模态状态（不含密钥）：前端据此显示按钮可用性，未配置时提示手动/键盘替代
            "multimodal": {"vision": vision.status(settings), "asr": speech.status(settings)},
        },
    }


@router.get("/platforms/{platform}")
def platform_detail(platform: str):
    matrix = platforms.get_platform_matrix()
    if platform not in matrix:
        raise ApiError(404, "PLATFORM_NOT_FOUND", "未知的客户端平台")
    return {"platform": matrix[platform], "all": list(matrix.keys())}
