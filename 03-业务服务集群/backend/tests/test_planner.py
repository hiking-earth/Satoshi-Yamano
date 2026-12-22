"""规划与装备规则测试（test_planner.py）：自然语言解析、评分、三套方案、装备缺口与检查单。"""
from __future__ import annotations

from app.data import get_routes
from app.services.gear import build_gear_list
from app.services.planner import (
    build_checklist, build_emergency_card, build_follow_ups, build_plan,
    normalize_brief, parse_brief_text, recommend_routes, score_route, season_of,
)


def test_parse_brief_text_weekend_songshan():
    parsed = parse_brief_text("周末想去嵩山徒步，我是新手，和朋友一起，预算500")
    draft = parsed["draft"]
    assert draft["activity"] == "徒步登山"
    assert draft["hours"] == 16
    assert draft["fitness"] == "新手"
    assert draft["party"] == "朋友"
    assert draft["budget"] == 500
    assert "嵩山" in draft["placeHints"]
    assert len(parsed["hints"]) >= 4


def test_explicit_duration_overrides_weekend():
    for text, hours in [("周末徒步半天", 4), ("周末一天", 8), ("周末半日走3小时", 3)]:
        parsed = parse_brief_text(text)
        assert parsed["draft"]["hours"] == hours
        assert sum(hint.startswith("时长识别") for hint in parsed["hints"]) == 1


def test_normalize_brief_safe_fallback_and_followups():
    brief = normalize_brief({"activity": "未知运动", "hours": -3, "fitness": "超人", "date": "2026-13-99", "ownedGear": ["鞋靴", 123, "鞋靴"]})
    assert brief["activity"] in ("不限", "")
    assert brief["hours"] is None
    assert brief["fitness"] == ""
    assert brief["date"] == ""
    assert brief["ownedGear"] == ["鞋靴", "123"]
    fields = {item["field"] for item in build_follow_ups(brief)}
    assert {"activity", "hours", "fitness"} <= fields


def test_season_and_score_boundaries():
    assert season_of("2026-04-01") == "春"
    assert season_of("2026-07-15") == "夏"
    assert season_of("2026-10-01") == "秋"
    assert season_of("2026-01-01") == "冬"
    route = next(r for r in get_routes() if r["id"] == "songshan-sanhuangzhai")
    brief = normalize_brief({"activity": "徒步登山", "hours": 8, "fitness": "进阶", "date": "2026-10-01", "riskTolerance": "均衡"})
    scored = score_route(route, brief)
    assert scored["breakdown"]["fitness"] == 25
    assert scored["breakdown"]["time"] == 25
    assert scored["breakdown"]["season"] == 15
    assert 80 < scored["score"] <= 100
    assert len(scored["reasons"]) >= 4


def test_recommend_three_roles_with_details():
    plan = build_plan({"activity": "徒步登山", "hours": 8, "fitness": "新手", "date": "2026-10-01", "party": "朋友"})
    options = plan["options"]
    assert len(options) >= 2
    roles = [option["role"] for option in options]
    assert "稳妥方案" in roles
    assert "挑战方案" in roles or "保底撤退方案" in roles
    for option in options:
        assert 0 <= option["score"] <= 100
        assert set(option["breakdown"].keys()) == {"fitness", "time", "season", "risk", "support"}
        assert option["reasons"] and option["source"]["label"] and option["updatedAt"]
        assert len(option["gear"]["items"]) > 0
        assert len(option["checklist"]) == 10
        assert "不替代专业救援" in option["emergencyCard"]["boundary"]
    steady = next(option for option in options if option["role"] == "稳妥方案")
    assert steady["route"]["difficulty"] != "挑战"


def test_place_filter():
    result = recommend_routes(normalize_brief({"query": "想去嵩山徒步，一天，进阶", "hours": 8, "fitness": "进阶"}))
    assert result["options"]
    assert all("嵩山" in option["route"]["name"] for option in result["options"])
    assert "放宽目的地" in result["note"]


def test_preliminary_plan_with_followups():
    plan = build_plan({})
    assert plan["preliminary"] is True
    assert len(plan["followUps"]) >= 3
    assert len(plan["boundaries"]) >= 4
    assert any(item["key"] == "fitness" and item["value"] == "未填写" for item in plan["conditions"])


def test_gear_list_owned_priority_budget():
    route = next(r for r in get_routes() if r["id"] == "songshan-sanhuangzhai")
    brief = normalize_brief({"activity": "徒步登山", "hours": 8, "fitness": "新手", "ownedGear": ["鞋靴", "照明", "急救"]})
    gear = build_gear_list(route, brief)
    shoes = next(item for item in gear["items"] if item["id"] == "hiking-shoes")
    assert shoes["owned"] is True
    assert all(not gap["owned"] and gap["necessity"] != "可选" for gap in gear["gaps"])
    priorities = [gap["priority"] for gap in gear["gaps"]]
    assert priorities == sorted(priorities) and priorities[0] == 1
    assert gear["summary"]["estimatedCost"]["low"] <= gear["summary"]["estimatedCost"]["high"]
    assert gear["summary"]["owned"] >= 3


def test_checklist_and_emergency_card():
    route = get_routes()[0]
    checklist = build_checklist(route)
    assert len(checklist) == 10
    assert all(item["id"] and item["detail"] and item["done"] is False for item in checklist)
    card = build_emergency_card(route, normalize_brief({"emergencyContact": "张三 13800000000"}))
    assert card["contact"] == "张三 13800000000"
    assert f"{route['distanceKm']} km" in card["planSummary"]
    assert card["nearestRescue"]["phone"]
