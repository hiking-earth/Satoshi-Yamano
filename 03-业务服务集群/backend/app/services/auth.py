"""账号与邮箱验证服务（auth.py）

职责：邮箱验证码（注册/登录/重置）、scrypt 密码哈希、JWT 会话签发与校验、
多端设备会话管理、账号注销与数据清理。验证码只存 HMAC 摘要，密码只存 scrypt 哈希；
验证码/密码/密钥不会写入日志或返回给前端（开发模式 devCode 仅用于无 SMTP 的演示联调）。
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from typing import Any

import jwt

from ..config import Settings
from ..errors import ApiError
from .mailer import send_verification_email
from .store import Store

CODE_MAX_ATTEMPTS = 5


def normalize_email(email: str) -> str:
    return str(email).strip().lower()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    n, r, p = 2**14, 8, 1
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32)
    return f"scrypt${n}${r}${p}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n_s, r_s, p_s, salt_hex, digest_hex = stored.split("$")
        if scheme != "scrypt":
            return False
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt_hex), n=int(n_s), r=int(r_s), p=int(p_s), dklen=len(expected))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _code_hash(settings: Settings, email: str, purpose: str, code: str) -> str:
    secret = settings.ensure_jwt_secret().encode("utf-8")
    return hmac.new(secret, f"{email}:{purpose}:{code}".encode("utf-8"), hashlib.sha256).hexdigest()


def request_verification_code(store: Store, settings: Settings, email: str, purpose: str) -> dict[str, Any]:
    email = normalize_email(email)
    user = store.user_by_email(email)
    if purpose == "register" and user:
        raise ApiError(409, "EMAIL_TAKEN", "该邮箱已注册，请直接登录或使用邮箱验证码登录")
    if purpose in ("login", "reset") and not user:
        raise ApiError(404, "ACCOUNT_NOT_FOUND", "该邮箱尚未注册")
    now = int(time.time())
    latest = store.latest_code_any(email, purpose)
    if latest and now - int(latest["created_at"]) < settings.code_resend_seconds:
        retry_after = settings.code_resend_seconds - (now - int(latest["created_at"]))
        raise ApiError(429, "CODE_TOO_FREQUENT", f"验证码发送过于频繁，请 {retry_after} 秒后再试", {"retryAfter": retry_after})
    code = f"{secrets.randbelow(1_000_000):06d}"
    store.create_code(email, purpose, _code_hash(settings, email, purpose, code), now + settings.code_ttl_seconds, now)
    sent = send_verification_email(settings, email, code, purpose)
    if not sent and not settings.auth_dev_mode:
        raise ApiError(503, "EMAIL_NOT_CONFIGURED", "邮件服务尚未配置，请联系管理员")
    result: dict[str, Any] = {
        "sent": sent,
        "purpose": purpose,
        "expiresIn": settings.code_ttl_seconds,
        "resendAfter": settings.code_resend_seconds,
        "message": "验证码已发送至邮箱" if sent else "演示模式：邮件服务未配置，验证码通过 devCode 返回",
    }
    if not sent and settings.auth_dev_mode:
        result["devCode"] = code
    return result


def verify_code(store: Store, settings: Settings, email: str, purpose: str, code: str) -> None:
    email = normalize_email(email)
    record = store.latest_code(email, purpose)
    if not record:
        raise ApiError(400, "CODE_INVALID", "验证码无效，请重新获取")
    now = int(time.time())
    if int(record["expires_at"]) < now:
        raise ApiError(400, "CODE_EXPIRED", "验证码已过期，请重新获取")
    if int(record["attempts"]) >= CODE_MAX_ATTEMPTS:
        raise ApiError(429, "CODE_LOCKED", "尝试次数过多，请重新获取验证码")
    if not hmac.compare_digest(record["code_hash"], _code_hash(settings, email, purpose, str(code).strip())):
        store.update_code(record["id"], attempts=int(record["attempts"]) + 1)
        raise ApiError(400, "CODE_INVALID", "验证码不正确")
    store.update_code(record["id"], consumed_at=now)


def _issue_token(store: Store, settings: Settings, user: dict[str, Any], platform: str, client_id: str, user_agent: str) -> dict[str, Any]:
    now = int(time.time())
    expires_at = now + settings.token_ttl_hours * 3600
    jti = secrets.token_urlsafe(24)
    token = jwt.encode(
        {"sub": user["id"], "jti": jti, "iat": now, "exp": expires_at, "platform": platform},
        settings.ensure_jwt_secret(),
        algorithm=settings.jwt_algorithm,
    )
    if isinstance(token, bytes):
        token = token.decode("utf-8")
    session = store.create_session(jti, user["id"], (platform or "h5")[:20], (client_id or "")[:64], (user_agent or "")[:200], now, expires_at)
    return {"token": token, "expiresAt": expires_at, "session": session}


def auth_payload(store: Store, settings: Settings, user: dict[str, Any], session: dict[str, Any], token: str) -> dict[str, Any]:
    return {
        "token": token,
        "expiresAt": session["expires_at"],
        "user": store.public_user(user),
        "session": public_session(session),
        "platforms": None,
    }


def public_session(session: dict[str, Any], current_id: str | None = None) -> dict[str, Any]:
    return {
        "id": session["id"],
        "platform": session["platform"],
        "clientId": session["client_id"],
        "userAgent": session["user_agent"],
        "createdAt": session["created_at"],
        "expiresAt": session["expires_at"],
        "current": bool(current_id and session["id"] == current_id),
    }


def register(store: Store, settings: Settings, email: str, code: str, password: str, nickname: str, platform: str, client_id: str, user_agent: str) -> dict[str, Any]:
    email = normalize_email(email)
    if store.user_by_email(email):
        raise ApiError(409, "EMAIL_TAKEN", "该邮箱已注册，请直接登录")
    verify_code(store, settings, email, "register", code)
    user = store.create_user(email, hash_password(password), (nickname or email.split("@")[0]).strip()[:30])
    issued = _issue_token(store, settings, user, platform, client_id, user_agent)
    payload = auth_payload(store, settings, user, issued["session"], issued["token"])
    return payload


def login(store: Store, settings: Settings, email: str, password: str | None, code: str | None, platform: str, client_id: str, user_agent: str) -> dict[str, Any]:
    email = normalize_email(email)
    user = store.user_by_email(email)
    if not user:
        raise ApiError(401, "INVALID_CREDENTIALS", "邮箱或密码/验证码不正确")
    if password:
        if not verify_password(password, user["password_hash"]):
            raise ApiError(401, "INVALID_CREDENTIALS", "邮箱或密码/验证码不正确")
    elif code:
        verify_code(store, settings, email, "login", code)
    else:
        raise ApiError(400, "CREDENTIALS_REQUIRED", "请输入密码或邮箱验证码")
    issued = _issue_token(store, settings, user, platform, client_id, user_agent)
    return auth_payload(store, settings, user, issued["session"], issued["token"])


def reset_password(store: Store, settings: Settings, email: str, code: str, new_password: str) -> None:
    email = normalize_email(email)
    user = store.user_by_email(email)
    if not user:
        raise ApiError(404, "ACCOUNT_NOT_FOUND", "该邮箱尚未注册")
    verify_code(store, settings, email, "reset", code)
    store.update_user(user["id"], password_hash=hash_password(new_password))
    store.revoke_all_sessions(user["id"], int(time.time()))


def decode_token(store: Store, settings: Settings, token: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
    try:
        payload = jwt.decode(token, settings.ensure_jwt_secret(), algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None
    user_id, jti = payload.get("sub"), payload.get("jti")
    if not user_id or not jti:
        return None
    session = store.session_by_id(str(jti))
    now = int(time.time())
    if not session or session["revoked_at"] is not None or int(session["expires_at"]) <= now or session["user_id"] != user_id:
        return None
    user = store.user_by_id(str(user_id))
    if not user:
        return None
    return user, session
