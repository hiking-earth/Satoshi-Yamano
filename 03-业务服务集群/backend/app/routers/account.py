"""账号接口（account.py）

职责：邮箱验证码、注册、登录（密码/验证码）、令牌会话、多端设备管理、
资料修改、重置密码、注销账号。所有写操作均校验输入并返回统一 camelCase 结构。
"""
from __future__ import annotations

import time

from fastapi import APIRouter, Request

from ..deps import client_meta, get_settings, get_store, optional_auth, require_user
from ..errors import ApiError
from ..schemas import (
    DeleteAccountInput, EmailCodeInput, LoginInput, RegisterInput,
    ResetPasswordInput, UpdateProfileInput,
)
from ..services import auth, platforms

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
