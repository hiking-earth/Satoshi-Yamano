"""账号接口（account.py）

职责：邮箱验证码、注册、登录（密码/验证码）、令牌会话、多端设备管理、
资料修改、重置密码、注销账号。所有写操作均校验输入并返回统一 camelCase 结构。
"""
from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, Request

from ..deps import client_meta, get_settings, get_store, optional_auth, require_user
from ..errors import ApiError
from ..schemas import (
    DeleteAccountInput, EmailCodeInput, LLMConfigInput, LoginInput, PreferencesInput, RegisterInput,
    ResetPasswordInput, UpdateProfileInput,
)
from ..services import agent as agent_service
from ..services import auth, community, dsh_runtime, llm_config, platforms

router = APIRouter(prefix="/api/account", tags=["account"])


@router.post("/verification-code")
def verification_code(body: EmailCodeInput, request: Request):
    return auth.request_verification_code(get_store(request), get_settings(request), str(body.email), body.purpose)


@router.post("/register", status_code=201)
def register(body: RegisterInput, request: Request):
    meta = client_meta(request)
    payload = auth.register(
        get_store(request), get_settings(request), str(body.email), body.code, body.password,
        body.nickname, meta["platform"], meta["clientId"], meta["userAgent"],
    )
    payload["platforms"] = platforms.get_platform_matrix()
    return payload


@router.post("/login")
def login(body: LoginInput, request: Request):
    meta = client_meta(request)
    payload = auth.login(
        get_store(request), get_settings(request), str(body.email), body.password, body.code,
        meta["platform"], meta["clientId"], meta["userAgent"],
    )
    payload["platforms"] = platforms.get_platform_matrix()
    return payload


@router.post("/logout")
def logout(request: Request):
    _, session = require_user(request)
    get_store(request).revoke_session(session["id"], session["user_id"], int(time.time()))
    return {"ok": True}


@router.get("/me")
def me(request: Request):
    settings = get_settings(request)
    resolved = optional_auth(request)
    if not resolved:
        raise ApiError(401, "AUTH_REQUIRED", "请先登录账号")
    user, session, _ = resolved
    store = get_store(request)
    return {
        "user": store.public_user(user),
        "session": auth.public_session(session, session["id"]),
        "platforms": platforms.get_platform_matrix(),
        "auth": {"emailVerification": True, "smtpConfigured": settings.smtp_configured, "devMode": settings.auth_dev_mode},
    }


@router.api_route("/me", methods=["PATCH", "PUT"])
def update_me(body: UpdateProfileInput, request: Request):
    user, _ = require_user(request)
    store = get_store(request)
    updated = store.update_user(user["id"], nickname=body.nickname.strip()[:30])
    return {"user": store.public_user(updated)}


@router.get("/devices")
def devices(request: Request):
    user, current = require_user(request)
    sessions = get_store(request).list_sessions(user["id"], int(time.time()))
    return {"items": [auth.public_session(item, current["id"]) for item in sessions]}


@router.delete("/devices/{session_id}")
def revoke_device(session_id: str, request: Request):
    user, _ = require_user(request)
    ok = get_store(request).revoke_session(session_id, user["id"], int(time.time()))
    if not ok:
        raise ApiError(404, "SESSION_NOT_FOUND", "设备会话不存在或已退出")
    return {"ok": True}


@router.post("/password/reset")
def password_reset(body: ResetPasswordInput, request: Request):
    auth.reset_password(get_store(request), get_settings(request), str(body.email), body.code, body.new_password)
    return {"ok": True, "message": "密码已重置，请使用新密码重新登录"}


@router.delete("")
def delete_account(body: DeleteAccountInput, request: Request):
    user, _ = require_user(request)
    if not auth.verify_password(body.password, user["password_hash"]):
        raise ApiError(401, "INVALID_CREDENTIALS", "密码不正确，无法注销账号")
    get_store(request).delete_user(user["id"])
    return {"ok": True, "message": "账号及关联的装备、行程、足垫记录已删除"}


# ---------------- 用户自定义 LLM 配置（OpenAI 兼容接口） ----------------
def _llm_payload(request: Request, user_id: str) -> dict[str, Any]:
    settings = get_settings(request)
    store = get_store(request)
    return {
        "config": llm_config.public_view(store, settings, user_id),
        "defaults": {
            "engine": "DeepSeek Harness Python SDK" if dsh_runtime.is_available(settings) and settings.deepseek_api_key else "rule-agent",
            "model": settings.dsh_model,
            "dsh": dsh_runtime.status(settings),
            "sampleBaseUrl": "https://api.openai.com/v1",
            "sampleModel": "gpt-4o-mini",
        },
    }


@router.get("/llm")
def get_llm(request: Request):
    user, _ = require_user(request)
    return _llm_payload(request, user["id"])


@router.api_route("/llm", methods=["PUT", "PATCH"])
def put_llm(body: LLMConfigInput, request: Request):
    user, _ = require_user(request)
    llm_config.save_config(get_store(request), get_settings(request), user["id"], body.mode, body.base_url, body.api_key, body.model)
    return {**_llm_payload(request, user["id"]), "message": "模型配置已保存" if body.mode == "custom" else "已恢复平台默认模型"}


@router.delete("/llm")
def delete_llm(request: Request):
    user, _ = require_user(request)
    get_store(request).delete_llm_config(user["id"])
    return {**_llm_payload(request, user["id"]), "message": "已清除自定义模型配置"}


@router.post("/llm/test")
async def test_llm(request: Request):
    user, _ = require_user(request)
    settings = get_settings(request)
    store = get_store(request)
    cfg = llm_config.get_secret_config(store, settings, user["id"])
    if not cfg:
        raise ApiError(400, "LLM_NOT_CONFIGURED", "请先保存自定义模型配置后再测试")
    try:
        result = await agent_service.test_custom_llm(settings, cfg)
    except Exception as error:  # noqa: BLE001 不回显任何密钥
        raise ApiError(502, "LLM_TEST_FAILED", f"模型接口调用失败（{type(error).__name__}），请检查地址、密钥与模型名") from error
    return result


# ---------------- 用户偏好（v0.4：外观主题） ----------------
@router.get("/preferences")
def get_preferences(request: Request):
    user, _ = require_user(request)
    return community.get_preferences(get_store(request), f"user:{user['id']}")


@router.api_route("/preferences", methods=["PUT", "PATCH"])
def put_preferences(body: PreferencesInput, request: Request):
    user, _ = require_user(request)
    try:
        return community.set_preferences(get_store(request), f"user:{user['id']}", body.theme)
    except ValueError as error:
        raise ApiError(400, "INVALID_THEME", str(error)) from error
