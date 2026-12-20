"""用户自定义 LLM 配置服务（llm_config.py）

职责：保存/读取/删除每个账号的 OpenAI 兼容接口配置（baseUrl、apiKey、model），
apiKey 使用由 JWT 密钥派生的 Fernet 密钥加密后存入 SQLite，接口只回传掩码；
同时校验 baseUrl 合法性并阻止访问内网/回环/元数据地址（SSRF 防护）。
"""
from __future__ import annotations

import base64
import hashlib
import ipaddress
import re
import socket
from typing import Any
from urllib.parse import urlparse

from cryptography.fernet import Fernet, InvalidToken

from ..config import Settings
from ..errors import ApiError
from .store import Store

MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,79}$")
BLOCKED_HOST_SUFFIXES = (".local", ".internal", ".localhost", ".home.arpa")


def _fernet(settings: Settings) -> Fernet:
    """由 JWT 密钥派生独立的 LLM 配置加密密钥（不额外落盘密钥文件）。"""
    secret = settings.ensure_jwt_secret().encode("utf-8")
    digest = hashlib.sha256(b"shanyezhitu:llm-config:v1:" + secret).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_api_key(settings: Settings, api_key: str) -> str:
    return _fernet(settings).encrypt(api_key.encode("utf-8")).decode("ascii")


def decrypt_api_key(settings: Settings, token: str) -> str:
    try:
        return _fernet(settings).decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError) as error:
        raise ApiError(500, "LLM_CONFIG_CORRUPT", "已保存的 LLM 密钥无法解密，请重新配置") from error


def _is_public_host(hostname: str) -> bool:
    """判断主机是否可安全访问：拒绝内网/回环/链路本地/保留地址。"""
    try:
        infos = socket.getaddrinfo(hostname, 443, type=socket.SOCK_STREAM)
    except OSError as error:
        raise ApiError(400, "LLM_BASE_URL_UNRESOLVED", "无法解析该接口域名，请检查地址") from error
    if not infos:
        raise ApiError(400, "LLM_BASE_URL_UNRESOLVED", "无法解析该接口域名，请检查地址")
    for info in infos:
        raw = info[4][0]
        try:
            ip = ipaddress.ip_address(raw.split("%")[0])
        except ValueError:
            return False
        if not ip.is_global:
            return False
    return True


def validate_base_url(raw: str, allow_private: bool = False) -> str:
    """校验并规范化 OpenAI 兼容接口地址；生产仅允许 HTTPS 公网域名。"""
    value = str(raw or "").strip().rstrip("/")
    if not value:
        raise ApiError(400, "LLM_BASE_URL_REQUIRED", "请填写 OpenAI 兼容接口地址（例如 https://api.openai.com/v1）")
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ApiError(400, "LLM_BASE_URL_INVALID", "接口地址需为 http(s):// 开头的完整 URL")
    if parsed.username or parsed.password:
        raise ApiError(400, "LLM_BASE_URL_INVALID", "接口地址不能包含账号密码")
    if parsed.query or parsed.fragment:
        raise ApiError(400, "LLM_BASE_URL_INVALID", "接口地址不能包含查询参数或片段")
    host = parsed.hostname.lower()
    if parsed.scheme == "http":
        if not (allow_private and host in ("127.0.0.1", "localhost", "::1")):
            raise ApiError(400, "LLM_BASE_URL_INSECURE", "自定义接口必须使用 HTTPS（本机联调例外）")
    if host in ("localhost", "0.0.0.0", "::", "::1") or host.endswith(BLOCKED_HOST_SUFFIXES):
        if not (allow_private and host in ("127.0.0.1", "localhost", "::1")):
            raise ApiError(400, "LLM_BASE_URL_BLOCKED", "不允许配置本机或内网地址")
    else:
        try:
            literal = ipaddress.ip_address(host)
            if not literal.is_global and not allow_private:
                raise ApiError(400, "LLM_BASE_URL_BLOCKED", "不允许配置内网或保留地址")
        except ValueError:
            if not allow_private and not _is_public_host(host):
                raise ApiError(400, "LLM_BASE_URL_BLOCKED", "接口域名解析到了内网或保留地址，已拒绝")
    return value


def validate_model(raw: str) -> str:
    model = str(raw or "").strip()
    if not model or not MODEL_RE.match(model):
        raise ApiError(400, "LLM_MODEL_INVALID", "模型名称格式无效（仅支持字母、数字、点、冒号、斜杠、横线、下划线）")
    return model


def public_view(store: Store, settings: Settings, user_id: str) -> dict[str, Any]:
    """返回给前端的配置视图（密钥仅显示末 4 位，不回传明文）。"""
    row = store.get_llm_config(user_id)
    if not row:
        return {"mode": "default", "baseUrl": "", "model": "", "apiKeyMasked": "", "apiKeySet": False, "updatedAt": ""}
    return {
        "mode": row["mode"] if row["mode"] in ("default", "custom") else "default",
        "baseUrl": row["base_url"],
        "model": row["model"],
        "apiKeyMasked": f"sk-…{row['api_key_last4']}" if row["api_key_last4"] else "",
        "apiKeySet": bool(row["api_key_enc"]),
        "updatedAt": row["updated_at"],
    }


def save_config(store: Store, settings: Settings, user_id: str, mode: str, base_url: str, api_key: str, model: str) -> dict[str, Any]:
    """保存配置：mode=default 清空自定义项；mode=custom 校验地址/模型并加密保存密钥。"""
    if mode == "default":
        store.delete_llm_config(user_id)
        return public_view(store, settings, user_id)
    if mode != "custom":
        raise ApiError(400, "LLM_MODE_INVALID", "配置模式仅支持 default 或 custom")
    normalized_url = validate_base_url(base_url, settings.llm_allow_private_base_url)
    normalized_model = validate_model(model)
    existing = store.get_llm_config(user_id)
    raw_key = str(api_key or "").strip()
    if raw_key:
        if len(raw_key) < 8 or len(raw_key) > 256 or any(ch.isspace() for ch in raw_key):
            raise ApiError(400, "LLM_API_KEY_INVALID", "API Key 格式无效（8–256 位，不含空白字符）")
        enc = encrypt_api_key(settings, raw_key)
        last4 = raw_key[-4:]
    elif existing and existing["api_key_enc"] and existing["mode"] == "custom":
        enc = existing["api_key_enc"]
        last4 = existing["api_key_last4"]
    else:
        raise ApiError(400, "LLM_API_KEY_REQUIRED", "首次启用自定义模型时必须填写 API Key")
    store.set_llm_config(user_id, "custom", normalized_url, normalized_model, enc, last4)
    return public_view(store, settings, user_id)


def get_secret_config(store: Store, settings: Settings, user_id: str | None) -> dict[str, Any] | None:
    """内部使用：返回解密后的自定义 LLM 配置；未配置自定义时返回 None。"""
    if not user_id:
        return None
    row = store.get_llm_config(user_id)
    if not row or row["mode"] != "custom" or not row["api_key_enc"]:
        return None
    return {
        "mode": "custom",
        "base_url": row["base_url"],
        "model": row["model"],
        "api_key": decrypt_api_key(settings, row["api_key_enc"]),
    }
