"""v0.5 多模态接口测试（test_v05.py）

覆盖：/api/meta 多模态状态、gear-scan（mock 视觉模型：正常/非 JSON/超时/未配置/非法图片/过大/限流）、
/api/gear/bulk 原子校验、transcribe（mock：正常/空结果/超时/未配置/过短/非法音频/限流）、隐私（不落盘图片音频）。
"""
from __future__ import annotations

import time

import pytest

from .conftest import register

# 最小合法文件魔数（仅为通过服务端 MIME 魔数校验，不参与真实解码）
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 64
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def reset_limiters():
    from app.services.ratelimit import limiter
    limiter.reset()
    yield
    limiter.reset()


def vision_settings(client, model="test-vision", key="test-key"):
    settings = client.app_settings
    old = (settings.vision_model, settings.vision_api_key, settings.vision_timeout_seconds)
    settings.vision_model, settings.vision_api_key, settings.vision_timeout_seconds = model, key, 1.0
    return old


def restore_vision(client, old):
    settings = client.app_settings
    settings.vision_model, settings.vision_api_key, settings.vision_timeout_seconds = old


def test_meta_multimodal_status(client):
    meta = client.get("/api/meta").json()
    multimodal = meta["agent"]["multimodal"]
    assert multimodal["vision"]["enabled"] is False and multimodal["vision"]["available"] is False
    assert multimodal["asr"]["enabled"] is False and multimodal["asr"]["model"] == ""
    assert "apiKey" not in str(multimodal)


def test_gear_scan_and_bulk_flow(client, monkeypatch):
    from app.services import vision

    account = register(client, "scan@example.com")
    headers = auth(account["token"])

    # 未配置视觉模型 → 503 VISION_UNAVAILABLE
    unavailable = client.post("/api/agent/gear-scan", files={"image": ("gear.jpg", JPEG, "image/jpeg")})
    assert unavailable.status_code == 503 and unavailable.json()["error"]["code"] == "VISION_UNAVAILABLE"

    # 非法图片与超大文件
    old = vision_settings(client)
    try:
        bad = client.post("/api/agent/gear-scan", files={"image": ("x.txt", b"not-an-image-at-all", "text/plain")})
        assert bad.status_code == 400 and bad.json()["error"]["code"] == "INVALID_IMAGE"
        huge = client.post("/api/agent/gear-scan", files={"image": ("big.png", PNG + b"\x00" * (8 * 1024 * 1024), "image/png")})
        assert huge.status_code == 413 and huge.json()["error"]["code"] == "IMAGE_TOO_LARGE"

        # mock 视觉模型：2 件（1 件低置信 + 非法类别映射为其他并记入 uncertain）
        monkeypatch.setattr(vision, "_complete_vision", lambda settings, data_url, hint: (
            '```json\n{"items":[{"name":"防滑徒步鞋","category":"鞋靴","brand":"","model":"","condition":"good","confidence":0.86,'
            '"estimatedPrice":500,"notes":"鞋底齿纹清晰"},{"name":"速干袜","category":"不存在的类别","brand":"","model":"",'
            '"condition":"worn","confidence":0.54,"estimatedPrice":null,"notes":""}],"sceneNote":"一双鞋和袜子","uncertain":["品牌无法确认"]}\n```'
        ))
        scan = client.post("/api/agent/gear-scan", files={"image": ("gear.jpg", JPEG, "image/jpeg")}, data={"hint": "徒步鞋"}, headers=headers)
        assert scan.status_code == 200, scan.text
        payload = scan.json()
        assert payload["provider"] == "deepseek-vision" and payload["model"] == "test-vision" and payload["scanId"]
        assert len(payload["items"]) == 2
        first, second = payload["items"]
        assert first["name"] == "防滑徒步鞋" and first["category"] == "鞋靴" and first["confidence"] == 0.86 and first["estimatedPrice"] == 500
        assert second["category"] == "其他" and second["confidence"] == 0.54 and second["estimatedPrice"] is None
        assert any("类别无法判断" in item for item in payload["uncertain"]) and "品牌无法确认" in payload["uncertain"]

        # 批量入库：取消勾选低置信条目，只写入 1 件；非法任一条整体 400 不部分写入
        bulk = client.post("/api/gear/bulk", json={"items": [{
            "name": first["name"], "category": first["category"], "purchasePrice": first["estimatedPrice"], "notes": first["notes"],
        }]}, headers=headers)
        assert bulk.status_code == 201 and bulk.json()["count"] == 1
        assert client.get("/api/gear", headers=headers).json()["summary"]["count"] == 1
        before = client.get("/api/gear", headers=headers).json()["summary"]["count"]
        illegal = client.post("/api/gear/bulk", json={"items": [
            {"name": "合法条目", "category": "鞋靴"}, {"name": "坏类别", "category": "不合法"},
        ]}, headers=headers)
        assert illegal.status_code == 400 and illegal.json()["error"]["code"] == "INVALID_GEAR"
        assert client.get("/api/gear", headers=headers).json()["summary"]["count"] == before
        assert client.post("/api/gear/bulk", json={"items": []}, headers=headers).status_code == 400

        # 模型返回非 JSON → 422 VISION_UNREADABLE
        monkeypatch.setattr(vision, "_complete_vision", lambda settings, data_url, hint: "抱歉，我无法识别这张图片。")
        unreadable = client.post("/api/agent/gear-scan", files={"image": ("gear.png", PNG, "image/png")}, headers=headers)
        assert unreadable.status_code == 422 and unreadable.json()["error"]["code"] == "VISION_UNREADABLE"

        # 超时 → 502 VISION_FAILED
        def boom(*_args, **_kwargs):
            raise TimeoutError("timed out")

        monkeypatch.setattr(vision, "_complete_vision", boom)
        failed = client.post("/api/agent/gear-scan", files={"image": ("gear.webp", b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 32, "image/webp")}, headers=headers)
        assert failed.status_code == 502 and failed.json()["error"]["code"] == "VISION_FAILED"

        # 限流：同一 owner 每分钟 10 次（前面已用 4 次，再补到超限）
        monkeypatch.setattr(vision, "_complete_vision", lambda settings, data_url, hint: '{"items":[]}')
        statuses = [client.post("/api/agent/gear-scan", files={"image": ("g.png", PNG, "image/png")}, headers=headers).status_code for _ in range(8)]
        assert 429 in statuses
        limited = client.post("/api/agent/gear-scan", files={"image": ("g.png", PNG, "image/png")}, headers=headers)
        assert limited.json()["error"]["code"] == "RATE_LIMITED"
    finally:
        restore_vision(client, old)


def test_transcribe_mock_errors_and_privacy(client, monkeypatch, reset_limiters):
    from app.services import speech

    account = register(client, "voice@example.com")
    headers = auth(account["token"])
    files = {"audio": ("voice.webm", WEBM, "audio/webm")}

    # 未配置 → 503
    unavailable = client.post("/api/agent/transcribe", files=files, data={"durationMs": "2000"}, headers=headers)
    assert unavailable.status_code == 503 and unavailable.json()["error"]["code"] == "ASR_UNAVAILABLE"

    settings = client.app_settings
    old = (settings.asr_model, settings.asr_api_key, settings.asr_timeout_seconds)
    settings.asr_model, settings.asr_api_key, settings.asr_timeout_seconds = "test-asr", "test-key", 1.0
    try:
        # 空/非法格式、过短、过大
        assert client.post("/api/agent/transcribe", files={"audio": ("a.txt", b"hello world", "text/plain")}, headers=headers).json()["error"]["code"] == "INVALID_AUDIO"
        short = client.post("/api/agent/transcribe", files=files, data={"durationMs": "300"}, headers=headers)
        assert short.status_code == 400 and short.json()["error"]["code"] == "AUDIO_TOO_SHORT"
        too_long = client.post("/api/agent/transcribe", files=files, data={"durationMs": "61000"}, headers=headers)
        assert too_long.status_code == 400 and too_long.json()["error"]["code"] == "INVALID_AUDIO"
        large = client.post("/api/agent/transcribe", files={"audio": ("v.webm", WEBM + b"\x00" * (5 * 1024 * 1024), "audio/webm")}, headers=headers)
        assert large.status_code == 413 and large.json()["error"]["code"] == "AUDIO_TOO_LARGE"

        # 正常转写：空白合并、截断到 500 字
        monkeypatch.setattr(speech, "_complete_transcribe", lambda settings, audio, ext, mime, filename: "  周末想在北京周边\n\n徒步半天，新手，预算 500  ")
        ok = client.post("/api/agent/transcribe", files=files, data={"durationMs": "3200"}, headers=headers)
        assert ok.status_code == 200, ok.text
        body = ok.json()
        assert body["text"] == "周末想在北京周边 徒步半天，新手，预算 500" and body["language"] == "zh"
        assert body["model"] == "test-asr" and body["provider"] == "deepseek-asr" and body["durationMs"] == 3200
        monkeypatch.setattr(speech, "_complete_transcribe", lambda settings, audio, ext, mime, filename: "测" * 700)
        long_text = client.post("/api/agent/transcribe", files=files, data={"durationMs": "4000"}, headers=headers)
        assert len(long_text.json()["text"]) == 500

        # 空结果 / 纯标点 → 422 ASR_NO_SPEECH
        monkeypatch.setattr(speech, "_complete_transcribe", lambda *a: "。。。")
        silent = client.post("/api/agent/transcribe", files=files, data={"durationMs": "2000"}, headers=headers)
        assert silent.status_code == 422 and silent.json()["error"]["code"] == "ASR_NO_SPEECH"

        # 超时 → 502 ASR_FAILED
        def boom(*_args):
            raise TimeoutError("timeout")

        monkeypatch.setattr(speech, "_complete_transcribe", boom)
        failed = client.post("/api/agent/transcribe", files={"audio": ("voice.mp4", MP4, "audio/mp4")}, data={"durationMs": "2000"}, headers=headers)
        assert failed.status_code == 502 and failed.json()["error"]["code"] == "ASR_FAILED"

        # 限流：同一 owner 每分钟 10 次（此前已占用 4 次，再补 8 次必触发 429）
        monkeypatch.setattr(speech, "_complete_transcribe", lambda *a: "测试语音")
        codes = [client.post("/api/agent/transcribe", files=files, data={"durationMs": "1500"}, headers=headers).status_code for _ in range(8)]
        assert 429 in codes
    finally:
        settings.asr_model, settings.asr_api_key, settings.asr_timeout_seconds = old


def test_media_not_persisted_to_disk(client, monkeypatch, reset_limiters):
    from app.services import vision, speech
    import os
    from pathlib import Path

    account = register(client, "privacy@example.com")
    headers = auth(account["token"])
    old = vision_settings(client, "test-vision", "test-key")
    settings = client.app_settings
    old_asr = (settings.asr_model, settings.asr_api_key)
    settings.asr_model, settings.asr_api_key = "test-asr", "test-key"
    try:
        monkeypatch.setattr(vision, "_complete_vision", lambda *a: '{"items":[{"name":"徒步鞋","category":"鞋靴","confidence":0.9}]}')
        monkeypatch.setattr(speech, "_complete_transcribe", lambda *a: "测试语音")
        marker = b"UNIQUE_PRIVACY_MARKER_9911"
        assert client.post("/api/agent/gear-scan", files={"image": ("m.jpg", JPEG + marker, "image/jpeg")}, headers=headers).status_code == 200
        assert client.post("/api/agent/transcribe", files={"audio": ("m.webm", WEBM + marker, "audio/webm")}, data={"durationMs": "1000"}, headers=headers).status_code == 200
        data_dir = Path(settings.data_dir)
        for path in data_dir.rglob("*"):
            if path.is_file():
                assert marker not in path.read_bytes(), f"媒体内容被写入磁盘：{path}"
    finally:
        restore_vision(client, old)
        settings.asr_model, settings.asr_api_key = old_asr
