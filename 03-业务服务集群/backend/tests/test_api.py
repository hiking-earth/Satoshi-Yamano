"""FastAPI 接口与 Agent 冒烟测试（test_api.py）。"""
from __future__ import annotations

from .conftest import register


def test_health_meta_and_platforms(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["version"] == "v0.0.3" and health.json()["stage"] == "test"
    assert "cs" in health.headers.get("content-security-policy", "").lower() or "default-src" in health.headers.get("content-security-policy", "")
    meta = client.get("/api/meta").json()
    assert meta["name"] == "山野智途"
    assert meta["routeCount"] >= 10
    assert meta["auth"]["emailVerification"] is True
    assert {"h5", "desktop", "app", "mp-weixin"} <= set(meta["platforms"].keys())
    assert "planner" in meta["platforms"]["mp-weixin"]["features"]
    assert meta["technology"]["frontend"].startswith("uni-app")
    assert meta["technology"]["backend"].startswith("FastAPI")
    platform = client.get("/api/platforms/mp-weixin").json()
    assert platform["platform"]["globe"] == "3d-canvas-lite"
    assert client.get("/api/platforms/unknown").status_code == 404


def test_routes_and_plan_offline_weather(client):
    routes = client.get("/api/routes").json()["routes"]
    assert len(routes) >= 10 and all(item["id"] and item["name"] for item in routes)
    detail = client.get("/api/routes/songshan-sanhuangzhai").json()["route"]
    assert len(detail["elevationProfile"]) >= 4 and detail["track"]
    assert client.get("/api/routes/nope").json()["error"]["code"] == "ROUTE_NOT_FOUND"

    parsed = client.post("/api/brief/parse", json={"text": "周末去嵩山徒步，新手"}).json()
    assert parsed["brief"]["activity"] == "徒步登山"
    assert any(item["field"] == "party" for item in parsed["followUps"])

    plan = client.post("/api/plan", json={"activity": "徒步登山", "hours": 8, "fitness": "进阶", "date": "2026-10-01", "party": "朋友", "ownedGear": ["鞋靴"], "emergencyContact": "李四 13900000000"})
    assert plan.status_code == 200
    payload = plan.json()
    assert payload["version"] == "v0.0.3"
    assert len(payload["options"]) >= 2
    assert payload["weather"]["available"] is False and "离线" in payload["weather"]["reason"]
    assert payload["ai"]["mode"] == "rule-engine" and payload["ai"]["enabled"] is False
    assert payload["options"][0]["emergencyCard"]["contact"] == "李四 13900000000"


def test_gear_trips_insole_crud_with_account(client):
    account = register(client, "user1@example.com")
    headers = {"Authorization": f"Bearer {account['token']}"}

    gear = client.post("/api/gear", json={"name": "测试徒步鞋", "category": "鞋靴", "purchasePrice": 800, "uses": 10, "distanceKm": 700}, headers=headers)
    assert gear.status_code == 201
    item = gear.json()["item"]
    assert item["health"]["level"] == "建议更换" and item["metrics"]["costPerUse"] == 80
    patched = client.patch(f"/api/gear/{item['id']}", json={"uses": 20}, headers=headers).json()["item"]
    assert patched["metrics"]["costPerUse"] == 40
    assert client.delete(f"/api/gear/{item['id']}", headers=headers).json()["ok"] is True
    assert client.post("/api/gear", json={"name": "", "category": "鞋靴"}).json()["error"]["code"] == "INVALID_GEAR"

    trip = client.post("/api/trips", json={
        "title": "国庆嵩山行", "routeId": "songshan-sanhuangzhai", "routeName": "嵩山三皇寨—少林寺穿越",
        "date": "2026-10-01", "plan": {"distanceKm": 12, "ascentM": 760, "durationHours": 6, "difficulty": "进阶"},
    }, headers=headers)
    assert trip.status_code == 201
    trip_id = trip.json()["trip"]["id"]
    updated = client.patch(f"/api/trips/{trip_id}", json={"status": "completed", "actual": {"distanceKm": 11.2, "durationHours": 7.5}, "feedback": {"comfort": 4}}, headers=headers).json()
    assert updated["trip"]["status"] == "completed"
    assert any("返程余量" in line for line in updated["trip"]["report"]["suggestions"])
    assert client.get("/api/trips", headers=headers).json()["items"]
    assert client.delete(f"/api/trips/{trip_id}", headers=headers).json()["ok"] is True

    sim = client.post("/api/insole/simulate", json={"activity": "walk", "durationSec": 120, "seed": 7}, headers=headers)
    assert sim.status_code == 201
    metrics = sim.json()["session"]["metrics"]
    assert metrics["steps"] > 150 and len(metrics["pressureByZone"]) == 4
    assert "不是医疗器械" in metrics["disclaimer"]
    frames = [{"seq": 0, "ts": 1, "activity": "walk", "steps": 2, "pressure": {"left": [100, 50, 80, 20], "right": [100, 50, 80, 20]}, "impactG": 2.2, "contactMs": 250}]
    ingested = client.post("/api/insole/sessions", json={"name": "标定测试", "frames": frames}, headers=headers)
    assert ingested.status_code == 201 and ingested.json()["session"]["metrics"]["balanceIndex"] == 0
    assert len(client.get("/api/insole/sessions", headers=headers).json()["items"]) == 2


def test_error_shapes_and_agent(client):
    bad = client.post("/api/plan", content="{bad", headers={"Content-Type": "application/json"})
    assert bad.status_code == 400 and bad.json()["error"]["code"] in ("INVALID_REQUEST", "INVALID_JSON")
    assert client.get("/api/nope").status_code == 404
    assert client.get("/api/weather").status_code == 400

    plan_reply = client.post("/api/agent/chat", json={"message": "周末想去嵩山徒步，我是新手，和朋友一起"})
    assert plan_reply.status_code == 200
    body = plan_reply.json()
    assert body["mode"] == "rule-agent"
    assert any(item["tool"] == "build_plan" for item in body["trace"])
    assert "嵩山" in body["reply"]
    assert body["plan"]["options"]

    insole_reply = client.post("/api/agent/chat", json={"message": "帮我解释一下足垫平衡指数和疲劳提示"}).json()
    assert any(item["tool"] == "insole_simulate" for item in insole_reply["trace"])
    assert "不是医疗器械" in insole_reply["reply"]

    weather_reply = client.post("/api/agent/chat", json={"message": "查一下武功山天气"}).json()
    assert any(item["tool"] == "fetch_weather" for item in weather_reply["trace"])
    assert "武功山" in weather_reply["reply"]
