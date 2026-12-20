"""用户自定义 LLM 配置与 Agent 适配测试（test_llm_config.py）

职责：用本地伪 OpenAI Chat Completions 服务验证：
- 账号级 baseUrl / apiKey / model 保存、加密落库与掩码返回；
- 测试连接接口与 agent/plan 走 custom-openai-sdk 且返回模型摘要；
- 恢复默认/删除配置后回退规则 Agent；SSRF/HTTPS 校验。
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from app.errors import ApiError
from app.services import llm_config

from .conftest import register


class _FakeOpenAIHandler(BaseHTTPRequestHandler):
    calls: list[dict] = []

    def log_message(self, *_args):  # noqa: D401 静默测试日志
        return

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("content-length") or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        type(self).calls.append({
            "path": self.path,
            "auth": self.headers.get("authorization", ""),
            "model": body.get("model", ""),
        })
        payload = {
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "created": 1,
            "model": body.get("model", "test-model"),
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "模拟摘要：首选稳妥方案，装备缺口 1 项。"},
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


@pytest.fixture()
def fake_llm():
    _FakeOpenAIHandler.calls = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _FakeOpenAIHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/v1", _FakeOpenAIHandler.calls
    finally:
        server.shutdown()
        server.server_close()


def _auth(data):
    return {"Authorization": f"Bearer {data['token']}"}


def test_llm_config_validation_and_ssrf_guard():
    # 非本机联调模式下：HTTP、本机、内网字面量一律拒绝
    with pytest.raises(ApiError) as insecure:
        llm_config.validate_base_url("http://api.openai.com/v1", allow_private=False)
    assert insecure.value.code == "LLM_BASE_URL_INSECURE"
    for blocked in ("https://127.0.0.1/v1", "https://localhost:8443/v1", "https://10.0.0.5/v1", "https://169.254.169.254/latest"):
        with pytest.raises(ApiError) as error:
            llm_config.validate_base_url(blocked, allow_private=False)
        assert error.value.code in ("LLM_BASE_URL_BLOCKED", "LLM_BASE_URL_INSECURE")
    with pytest.raises(ApiError) as missing:
        llm_config.validate_base_url("", allow_private=True)
    assert missing.value.code == "LLM_BASE_URL_REQUIRED"
    assert llm_config.validate_base_url("http://127.0.0.1:11434/v1", allow_private=True) == "http://127.0.0.1:11434/v1"


def test_user_llm_save_encrypt_test_and_agent_custom_mode(client, fake_llm):
    base_url, calls = fake_llm
    account = register(client, "llm-user@example.com")
    headers = _auth(account)
    api_key = "sk-test-custom-12345678"

    initial = client.get("/api/account/llm", headers=headers)
    assert initial.status_code == 200
    assert initial.json()["config"]["mode"] == "default"
    assert initial.json()["defaults"]["dsh"]["engine"] == "DeepSeek Harness Python SDK"

    saved = client.put("/api/account/llm", json={"mode": "custom", "baseUrl": base_url, "apiKey": api_key, "model": "test-model"}, headers=headers)
    assert saved.status_code == 200, saved.text
    view = saved.json()["config"]
    assert view["mode"] == "custom" and view["baseUrl"] == base_url and view["model"] == "test-model"
    assert view["apiKeyMasked"] == "sk-…5678" and view["apiKeySet"] is True
    assert api_key not in saved.text

    # 密钥仅以密文入库，数据库行中不出现明文
    store = client.app.state.store
    row = store.get_llm_config(account["user"]["id"])
    assert row and row["api_key_enc"] and api_key not in row["api_key_enc"] and row["api_key_last4"] == "5678"

    tested = client.post("/api/account/llm/test", headers=headers)
    assert tested.status_code == 200, tested.text
    assert tested.json()["ok"] is True and tested.json()["model"] == "test-model"
    assert calls and calls[-1]["auth"] == f"Bearer {api_key}" and calls[-1]["path"].endswith("/chat/completions")

    # 登录态下 Agent 与规划自动走用户自定义 OpenAI 兼容模型
    chat = client.post("/api/agent/chat", json={"message": "帮我做嵩山行前规划"}, headers=headers)
    assert chat.status_code == 200
    payload = chat.json()
    assert payload["mode"] == "custom-openai-sdk" and payload["model"] == "test-model"
    assert "模拟摘要" in payload["reply"]
    assert any(item["tool"] == "llm_summarize" and "custom-openai-sdk" in item["summary"] for item in payload["trace"])

    plan = client.post("/api/plan", json={"activity": "徒步登山", "hours": 8, "fitness": "进阶", "date": "2026-10-01"}, headers=headers)
    assert plan.status_code == 200
    assert plan.json()["ai"]["mode"] == "custom-openai-sdk" and plan.json()["ai"]["enabled"] is True

    # 仅更新模型时可省略 apiKey（复用已保存密文）
    updated = client.put("/api/account/llm", json={"mode": "custom", "baseUrl": base_url, "model": "test-model-2"}, headers=headers)
    assert updated.status_code == 200 and updated.json()["config"]["model"] == "test-model-2" and updated.json()["config"]["apiKeySet"] is True

    # 恢复默认后清空配置，Agent 回退规则模式
    reset = client.put("/api/account/llm", json={"mode": "default"}, headers=headers)
    assert reset.status_code == 200 and reset.json()["config"]["mode"] == "default"
    assert store.get_llm_config(account["user"]["id"]) is None
    fallback = client.post("/api/agent/chat", json={"message": "帮我做嵩山行前规划"}, headers=headers).json()
    assert fallback["mode"] == "rule-agent" and "模拟摘要" not in fallback["reply"]


def test_user_llm_requires_key_and_account_delete_cleans_config(client, fake_llm):
    base_url, _calls = fake_llm
    account = register(client, "llm-clean@example.com")
    headers = _auth(account)
    missing = client.put("/api/account/llm", json={"mode": "custom", "baseUrl": base_url, "model": "m1"}, headers=headers)
    assert missing.status_code == 400 and missing.json()["error"]["code"] == "LLM_API_KEY_REQUIRED"
    bad_model = client.put("/api/account/llm", json={"mode": "custom", "baseUrl": base_url, "apiKey": "sk-12345678", "model": "bad model!"}, headers=headers)
    assert bad_model.status_code == 400 and bad_model.json()["error"]["code"] == "LLM_MODEL_INVALID"
    ok = client.put("/api/account/llm", json={"mode": "custom", "baseUrl": base_url, "apiKey": "sk-clean-12345678", "model": "m1"}, headers=headers)
    assert ok.status_code == 200
    deleted = client.request("DELETE", "/api/account", json={"password": "Passw0rd!234"}, headers=headers)
    assert deleted.status_code == 200
    assert client.app.state.store.get_llm_config(account["user"]["id"]) is None
