"""装备账本与行程报告规则（ledger.py）

职责：装备成本指标（次均成本 / 每公里成本）与健康/更换提示；行程“计划 vs 实际”复盘报告。
说明：仅给建议等级与依据，不做强制结论；报告不构成安全承诺或医疗建议。
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .gear import GEAR_CATEGORIES


def _non_negative(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return number if number >= 0 and number == number and number not in (float("inf"),) else 0.0


def sanitize_gear_input(body: dict[str, Any], partial: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if not partial or "name" in body:
        name = str(body.get("name") or "").strip()[:80]
        if not name:
            raise ValueError("装备名称不能为空")
        out["name"] = name
    if "category" in body and body.get("category") is not None:
        category = str(body.get("category") or "").strip()
        if category not in GEAR_CATEGORIES:
            raise ValueError("装备类别无效")
        out["category"] = category
    elif not partial:
        out["category"] = "其他"
    for key, limit in (("brand", 60), ("size", 30), ("purchaseDate", 10), ("notes", 300)):
        if key in body and body.get(key) is not None:
            out[key] = str(body.get(key)).strip()[:limit]
    for key in ("purchasePrice", "uses", "distanceKm", "washCount"):
        if key in body and body.get(key) is not None:
            out[key] = _non_negative(body.get(key))
    return out


def enrich_gear(raw: dict[str, Any]) -> dict[str, Any]:
    price = _non_negative(raw.get("purchasePrice"))
    uses = _non_negative(raw.get("uses"))
    distance = _non_negative(raw.get("distanceKm"))
    wash = _non_negative(raw.get("washCount"))
    cost_per_use = round(price / uses, 2) if uses > 0 else None
    cost_per_km = round(price / distance, 2) if distance > 0 else None
    category = raw.get("category")
    level, text = "良好", "暂无更换信号，继续保持记录。"
    if category == "鞋靴":
        if distance >= 650:
            level, text = "建议更换", "累计里程已达中底缓震常见衰减区间（约 600–800 km），建议检查鞋底与缓震并考虑更换。"
        elif distance >= 450:
            level, text = "关注", "累计里程接近中底衰减观察区（建议每 100–150 km 检查一次鞋底磨损与缓震）。"
    elif category == "鞋垫":
        if uses >= 100:
            level, text = "建议更换", "累计使用次数较多，建议检查压力传递与表面磨损，必要时更换鞋垫面层。"
        elif uses >= 70:
            level, text = "关注", "使用次数接近建议检查节点，请结合足垫数据关注压力与左右平衡变化。"
    elif category == "匹配袜":
        if wash >= 45:
            level, text = "建议更换", "洗涤次数较多，袜底减薄会影响压力传递，建议按耗材周期更换。"
        elif wash >= 30:
            level, text = "关注", "建议检查袜底厚度、防滑点与弹性，洗涤后可与新袜对比手感。"
    elif uses >= 200:
        level, text = "关注", "使用频次较高，请定期检查功能与安全状态。"
    return {
        **raw,
        "purchasePrice": price,
        "uses": uses,
        "distanceKm": distance,
        "washCount": wash,
        "metrics": {"costPerUse": cost_per_use, "costPerKm": cost_per_km, "totalCost": price},
        "health": {"level": level, "text": text},
    }


def build_trip_report(trip: dict[str, Any]) -> dict[str, Any]:
    actual = trip.get("actual") or {}
    plan = trip.get("plan") or {}
    lines: list[str] = []
    try:
        if plan.get("distanceKm") is not None and actual.get("distanceKm") is not None:
            diff = round(float(actual["distanceKm"]) - float(plan["distanceKm"]), 1)
            lines.append(f"里程：计划 {float(plan['distanceKm']):g} km，实际 {float(actual['distanceKm']):g} km（{'多' if diff >= 0 else '少'} {abs(diff):g} km）。")
        if plan.get("durationHours") is not None and actual.get("durationHours") is not None:
            lines.append(f"耗时：计划约 {float(plan['durationHours']):g} h，实际约 {float(actual['durationHours']):g} h。")
    except (TypeError, ValueError):
        pass
    lines.append(f"状态：{'已完成' if trip.get('status') == 'completed' else '计划中'}；装备使用记录 {len(trip.get('gearUsed') or [])} 件。")

    suggestions: list[str] = []
    feedback = trip.get("feedback") or {}
    try:
        if actual.get("durationHours") is not None and plan.get("durationHours") is not None:
            if float(actual["durationHours"]) > float(plan["durationHours"]) * 1.2:
                suggestions.append("实际耗时明显长于计划：下次预留更充裕的返程余量，或选择更短路线。")
    except (TypeError, ValueError):
        pass
    if feedback.get("issue"):
        suggestions.append("已记录本次问题：建议在下次出发检查单中重点核对相关装备与路段。")
    if feedback.get("comfort") is not None:
        try:
            if float(feedback["comfort"]) <= 2:
                suggestions.append("足部舒适度偏低：检查鞋靴尺码、袜层搭配与鞋垫状态，必要时更换耗材。")
        except (TypeError, ValueError):
            pass
    if not suggestions:
        suggestions.append("本次计划与执行基本一致，继续保持行前检查与记录习惯。")
    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "lines": lines,
        "suggestions": suggestions,
        "boundary": "报告为个人复盘参考，不构成安全承诺或医疗建议。",
    }
