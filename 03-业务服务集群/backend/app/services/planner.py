"""规划引擎（planner.py）

职责：把用户输入（结构化条件或自然语言）规范化为决策条件，基于路线库做五维可解释评分
（体能 25 / 时间 25 / 季节 15 / 风险 20 / 补给与下撤 15），输出稳妥 / 挑战 / 保底撤退三套方案，
并生成追问、出发检查单与应急卡片；规则引擎负责安全底线，LLM 不得绕过。
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from ..data import get_activities, get_routes
from .gear import build_gear_list

FITNESS_RANK = {"新手": 1, "进阶": 2, "挑战": 3}
RISK_SCORE = {
    "保守": {"低": 20, "中": 12, "高": 3},
    "均衡": {"低": 20, "中": 16, "高": 6},
    "进取": {"低": 18, "中": 18, "高": 12},
}
ACTIVITY_PATTERNS = [
    (r"越野跑|trail\s*run|跑山", "越野跑"),
    (r"徒步|登山|爬山|穿越|hiking", "徒步登山"),
    (r"骑行|骑车|单车|cycling", "骑行"),
    (r"滑雪|单板|双板|ski", "滑雪"),
    (r"自驾|开车|公路旅行", "自驾"),
    (r"攀岩|岩场|climb", "攀岩"),
    (r"冲浪|潜水|水上|桨板|皮划艇", "水上"),
]
PLACE_WORDS = ["嵩山", "三皇寨", "少林寺", "武功山", "金顶", "莫干山", "香山", "植物园", "麦理浩径", "西贡", "千岛湖", "崇礼", "太舞", "折多山", "康定", "阳朔", "日月湾", "万宁"]
SHORT_PLACES = ["嵩山", "武功山", "莫干山", "香山", "麦理浩径", "千岛湖", "崇礼", "折多山", "阳朔", "日月湾"]

BOUNDARY_NOTES = [
    "本平台是行前规划与安全辅助工具，不是导航、专业向导或救援机构，不构成通行许可或安全承诺。",
    "路线开放状态、预约、封路、天气与高风险信息必须由用户出发前向属地管理方、景区和气象部门再次核实。",
    "AI 生成的路线、装备与建议由规则引擎校验兜底；信息不足时仅提供初步方案并标注不确定项。",
    "装备清单为通用规则参考；高风险运动（攀岩、滑雪、水上、高原自驾）须遵循专业人员与场地规则。",
    "数据来源与更新时间随每条路线展示；演示数据不应当作实时官方结论。",
]


def _text(value: Any, max_len: int = 80) -> str:
    return str(value).strip()[:max_len] if value is not None else ""


def _number(value: Any, minimum: float, maximum: float) -> float | None:
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if minimum < number <= maximum else None


def season_of(date_str: str = "") -> str:
    month = int(date_str[5:7]) if re.match(r"^\d{4}-\d{2}-\d{2}$", date_str or "") else datetime.now().month
    if 3 <= month <= 5:
        return "春"
    if 6 <= month <= 8:
        return "夏"
    if 9 <= month <= 11:
        return "秋"
    return "冬"


def parse_brief_text(text: str) -> dict[str, Any]:
    """规则解析自然语言（不调用外部模型），返回草稿字段与识别提示。"""
    raw = _text(text, 300)
    draft: dict[str, Any] = {"placeHints": []}
    hints: list[str] = []
    if not raw:
        return {"draft": draft, "hints": hints}
    for pattern, value in ACTIVITY_PATTERNS:
        if re.search(pattern, raw, re.I):
            draft["activity"] = value
            hints.append(f"运动类型识别为「{value}」")
            break
    # 用户明确的小时数或天数优先，“周末”只在没有具体时长时作为默认值。
    hours_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:个)?小时", raw)
    if hours_match:
        draft["hours"] = min(72.0, float(hours_match.group(1)))
        hints.append(f"时长识别为 {draft['hours']:g} 小时")
    elif re.search(r"半天|半日", raw):
        draft["hours"] = 4
        hints.append("时长识别为半天（约 4 小时）")
    elif re.search(r"一日|一天|单日|当日", raw):
        draft["hours"] = 8
        hints.append("时长识别为一日（约 8 小时）")
    elif re.search(r"周末|两天|2\s*天|两日", raw):
        draft["hours"] = 16
        hints.append("时长识别为周末两日（约 16 小时）")
    if re.search(r"新手|小白|第一次|零基础|没经验", raw):
        draft["fitness"] = "新手"
        hints.append("体能自评识别为「新手」")
    elif re.search(r"老手|大神|挑战|很强|常年", raw):
        draft["fitness"] = "挑战"
        hints.append("体能自评识别为「挑战」")
    elif re.search(r"进阶|经常|有经验", raw):
        draft["fitness"] = "进阶"
        hints.append("体能自评识别为「进阶」")
    if re.search(r"亲子|孩子|小孩|父母|老人|一家", raw):
        draft["party"] = "家庭"
        hints.append("同行识别为「家庭」")
    elif re.search(r"团队|俱乐部|社团|队伍|集体", raw):
        draft["party"] = "团队"
        hints.append("同行识别为「团队」")
    elif re.search(r"独自|一个人|单人|自己走", raw):
        draft["party"] = "独行"
        hints.append("同行识别为「独行」")
    elif re.search(r"朋友|同学|同伴|结伴|两人|几个人", raw):
        draft["party"] = "朋友"
        hints.append("同行识别为「朋友」")
    budget_match = re.search(r"(?:预算|花费)\s*(\d{1,6})", raw)
    if budget_match:
        draft["budget"] = int(budget_match.group(1))
        hints.append(f"预算识别为约 {draft['budget']} 元")
    date_match = re.search(r"(20\d{2}-\d{2}-\d{2})", raw)
    if date_match:
        draft["date"] = date_match.group(1)
        hints.append(f"出发日期识别为 {draft['date']}")
    places = [word for word in PLACE_WORDS if word in raw]
    if places:
        hints.append(f"目的地线索：{'、'.join(places)}")
        draft["placeHints"] = places
    return {"draft": draft, "hints": hints}


def normalize_brief(raw: dict[str, Any] | None) -> dict[str, Any]:
    """将请求体规范化为稳定决策条件；非法值安全回退，query 解析结果作为缺省补充。"""
    raw = raw or {}
    query = _text(raw.get("query"), 300)
    parsed = parse_brief_text(query)
    draft = parsed["draft"]
    activities = ["不限", *get_activities()]

    def pick(key: str, allowed: list[str], fallback: str = "") -> str:
        value = _text(raw.get(key)) or _text(draft.get(key))
        return value if value in allowed else fallback

    activity = pick("activity", activities, "不限")
    if activity == "不限" and draft.get("activity"):
        activity = draft["activity"]
    hours = _number(raw.get("hours") if raw.get("hours") not in (None, "") else draft.get("hours"), 0.5, 72)
    date_raw = _text(raw.get("date"), 10) or _text(draft.get("date"), 10)
    date = date_raw if re.match(r"^\d{4}-\d{2}-\d{2}$", date_raw) and _valid_date(date_raw) else ""
    owned_raw = raw.get("ownedGear") if isinstance(raw.get("ownedGear"), list) else []
    owned_gear = []
    for item in owned_raw:
        text = _text(item, 20)
        if text and text not in owned_gear:
            owned_gear.append(text)
    return {
        "query": query,
        "routeId": str(raw.get("routeId") or "").strip()[:80],
        "parsedHints": parsed["hints"],
        "activity": activity,
        "hours": hours,
        "fitness": pick("fitness", ["新手", "进阶", "挑战"], ""),
        "date": date,
        "party": pick("party", ["独行", "朋友", "家庭", "团队"], ""),
        "budget": _number(raw.get("budget") if raw.get("budget") not in (None, "") else draft.get("budget"), 0, 100000),
        "riskTolerance": pick("riskTolerance", ["保守", "均衡", "进取"], "均衡"),
        "ownedGear": owned_gear[:20],
        "emergencyContact": _text(raw.get("emergencyContact"), 100),
        "placeHints": draft.get("placeHints", []),
    }


def _valid_date(value: str) -> bool:
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def build_follow_ups(brief: dict[str, Any]) -> list[dict[str, Any]]:
    questions: list[dict[str, Any]] = []
    if not brief.get("activity") or brief.get("activity") == "不限":
        questions.append({"field": "activity", "question": "你倾向哪类户外运动？", "options": get_activities()})
    if not brief.get("hours"):
        questions.append({"field": "hours", "question": "这次可支配的往返总时长大约几小时？", "options": ["4", "6", "8", "12", "16"]})
    if not brief.get("fitness"):
        questions.append({"field": "fitness", "question": "你近期的体能自评更接近哪一档？", "options": ["新手", "进阶", "挑战"]})
    if not brief.get("party"):
        questions.append({"field": "party", "question": "这次和谁同行？", "options": ["独行", "朋友", "家庭", "团队"]})
    if not brief.get("date"):
        questions.append({"field": "date", "question": "计划哪天出发？（用于季节匹配与天气窗口）", "options": []})
    return questions


def score_route(route: dict[str, Any], brief: dict[str, Any]) -> dict[str, Any]:
    user_rank = FITNESS_RANK.get(brief.get("fitness") or "", 2)
    route_rank = FITNESS_RANK.get(route.get("difficulty") or "", 2)
    reasons: list[str] = []
    cautions: list[str] = []
    uncertainties = list(route.get("uncertainty") or [])

    # 1) 体能匹配 25
    if not brief.get("fitness"):
        fitness = 14
        uncertainties.append("未填写体能自评，暂按“进阶”均衡假设评分")
        reasons.append("体能自评缺失，按均衡强度估算")
    elif route_rank <= user_rank:
        fitness = 25
        reasons.append(f"体能匹配：路线难度「{route['difficulty']}」不高于自评「{brief['fitness']}」")
    elif route_rank == user_rank + 1:
        fitness = 12
        cautions.append(f"路线难度「{route['difficulty']}」高于自评「{brief['fitness']}」一档，请评估体力或结伴")
        reasons.append("体能略有挑战，建议预留更多休息时间")
    else:
        fitness = 4
        cautions.append(f"路线难度「{route['difficulty']}」明显高于自评「{brief['fitness']}」，不建议单独尝试")
        reasons.append("强度超出当前体能与经验范围")

    # 2) 时间可行性 25
    duration = float(route.get("durationHours", 0))
    hours = brief.get("hours")
    if not hours:
        time_score = 14
        uncertainties.append("未填写可用时长，无法精确判断能否按计划返程")
        reasons.append(f"路线预计耗时约 {duration:g} 小时，请补充可支配时长")
    else:
        ratio = duration / float(hours)
        if ratio <= 1:
            time_score = 25
            reasons.append(f"时间可行：预计 {duration:g}h ≤ 可支配 {float(hours):g}h")
        elif ratio <= 1.25:
            time_score = 14
            cautions.append(f"预计耗时 {duration:g}h 略超可支配 {float(hours):g}h，需压缩休息或准备下撤")
            reasons.append("时间偏紧，必须预留返程余量")
        else:
            time_score = 4
            cautions.append(f"预计耗时 {duration:g}h 超出可支配 {float(hours):g}h，不建议完整走完")
            reasons.append("时间明显不足，仅可考虑短距离下撤段")

    # 3) 季节适配 15
    seasons = route.get("bestSeasons") or []
    if not brief.get("date"):
        season_score = 10
        uncertainties.append("未选择出发日期，季节适配按当前月份估算")
        reasons.append(f"当前季节与路线最佳季节（{'/'.join(seasons)}）作参考")
    else:
        current = season_of(brief["date"])
        if current in seasons:
            season_score = 15
            reasons.append(f"季节适配：{brief['date']} 处于{current}季，属于推荐季节")
        else:
            season_score = 6
            cautions.append(f"出发季节为{current}季，不在路线推荐季节（{'/'.join(seasons)}）内")
            reasons.append("非最佳季节，需重点复核天气与路况")

    # 4) 风险匹配 20
    risk_table = RISK_SCORE.get(brief.get("riskTolerance") or "均衡", RISK_SCORE["均衡"])
    risk_score = risk_table.get(route.get("riskLevel") or "中", 10)
    if route.get("riskLevel") == "高" and brief.get("riskTolerance") == "保守":
        cautions.append("路线风险等级「高」，与保守风险偏好不匹配")
    reasons.append(f"风险等级「{route.get('riskLevel')}」与风险偏好「{brief.get('riskTolerance', '均衡')}」匹配度{'较高' if risk_score >= 16 else '一般'}")

    # 5) 补给、下撤与信号 15
    exits = route.get("exits") or []
    supplies = route.get("supplies") or []
    signal = route.get("signal")
    exit_score = min(6, len(exits) * 3)
    supply_score = min(4, len(supplies) * 2)
    signal_score = 5 if signal == "良好" else 3 if signal == "一般" else 1
    support = exit_score + supply_score + signal_score
    reasons.append(f"补给/下撤点 {len(supplies)} 处、撤离线 {len(exits)} 条，信号{signal}")

    total = fitness + time_score + season_score + risk_score + support
    confidence = route.get("confidence", "中")
    if total >= 78 and brief.get("fitness") and brief.get("hours"):
        confidence = "中" if route.get("confidence") == "低" else "高"
    elif total < 50:
        confidence = "低"

    return {
        "score": total,
        "breakdown": {"fitness": fitness, "time": time_score, "season": season_score, "risk": risk_score, "support": support},
        "reasons": reasons,
        "cautions": cautions,
        "uncertainties": list(dict.fromkeys(uncertainties)),
        "confidence": confidence,
    }


def _filter_routes(routes: list[dict[str, Any]], brief: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    # 明确指定的公共路线不能被同类型备选替代，仍然执行后续评分和风险校验。
    if route_id := brief.get("routeId"):
        selected = [route for route in routes if route["id"] == route_id]
        if not selected:
            return [], "指定路线不存在或已下线，请解除指定后重试。"
        conflict = brief.get("activity") not in (None, "", "不限", selected[0]["type"])
        return selected, "运动类型与指定路线不一致，请核对条件。" if conflict else ""
    candidates = [route for route in routes if brief.get("activity") in (None, "", "不限") or route.get("type") == brief.get("activity")]
    query = brief.get("query") or ""
    if not query and not brief.get("placeHints"):
        return candidates, ""
    keywords = set(brief.get("placeHints") or [])
    for word in SHORT_PLACES:
        if word in query:
            keywords.add(word)
    if not keywords:
        return candidates, ""
    matched = [
        route for route in candidates
        if any(word in f"{route['name']}{route['region']}{route['summary']}{''.join(route.get('highlights', []))}" for word in keywords)
    ]
    if matched:
        note = "已按目的地关键词筛选；如需更多备选可放宽目的地限制。" if len(matched) == 1 else ""
        return matched, note
    return candidates, "未找到与输入目的地直接匹配的路线，以下为同类型备选方案。"


def recommend_routes(brief: dict[str, Any], routes: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    routes = routes if routes is not None else get_routes()
    candidates, note = _filter_routes(routes, brief)
    user_rank = FITNESS_RANK.get(brief.get("fitness") or "", 2)
    hours = brief.get("hours")
    scored = [{"route": route, **score_route(route, brief)} for route in candidates]
    by_score = sorted(scored, key=lambda item: (-item["score"], float(item["route"]["durationHours"])))
    used: set[str] = set()

    def rank(item: dict[str, Any]) -> int:
        return FITNESS_RANK.get(item["route"].get("difficulty") or "", 2)

    def pick(predicate, fallback=None):
        found = next((item for item in by_score if item["route"]["id"] not in used and predicate(item)), None)
        if found is None and fallback is not None:
            rest = [item for item in scored if item["route"]["id"] not in used]
            found = fallback(rest) if rest else None
        if found:
            used.add(found["route"]["id"])
        return found

    steady = pick(
        lambda item: rank(item) <= user_rank and (not hours or float(item["route"]["durationHours"]) <= float(hours)),
        lambda rest: max(rest, key=lambda item: item["score"]),
    )
    steady_rank = rank(steady) if steady else 1
    challenge = pick(
        lambda item: rank(item) <= user_rank + 1
        and (not hours or float(item["route"]["durationHours"]) <= float(hours) * 1.15)
        and rank(item) >= steady_rank,
        lambda rest: max(rest, key=lambda item: (float(item["route"]["ascentM"]), item["score"])),
    )
    bailout = pick(
        lambda item: True,
        lambda rest: min(rest, key=lambda item: (rank(item), float(item["route"]["durationHours"]), float(item["route"].get("distanceKm", 0)))),
    )

    role_data = [("steady", "稳妥方案", steady), ("challenge", "挑战方案", challenge), ("bailout", "保底撤退方案", bailout)]
    options = []
    for role_key, role_name, item in role_data:
        if not item:
            continue
        route = item["route"]
        options.append({
            "roleKey": role_key,
            "role": role_name,
            "route": route,
            "score": item["score"],
            "breakdown": item["breakdown"],
            "reasons": item["reasons"],
            "cautions": item["cautions"],
            "uncertainties": item["uncertainties"],
            "confidence": item["confidence"],
            "source": route.get("source"),
            "updatedAt": route.get("updatedAt"),
        })
    if not options:
        return {"options": [], "note": note or "当前条件下没有可推荐的路线，请放宽运动类型或补充需求。"}
    return {"options": options, "note": note}


def build_checklist(route: dict[str, Any]) -> list[dict[str, Any]]:
    exits = route.get("exits") or []
    rescue = route.get("rescue") or {}
    items = [
        ("check-open", "核对开放状态与预约", f"确认 {route.get('region')} 属地公告、景区开放与限流规则（以官方为准）"),
        ("check-weather", "复核天气窗口与预警", "查看降水、风力、气温与预警；雷雨、大风、暴雨预警时调整或取消"),
        ("check-route", "告知行程与紧急联系人", "把路线、返回时间、集合点与紧急联系人留给未同行人员"),
        ("check-offline", "离线地图与轨迹", "下载离线地图，确认手机与备用电源电量"),
        ("check-light", "照明与备用电源", "头灯/手电、充电宝与备用电池可用"),
        ("check-water", "饮水与食品", "按个人消耗与时长准备饮水与高热量应急口粮"),
        ("check-gear", "鞋袜与防雨保暖", "检查鞋底抓地、备用袜、防雨层与保暖层"),
        ("check-aid", "急救与个人药品", "急救包、创可贴、个人常用药与保温毯"),
        ("check-emergency", "应急卡与当地救援电话", f"记录紧急联系人、集合时间、最近救援点与当地救援方式（{rescue.get('phone', '以现场标识为准')}）"),
        ("check-exit", "确认撤离线", f"牢记最近撤离线：{exits[0] if exits else '以现场标识为准'}"),
    ]
    return [{"id": item[0], "label": item[1], "detail": item[2], "done": False} for item in items]


def build_emergency_card(route: dict[str, Any], brief: dict[str, Any]) -> dict[str, Any]:
    return {
        "contact": brief.get("emergencyContact") or "（请填写紧急联系人姓名与电话）",
        "meetingPoint": "（请与同行者约定集合点与最晚返程时间）",
        "routeName": route.get("name"),
        "region": route.get("region"),
        "planSummary": f"{route.get('distanceKm')} km · 爬升 {route.get('ascentM')} m · 预计 {route.get('durationHours')} h · 风险{route.get('riskLevel')}",
        "nearestRescue": route.get("rescue"),
        "exits": route.get("exits") or [],
        "boundary": "紧急通知依赖通信条件，可能失败；遇险请第一时间拨打当地救援电话并向同行者求助，本平台不替代专业救援。",
    }


def attach_option_detail(option: dict[str, Any], brief: dict[str, Any]) -> dict[str, Any]:
    route = option["route"]
    return {
        **option,
        "gear": build_gear_list(route, brief),
        "checklist": build_checklist(route),
        "emergencyCard": build_emergency_card(route, brief),
    }


def build_plan(raw: dict[str, Any] | None, routes: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    brief = normalize_brief(raw)
    follow_ups = build_follow_ups(brief)
    result = recommend_routes(brief, routes)
    options = [attach_option_detail(option, brief) for option in result["options"]]
    preliminary = brief.get("activity") in (None, "", "不限") or not brief.get("hours") or not brief.get("fitness")
    conditions = [
        {"key": "activity", "label": "运动类型", "value": brief.get("activity") or "不限"},
        {"key": "hours", "label": "可支配时长", "value": f"{float(brief['hours']):g} 小时" if brief.get("hours") else "未填写"},
        {"key": "fitness", "label": "体能自评", "value": brief.get("fitness") or "未填写"},
        {"key": "date", "label": "出发日期", "value": brief.get("date") or "未选择"},
        {"key": "party", "label": "同行情况", "value": brief.get("party") or "未填写"},
        {"key": "riskTolerance", "label": "风险偏好", "value": brief.get("riskTolerance") or "均衡"},
        {"key": "ownedGear", "label": "已有装备", "value": "、".join(brief.get("ownedGear") or []) or "未填写"},
    ]
    top = options[0] if options else None
    if top:
        caution_text = "".join(f"需注意：{'；'.join(top['cautions'])}。" if top["cautions"] else "")
        summary_text = f"首选「{top['route']['name']}」（{top['role']}，匹配分 {top['score']}）：{top['route']['summary']} {caution_text}"
    else:
        summary_text = "当前信息不足或条件过严，暂无法给出可执行方案，请补充左侧条件后重试。"
    return {
        "brief": brief,
        "conditions": conditions,
        "followUps": follow_ups,
        "preliminary": preliminary,
        "note": result.get("note", ""),
        "options": options,
        "summary": {
            "headline": f"为你生成 {len(options)} 套可解释方案" if top else "需要补充更多条件",
            "text": summary_text,
            "basis": top["reasons"][:4] if top else [],
        },
        "boundaries": BOUNDARY_NOTES,
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
    }


# ---------------- v0.8：季节推荐榜单（公共路线库，确定性规则） ----------------
SEASONS = ("春", "夏", "秋", "冬")
ADJACENT_SEASONS = {"春": {"夏", "冬"}, "夏": {"春", "秋"}, "秋": {"夏", "冬"}, "冬": {"秋", "春"}}


def current_season() -> str:
    """按服务器当前月份判定季节：3–5 春 / 6–8 夏 / 9–11 秋 / 12–2 冬。"""
    month = datetime.now(timezone.utc).month
    if 3 <= month <= 5:
        return "春"
    if 6 <= month <= 8:
        return "夏"
    if 9 <= month <= 11:
        return "秋"
    return "冬"


def rank_recommended(season: str = "", limit: int = 6, routes: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """按季节对公共路线库打分排序（规则透明、可复现，不编造官方开放状态）。

    评分规则（总分 clamp 0–100，同分按 id 稳定排序）：
    - 基础分 0；bestSeasons 含当前季节 +60，季节相邻 +15，其余 0（季节匹配优先于其他因子）；
    - 风险：低 +15 / 中 +6 / 高 0（榜单优先低风险）；
    - 难度适配：新手 +10（春/秋 新手友好），进阶 +5，挑战 +2（夏/冬保留高难度/雪场探索位但不额外加权）；
    - 里程与耗时：≤12 km 且 ≤8 h +10（半日/一日友好），≤20 km 且 ≤12 h +4，超长（>20 km 或 >12 h）−5；
    - 补给/下撤成熟度：supplies ≥2 条或 exits ≥3 条 +5。
    reasons 仅由数据字段生成固定中文短语（季节匹配 / 低风险 / 难度适配 / 半日友好 / 补给与下撤成熟），
    不生成“官方开放/已预约”等未提供事实；示例档案仍需出发前向官方复核。
    """
    season = (season or "").strip() or current_season()
    if season not in SEASONS:
        raise ValueError("季节只能是 春 / 夏 / 秋 / 冬")
    try:
        limit_num = int(limit)
    except (TypeError, ValueError):
        raise ValueError("limit 需为 1–20 的整数") from None
    limit_num = max(1, min(20, limit_num))
    pool = routes if routes is not None else get_routes()
    scored: list[dict[str, Any]] = []
    for route in pool:
        reasons: list[str] = []
        score = 0.0
        best = list(route.get("bestSeasons") or [])
        if season in best:
            score += 60
            reasons.append(f"最佳季节匹配（{'/'.join(best)}）")
        elif ADJACENT_SEASONS[season] & set(best):
            score += 15
            reasons.append(f"季节相近可考虑（最佳 {'/'.join(best)}）")
        risk = route.get("riskLevel") or ""
        if risk == "低":
            score += 15
            reasons.append("风险等级低，适合稳健出行")
        elif risk == "中":
            score += 6
            reasons.append("风险中等，需关注天气与路段提示")
        difficulty = route.get("difficulty") or ""
        if difficulty == "新手":
            score += 10
            reasons.append("难度新手，适合作为入门选择")
        elif difficulty == "进阶":
            score += 5
            reasons.append("难度进阶，适合有一定经验者")
        elif difficulty == "挑战":
            score += 2
            reasons.append("难度挑战，需充分准备与评估体能")
        distance = float(route.get("distanceKm") or 0)
        hours = float(route.get("durationHours") or 0)
        if distance <= 12 and hours <= 8:
            score += 10
            reasons.append("半日/一日里程友好")
        elif distance <= 20 and hours <= 12:
            score += 4
            reasons.append("一日行程可安排")
        elif distance > 20 or hours > 12:
            score -= 5
        if len(route.get("supplies") or []) >= 2 or len(route.get("exits") or []) >= 3:
            score += 5
            reasons.append("补给与下撤点相对完善")
        final_score = int(round(max(0.0, min(100.0, score))))
        summary = {key: value for key, value in route.items() if key not in ("elevationProfile", "track")}
        scored.append({**summary, "rank": 0, "recommendScore": final_score, "reasons": reasons, "bestSeasons": best, "season": season})
    scored.sort(key=lambda item: (-item["recommendScore"], item["id"]))
    items = scored[:limit_num]
    for index, item in enumerate(items, start=1):
        item["rank"] = index
    return {
        "season": season,
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "rule": "季节匹配优先(含当季+60/相邻+15) → 风险与难度适配 → 里程耗时友好度 → 补给下撤成熟度；总分 0–100，同分按路线 id 稳定排序。示例档案，出发前请向官方复核开放、预约与天气。",
        "items": items,
    }
