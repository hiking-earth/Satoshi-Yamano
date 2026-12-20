"""账号、邮箱验证码与多端设备测试（test_auth.py）。"""
from __future__ import annotations

from .conftest import register, request_code


def test_verification_code_register_login_flow(client):
    email = "hiker@example.com"
    first = client.post("/api/account/verification-code", json={"email": email, "purpose": "register"})
    assert first.status_code == 200
    payload = first.json()
    assert payload["sent"] is False and len(payload["devCode"]) == 6
    code = payload["devCode"]
    # 60 秒内重复发送被限流
    again = client.post("/api/account/verification-code", json={"email": email, "purpose": "register"})
    assert again.status_code == 429
    assert again.json()["error"]["code"] == "CODE_TOO_FREQUENT"

    # 错误验证码递增尝试次数并返回统一错误
    wrong = client.post("/api/account/register", json={"email": email, "code": "000000", "password": "Passw0rd!234"})
    assert wrong.status_code == 400
    assert wrong.json()["error"]["code"] in ("CODE_INVALID",)

    registered = client.post(
        "/api/account/register",
        json={"email": email, "code": code, "password": "Passw0rd!234", "nickname": "山友"},
        headers={"X-Client-Platform": "h5", "X-Client-Id": "dev-h5"},
    )
    assert registered.status_code == 201, registered.text
    data = registered.json()
    assert data["token"] and data["user"]["email"] == email and data["user"]["emailVerified"] is True
    assert data["platforms"]["h5"]["status"] == "ready"
    assert data["session"]["platform"] == "h5"

    # 已注册邮箱再次获取注册验证码被拒绝
    dup = client.post("/api/account/verification-code", json={"email": email, "purpose": "register"})
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "EMAIL_TAKEN"


def test_login_password_logout_devices_and_reset(client):
    email = "multi@example.com"
    data = register(client, email, "Passw0rd!234", "多端用户", platform="h5")
    token_h5 = data["token"]

    # 模拟微信小程序端登录
    login = client.post(
        "/api/account/login",
        json={"email": email, "password": "Passw0rd!234"},
        headers={"X-Client-Platform": "mp-weixin", "X-Client-Id": "wx-client-1", "User-Agent": "WeChatMiniProgram"},
    )
    assert login.status_code == 200
    token_mp = login.json()["token"]
    assert login.json()["session"]["platform"] == "mp-weixin"

    devices = client.get("/api/account/devices", headers={"Authorization": f"Bearer {token_h5}"})
    assert devices.status_code == 200
    items = devices.json()["items"]
    assert len(items) == 2
    platforms = {item["platform"] for item in items}
    assert platforms == {"h5", "mp-weixin"}
    assert sum(1 for item in items if item["current"]) == 1

    # 小程序端退出后，令牌失效
    logout = client.post("/api/account/logout", headers={"Authorization": f"Bearer {token_mp}"})
    assert logout.json()["ok"] is True
    me = client.get("/api/account/me", headers={"Authorization": f"Bearer {token_mp}"})
    assert me.status_code == 401

    # 邮箱验证码重置密码并吊销全部会话
    code = request_code(client, email, "reset")
    reset = client.post("/api/account/password/reset", json={"email": email, "code": code, "newPassword": "NewPass!5678"})
    assert reset.status_code == 200
    assert client.get("/api/account/me", headers={"Authorization": f"Bearer {token_h5}"}).status_code == 401
    old_login = client.post("/api/account/login", json={"email": email, "password": "Passw0rd!234"})
    assert old_login.status_code == 401
    new_login = client.post("/api/account/login", json={"email": email, "password": "NewPass!5678"})
    assert new_login.status_code == 200

    # 验证码登录（无需密码）
    code_login = request_code(client, email, "login")
    by_code = client.post("/api/account/login", json={"email": email, "code": code_login})
    assert by_code.status_code == 200


def test_authenticated_data_isolation_and_account_delete(client):
    alice = register(client, "alice@example.com", "Passw0rd!234", "Alice")
    bob = register(client, "bob@example.com", "Passw0rd!234", "Bob")
    headers_a = {"Authorization": f"Bearer {alice['token']}"}
    headers_b = {"Authorization": f"Bearer {bob['token']}"}

    created = client.post("/api/gear", json={"name": "越野跑鞋", "category": "鞋靴", "purchasePrice": 800, "uses": 10, "distanceKm": 700}, headers=headers_a)
    assert created.status_code == 201
    assert client.get("/api/gear", headers=headers_a).json()["summary"]["count"] == 1
    assert client.get("/api/gear", headers=headers_b).json()["summary"]["count"] == 0

    # 无效令牌被拒绝而不是降级匿名
    assert client.get("/api/gear", headers={"Authorization": "Bearer bad.token.here"}).status_code == 401

    # 注销账号需要密码并清理数据
    wrong = client.request("DELETE", "/api/account", json={"password": "WrongPass!234"}, headers=headers_a)
    assert wrong.status_code == 401
    ok = client.request("DELETE", "/api/account", json={"password": "Passw0rd!234"}, headers=headers_a)
    assert ok.status_code == 200
    relogin = client.post("/api/account/login", json={"email": "alice@example.com", "password": "Passw0rd!234"})
    assert relogin.status_code == 401
