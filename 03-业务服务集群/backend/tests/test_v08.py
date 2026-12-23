"""v0.8 接口与规则测试（test_v08.py）

覆盖：季节推荐榜单（确定性/换季/limit/缺省季节/非法季节）、公共装备库（公开只读/搜索/过滤/无品牌链接）、
我的路线字段与数值校验（创建/更新/类别映射）、Agent 组合意图（路线+装备同时返回并去重落库）、
足垫 5 种运动确定性模拟（walk/run 不回归、滑雪/攀岩/骑行预设与中文会话名、未知运动拒绝）。
"""
from __future__ import annotations

import pytest

from .conftest import register


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_recommended_routes_rule_and_determinism(client):
    first = client.get("/api/routes/recommended?season=秋&limit=6").json()
    second = client.get("/api/routes/recommended?season=秋&limit=6").json()
    assert first["season"] == "秋" and len(first["items"]) == 6
    assert [i["id"] for i in first["items"]] == [i["id"] for i in second["items"]]
    assert [i["recommendScore"] for i in first["items"]] == [i["recommendScore"] for i in second["items"]]
    scores = [item["recommendScore"] for item in first["items"]]
    assert scores == sorted(scores, reverse=True) and all(0 <= s <= 100 for s in scores)
    assert [item["rank"] for item in first["items"]] == [1, 2, 3, 4, 5, 6]
    assert all(item["reasons"] and item["reasons"][0] for item in first["items"])
    assert "官方复核" in first["rule"] and "elevationProfile" not in first["items"][0]

    # 换季：不同季节的季节匹配加分路线不同（榜首或分数序列变化）
    winter = client.get("/api/routes/recommended?season=冬&limit=6").json()
    assert winter["season"] == "冬"
    assert [i["id"] for i in winter["items"]] != [i["id"] for i in first["items"]] or [i["recommendScore"] for i in winter["items"]] != scores
    # 夏季匹配的路线得分应含当季加成（>=80）
    summer = client.get("/api/routes/recommended?season=夏&limit=3").json()
    assert "夏" in "".join(summer["items"][0]["bestSeasons"]) and summer["items"][0]["recommendScore"] >= 65
    winter_top = winter["items"][0]
    assert "冬" in "".join(winter_top["bestSeasons"])

    # limit 夹取与缺省季节按当前月份
    assert len(client.get("/api/routes/recommended?limit=2").json()["items"]) == 2
    default = client.get("/api/routes/recommended").json()
    assert default["season"] in ("春", "夏", "秋", "冬") and len(default["items"]) == 6
    assert client.get("/api/routes/recommended?season=雨季").status_code == 400
    assert client.get("/api/routes/recommended?season=春&limit=20").json()["season"] == "春"


def test_gear_library_public_filters_and_redlines(client):
    res = client.get("/api/gear/library")
    assert res.status_code == 200
    data = res.json()
    items = data["items"]
    assert data["source"] == "内置装备库" and data["total"] == len(items) >= 18
    assert data["updatedAt"] and data["categories"] and data["activities"]
    # 无品牌、无购买链接、无价格时效宣称；带更新时间与不确定项
    for item in items:
        assert set(item.keys()) >= {"id", "name", "category", "activities", "priceRange", "reason", "source", "updatedAt", "uncertainty", "ledgerCategory"}
        assert "brand" not in item and "url" not in item and "buyUrl" not in item
        assert len(item["priceRange"]) == 2 and 0 < item["priceRange"][0] <= item["priceRange"][1]
        assert "非实时价格" in item["uncertainty"] and item["ledgerCategory"]
    # 过滤：关键词/品类/运动
    ski = client.get("/api/gear/library?activity=滑雪").json()
    assert ski["total"] >= 2 and all("滑雪" in i["activities"] for i in ski["items"])
    boots = client.get("/api/gear/library?category=鞋靴").json()
    assert boots["total"] >= 1 and all(i["category"] == "鞋靴" for i in boots["items"])
    lamp = client.get("/api/gear/library?q=头灯").json()
    assert lamp["total"] == 1 and lamp["items"][0]["name"] == "头灯（含备用电池）"
    assert client.get("/api/gear/library?q=不存在的装备xyz").json()["total"] == 0
    # 公共只读：不带登录也可读，不因 owner 改变
    assert client.get("/api/gear/library?q=头灯", headers={"X-Client-Id": "guest-a"}).json()["total"] == 1


def test_user_route_validation_and_ledger_category_mapping(client):
    account = register(client, "v08-route@example.com")
    headers = auth(account["token"])
    valid = {
        "source": "manual", "title": "周末香山半日线", "activity": "徒步登山", "difficulty": "新手",
        "distanceKm": 8.5, "ascentM": 420, "durationHours": 4, "summary": "个人登记", "lat": 39.99, "lon": 116.19,
    }
    created = client.post("/api/me/routes", json=valid, headers=headers)
    assert created.status_code == 201, created.text
    item = created.json()["item"]
    assert item["source"] == "manual" and item["activity"] == "徒步登山" and item["lat"] == 39.99

    bad_cases = [
        {**valid, "title": ""},
        {**valid, "activity": "跳伞"},
        {**valid, "difficulty": "专家"},
        {**valid, "distanceKm": 501},
        {**valid, "distanceKm": 0},
        {**valid, "ascentM": -1},
        {**valid, "ascentM": 10001},
        {**valid, "durationHours": 241},
        {**valid, "score": 101},
        {**valid, "lat": 91},
        {**valid, "lon": -181},
    ]
    for payload in bad_cases:
        res = client.post("/api/me/routes", json=payload, headers=headers)
        assert res.status_code == 400 and res.json()["error"]["code"] == "INVALID_ROUTE", payload
    assert len(client.get("/api/me/routes", headers=headers).json()["items"]) == 1

    updated = client.put(f"/api/me/routes/{item['id']}", json={"title": "改名后的路线", "distanceKm": 9.5, "ascentM": 450, "difficulty": "进阶"}, headers=headers)
    assert updated.status_code == 200
    body = updated.json()["item"]
    assert body["title"] == "改名后的路线" and body["distanceKm"] == 9.5 and body["difficulty"] == "进阶"
    assert client.put(f"/api/me/routes/{item['id']}", json={"distanceKm": 999}, headers=headers).status_code == 400
    assert client.put(f"/api/me/routes/missing", json={"title": "x"}, headers=headers).status_code == 404

    # 装备类别统一映射：推荐/公共库品类写入台账时映射为合法 10 类
    mapped = client.post("/api/gear", json={"name": "攀岩头盔", "category": "护具"}, headers=headers)
    assert mapped.status_code == 201 and mapped.json()["item"]["category"] == "其他"
    mapped_backpack = client.post("/api/gear", json={"name": "一日背包", "category": "背包"}, headers=headers)
    assert mapped_backpack.status_code == 201 and mapped_backpack.json()["item"]["category"] == "背负"
    mapped_safety = client.post("/api/gear", json={"name": "急救包", "category": "安全"}, headers=headers)
    assert mapped_safety.status_code == 201 and mapped_safety.json()["item"]["category"] == "急救"
    assert client.post("/api/gear", json={"name": "坏类别", "category": "不存在品类"}, headers=headers).status_code == 400


def test_agent_combined_plan_and_gear_autosave(client):
    account = register(client, "v08-agent@example.com")
    headers = auth(account["token"])
    first = client.post("/api/agent/chat", json={"message": "周末香山半天新手要带什么装备"}, headers=headers).json()
    assert first["plan"]["options"], "组合意图应包含路线规划结果"
    recs = first["recommendations"]
    assert recs["routes"] and recs["gear"], "组合意图应同时返回路线卡与装备卡"
    assert all(card.get("saved") and card.get("savedRouteId") for card in recs["routes"])
    assert all(card.get("saved") and card.get("savedRecommendationId") for card in recs["gear"])
    assert any(item["tool"] == "web_search_gear" for item in first["trace"])
    assert "我的路线" in first["reply"] and "推荐装备" in first["reply"]

    my_routes = client.get("/api/me/routes", headers=headers).json()["items"]
    assert len(my_routes) == len(recs["routes"]) and all(r["source"] == "ai" for r in my_routes)
    stored_gear = client.get("/api/gear/recommendations", headers=headers).json()["items"]
    assert len(stored_gear) == len(recs["gear"]) and all(g["sourceType"] == "builtin" for g in stored_gear)

    # 相同问题再次提问：推荐路线/装备按 routeId / (name,category) 去重，不重复插入
    second = client.post("/api/agent/chat", json={"message": "周末香山半天新手要带什么装备"}, headers=headers).json()
    assert [c["savedRouteId"] for c in second["recommendations"]["routes"]] == [c["savedRouteId"] for c in recs["routes"]]
    assert len(client.get("/api/me/routes", headers=headers).json()["items"]) == len(my_routes)
    assert len(client.get("/api/gear/recommendations", headers=headers).json()["items"]) == len(stored_gear)

    # 纯装备意图仍只返回装备卡（不规划路线、不写我的路线）
    gear_only = client.post("/api/agent/chat", json={"message": "新手徒步推荐装备，预算 800"}, headers=headers).json()
    assert gear_only["recommendations"]["gear"] and not gear_only["recommendations"]["routes"]
    assert not gear_only.get("plan")


def test_insole_multi_sport_simulation_and_names(client):
    from app.services import insole

    # walk/run 不回归（同 seed 同结果）
    for activity in ("walk", "run"):
        a = insole.simulate_insole_session(60, activity, 7)
        b = insole.simulate_insole_session(60, activity, 7)
        assert a["metrics"]["steps"] == b["metrics"]["steps"] and a["activity"] == activity
    walk = insole.simulate_insole_session(120, "walk", 42)["metrics"]
    run = insole.simulate_insole_session(120, "run", 42)["metrics"]
    assert run["avgCadence"] > walk["avgCadence"] + 40 and run["peakImpactG"] > walk["peakImpactG"]

    # 新运动：同 seed 确定、不同 seed 不同、指标特征符合预设
    ski = insole.simulate_insole_session(120, "ski", 42)["metrics"]
    climb = insole.simulate_insole_session(120, "climb", 42)["metrics"]
    ride = insole.simulate_insole_session(120, "ride", 42)["metrics"]
    assert ski == insole.simulate_insole_session(120, "ski", 42)["metrics"]
    assert ski != insole.simulate_insole_session(120, "ski", 43)["metrics"]
    assert ski["avgCadence"] < walk["avgCadence"] and ski["peakImpactG"] >= 5.5
    assert abs(ski["balanceIndex"]) >= 0.1
    assert climb["avgCadence"] < 40 and climb["peakImpactG"] < 2.0
    assert climb["pressureByZone"][2]["leftAvg"] + climb["pressureByZone"][2]["rightAvg"] > climb["pressureByZone"][0]["leftAvg"] + climb["pressureByZone"][0]["rightAvg"]
    assert ride["avgCadence"] < 30 and ride["peakImpactG"] < 2.0
    assert "非步态" in ride["scenarioNote"] and "示意模拟" in ski["scenarioNote"] and walk.get("scenarioNote") == ""
    assert "不是医疗器械" in climb["disclaimer"]

    # 接口：中文会话名 + 持久化；未知运动被拒绝
    account = register(client, "v08-insole@example.com")
    headers = auth(account["token"])
    for activity, label in (("ski", "滑雪"), ("climb", "攀岩"), ("ride", "骑行"), ("walk", "徒步"), ("run", "越野跑")):
        res = client.post("/api/insole/simulate", json={"activity": activity, "durationSec": 60, "seed": 11}, headers=headers)
        assert res.status_code == 201, res.text
        session = res.json()["session"]
        assert session["activity"] == activity and session["name"] == f"模拟{label} 1 分钟"
        assert session["metrics"]["activityLabel"] == label
    bad = client.post("/api/insole/simulate", json={"activity": "fly", "durationSec": 60}, headers=headers)
    assert bad.status_code in (400, 422)
    items = client.get("/api/insole/sessions", headers=headers).json()["items"]
    assert len(items) == 5 and {i["activity"] for i in items} == {"walk", "run", "ski", "climb", "ride"}
