"""测试夹具（conftest.py）：隔离数据目录、离线天气、开发模式邮箱验证码与固定 JWT 密钥。"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture()
def client(monkeypatch):
    # 跨平台临时目录：不写死 /tmp（Windows 无该路径），由系统临时目录承载隔离测试库
    tmp_path = Path(tempfile.mkdtemp(prefix="syz-test-"))
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("WEB_DIST", str(tmp_path / "no-web"))
    monkeypatch.setenv("AUTH_DEV_MODE", "1")
    monkeypatch.setenv("WEATHER_OFFLINE", "1")
    monkeypatch.setenv("JWT_SECRET", "test-secret-for-pytest-only-0123456789")
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setenv("DSH_DISABLED", "1")
    monkeypatch.setenv("LLM_ALLOW_PRIVATE_BASE_URL", "1")
    settings = Settings.from_env()
    settings.ensure_jwt_secret()
    app = create_app(settings)
    try:
        with TestClient(app) as test_client:
            test_client.app_settings = settings  # type: ignore[attr-defined]
            yield test_client
    finally:
        shutil.rmtree(tmp_path, ignore_errors=True)


def request_code(client, email: str, purpose: str = "register") -> str:
    response = client.post("/api/account/verification-code", json={"email": email, "purpose": purpose})
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["devCode"]
    return payload["devCode"]


def register(client, email: str, password: str = "Passw0rd!234", nickname: str = "测试用户", platform: str = "h5"):
    code = request_code(client, email, "register")
    response = client.post(
        "/api/account/register",
        json={"email": email, "code": code, "password": password, "nickname": nickname},
        headers={"X-Client-Platform": platform, "X-Client-Id": "dev-" + platform},
    )
    assert response.status_code == 201, response.text
    return response.json()
