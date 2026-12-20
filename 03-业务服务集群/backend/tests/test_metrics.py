"""足垫指标与装备账本测试（test_metrics.py）。"""
from __future__ import annotations

import pytest

from app.services.insole import compute_insole_metrics, simulate_insole_session
from app.services.ledger import build_trip_report, enrich_gear, sanitize_gear_input


def test_balance_index_formula():
    frames = [
        {"seq": 0, "ts": 1000, "activity": "walk", "steps": 2, "pressure": {"left": [100, 50, 80, 20], "right": [50, 25, 40, 10]}, "impactG": 2.5, "contactMs": 260},
        {"seq": 1, "ts": 2000, "activity": "walk", "steps": 2, "pressure": {"left": [100, 50, 80, 20], "right": [50, 25, 40, 10]}, "impactG": 2.7, "contactMs": 280},
    ]
    metrics = compute_insole_metrics(frames)
    # 左总和 500，右总和 250 → BI = 250/750 ≈ 0.333
    assert metrics["balanceIndex"] == 0.333
    assert metrics["loadShare"] == {"left": 66.7, "right": 33.3}
    assert metrics["steps"] == 4
    assert metrics["avgCadence"] == 120
    assert metrics["avgContactMs"] == 270
    assert metrics["peakImpactG"] == 2.7
    assert metrics["frames"] == 2
    assert any("左右负荷差异偏大" in hint for hint in metrics["hints"])
    assert "不是医疗器械" in metrics["disclaimer"]


def test_simulate_deterministic_and_fatigue_hint():
    a = simulate_insole_session(300, "walk", 42)
    b = simulate_insole_session(300, "walk", 42)
    assert len(a["frames"]) == 300
    assert a["metrics"]["steps"] == b["metrics"]["steps"]
    assert a["metrics"]["balanceIndex"] == b["metrics"]["balanceIndex"]
    assert 400 < a["metrics"]["steps"] < 650
    assert 90 < a["metrics"]["avgCadence"] < 120
    assert len(a["metrics"]["pressureByZone"]) == 4
    assert a["metrics"]["cadenceChangePct"] < 0
    assert a["metrics"]["hints"]


def test_run_cadence_higher_than_walk():
    walk = simulate_insole_session(120, "walk")["metrics"]
    run = simulate_insole_session(120, "run")["metrics"]
    assert run["avgCadence"] > walk["avgCadence"] + 40
    assert run["avgContactMs"] < walk["avgContactMs"]


def test_invalid_frames_rejected():
    with pytest.raises(ValueError):
        compute_insole_metrics([])
    with pytest.raises(ValueError):
        compute_insole_metrics([{"pressure": {"left": [1, 2], "right": [1, 2]}}])


def test_gear_ledger_metrics_and_health():
    shoes = enrich_gear({"name": "徒步鞋", "category": "鞋靴", "purchasePrice": 600, "uses": 20, "distanceKm": 700})
    assert shoes["metrics"]["costPerUse"] == 30
    assert shoes["metrics"]["costPerKm"] == 0.86
    assert shoes["health"]["level"] == "建议更换"
    socks = enrich_gear({"name": "匹配袜", "category": "匹配袜", "purchasePrice": 39, "washCount": 32})
    assert socks["health"]["level"] == "关注"
    lamp = enrich_gear({"name": "头灯", "category": "照明", "purchasePrice": 100, "uses": 0})
    assert lamp["metrics"]["costPerUse"] is None
    assert lamp["health"]["level"] == "良好"


def test_gear_input_validation():
    with pytest.raises(ValueError, match="装备名称不能为空"):
        sanitize_gear_input({"name": ""})
    with pytest.raises(ValueError, match="装备类别无效"):
        sanitize_gear_input({"name": "x", "category": "不存在"})
    cleaned = sanitize_gear_input({"name": "鞋", "category": "鞋靴", "purchasePrice": -10, "notes": "n" * 500})
    assert cleaned["purchasePrice"] == 0
    assert len(cleaned["notes"]) == 300


def test_trip_report_compares_plan_and_actual():
    report = build_trip_report({
        "status": "completed",
        "plan": {"distanceKm": 10, "durationHours": 4},
        "actual": {"distanceKm": 8.5, "durationHours": 5.2},
        "gearUsed": ["a", "b"],
        "feedback": {"issue": "补给不足", "comfort": 2},
    })
    assert any("少 1.5 km" in line for line in report["lines"])
    assert any("返程余量" in item for item in report["suggestions"])
    assert any("舒适度偏低" in item for item in report["suggestions"])
    assert any("已记录本次问题" in item for item in report["suggestions"])
