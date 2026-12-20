"""请求依赖（deps.py）

职责：解析数据归属 owner（登录用户 user:<id> 或匿名端 anon:<clientId>）、
多端平台标识与 Bearer Token 校验，供各业务路由复用。
"""
from __future__ import annotations

from typing import Any

from fastapi import Request

from .errors import ApiError
from .services import auth


def get_settings(request: Request):
    return request.app.state.settings


def get_store(request: Request):
    return request.app.state.store


def platform_of(request: Request) -> str:
    raw = str(request.headers.get("x-client-platform") or "h5").strip().lower()
    return raw if raw in ("h5", "desktop", "app", "mp-weixin") else "h5"


def client_meta(request: Request) -> dict[str, str]:
    client_id = "".join(ch for ch in str(request.headers.get("x-client-id") or "demo") if ch.isalnum() or ch in "_-")[:64] or "demo"
    return {"clientId": client_id, "platform": platform_of(request), "userAgent": str(request.headers.get("user-agent") or "")[:200]}


def optional_auth(request: Request) -> tuple[dict[str, Any], dict[str, Any], str] | None:
    """有 Authorization 头则必须有效；否则返回 None（匿名访问）。"""
    header = str(request.headers.get("authorization") or "").strip()
    if not header:
        return None
    if not header.lower().startswith("bearer "):
        raise ApiError(401, "TOKEN_INVALID", "登录状态无效，请重新登录")
    token = header.split(" ", 1)[1].strip()
    resolved = auth.decode_token(get_store(request), get_settings(request), token)
    if not resolved:
        raise ApiError(401, "TOKEN_INVALID", "登录已过期，请重新登录")
    user, session = resolved
    return user, session, token


def get_owner(request: Request) -> str:
    resolved = optional_auth(request)
    if resolved:
        return f"user:{resolved[0]['id']}"
    return f"anon:{client_meta(request)['clientId']}"


def require_user(request: Request) -> tuple[dict[str, Any], dict[str, Any]]:
    resolved = optional_auth(request)
    if not resolved:
        raise ApiError(401, "AUTH_REQUIRED", "请先登录账号")
    return resolved[0], resolved[1]
