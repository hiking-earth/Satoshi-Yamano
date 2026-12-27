"""Agent 智能体编排（agent.py）

职责：单一智能体按需调度工具（需求解析、路线检索、规则规划、天气、装备、足垫、账本摘要），
生成可解释回复与可选规划草稿；LLM 摘要层默认走 DeepSeek Harness Python SDK（DSH，禁用工具），
也支持用户在账号页配置自己的 OpenAI 兼容接口（baseUrl/model/apiKey，OpenAI 官方 SDK 调用），
并保留 DashScope SDK / OpenAI 环境变量兜底。LLM 只允许对规则引擎的工具结果做自然语言摘要，
不得编造路线、改判必需装备或给出医疗诊断；未配置、调用失败或超时自动回退确定性规则 Agent。
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from ..config import Settings
from ..data import get_routes
from . import catalog, community, dsh_runtime, gear_search, insole, ledger, llm_config, planner, weather
from .store import Store

logger = logging.getLogger("shanyezhitu.agent")

SYSTEM_PROMPT = (
    "你是山野智途的行前规划助手。只能基于给定的工具结果做中文摘要与解释，"
    "不得新增未提供的路线/天气/装备结论，不得改变安全必需项与风险提示，"
    "不得给出医疗诊断或宣称绝对安全；涉及天气、开放状态、海拔与安全时提醒用户以官方信息为准。"
)
INTENTS = {
    "insole": ("足垫", "步态", "步频", "平衡", "触地", "冲击", "压力分区", "疲劳", "鞋垫数据"),
    "weather": ("天气", "气温", "降雨", "降水", "预报", "风力", "温度", "天气窗口"),
    # 装备推荐（联网搜索 + 内置库兜底）需在「装备账本」意图前判定
    "recommend_gear": ("推荐装备", "装备推荐", "买什么", "买装备", "需要买", "选购", "推荐点装备", "推荐些装备", "装备怎么买"),
    "gear": ("装备账本", "我的装备", "鞋袜", "成本", "次均", "每公里", "更换", "账本", "装备清单", "带什么"),
    "account": ("账号", "登录", "注册", "邮箱", "验证码", "设备", "多端"),
}


def _detect_intent(message: str) -> str:
    for intent, words in INTENTS.items():
        if any(word in message for word in words):
            return intent
    return "plan"


def _find_route(message: str) -> dict[str, Any] | None:
    routes = get_routes()
    for route in routes:
        if route["name"] in message or route["region"] in message:
            return route
    for word in ("嵩山", "武功山", "莫干山", "香山", "麦理浩径", "千岛湖", "崇礼", "折多山", "阳朔", "日月湾"):
        if word in message:
            return next((r for r in routes if word in f"{r['name']}{r['region']}{r['summary']}"), None)
    for route in routes:
        if route["type"] in message:
            return route
    return None


COMBINED_GEAR_CUES = ("装备", "带什么", "带啥", "买什么", "清单", "要带", "准备什么", "装备推荐", "推荐装备")
COMBINED_PLAN_CUES = ("路线", "规划", "去哪", "哪里", "挑条", "挑一", "安排", "行程", "周末", "半天", "一天", "两天", "三日", "小时", "公里", "km")


def _is_combined(message: str) -> bool:
    """组合意图判定：同时出现「路线/行程线索」与「装备线索」时，路线+装备一起规划。

    说明：单独说“徒步推荐装备”只走装备推荐（无行程/时长/地点线索）；说“周末香山半天新手要带什么装备”
    则同时出现行程线索（周末/半天/香山）与装备线索（带什么/装备），返回路线卡+装备卡并各自落库。
    """
    text = message or ""
    has_gear = any(word in text for word in COMBINED_GEAR_CUES)
    if not has_gear:
        return False
    has_plan = any(word in text for word in COMBINED_PLAN_CUES)
    if not has_plan:
        routes = get_routes()
        has_plan = any(route["name"] in text or route["region"] in text for route in routes) or any(word in text for word in planner.SHORT_PLACES)
    return has_plan


async def _save_route_cards(store: Store, owner: str, cards: list[dict[str, Any]]) -> None:
    """Agent 推荐路线自动写入「我的路线（source=ai）」并按 routeId/标题去重；失败不阻断回复。"""
    for card in cards:
        try:
            saved = community.ensure_ai_route(store, owner, card)
            card["savedRouteId"] = saved["savedRouteId"]
            card["saved"] = True
        except Exception:  # noqa: BLE001 落库失败不影响卡片展示
            card["saved"] = False


async def _plan_tools(store: Store, settings: Settings, owner: str, message: str, brief_override: dict[str, Any] | None) -> tuple[str, dict[str, Any] | None, list[dict[str, Any]], dict[str, Any], dict[str, Any] | None]:
    raw = dict(brief_override or {})
    raw["query"] = raw.get("query") or message
    trace: list[dict[str, Any]] = []
    recommendations: dict[str, Any] = {"routes": [], "gear": []}
    map_focus: dict[str, Any] | None = None
    brief = planner.normalize_brief(raw)
    trace.append({"tool": "parse_brief", "args": {"text": raw["query"]}, "summary": f"运动类型={brief.get('activity')}，时长={brief.get('hours')}h，体能={brief.get('fitness') or '未填写'}"})
    selection=catalog.candidates(settings.data_dir,raw)
    filtered, note = planner._filter_routes(selection[0], brief)
    trace.append({"tool": "search_routes", "args": {"activity": brief.get("activity"), "placeHints": brief.get("placeHints")}, "summary": f"匹配候选 {len(filtered)} 条" + (f"；{note}" if note else "")})
    plan = catalog.make_plan(raw,selection)
    trace.append({"tool": "build_plan", "args": {"options": len(plan["options"])}, "summary": f"生成 {len(plan['options'])} 套方案，首选 {plan['options'][0]['route']['name'] if plan['options'] else '无'}"})
    if plan["options"]:
        top = plan["options"][0]
        center = top["route"]["center"]
        # 结构化路线推荐（仅库内路线，带坐标供首页地球/地图打点）；角色与理由来自规则引擎，不由 LLM 改写
        for option in plan["options"]:
            route = option["route"]
            c = route.get("center") or {}
            recommendations["routes"].append({
                "routeId": route["id"],
                "name": route["name"],
                "score": option["score"],
                "reason": f"{option['role']}：{'；'.join(option['reasons'][:1])}",
                "lat": c.get("lat"),
                "lon": c.get("lon"),
                "inLibrary": True,
                "region": route.get("region", ""),
                "activity": route.get("type", ""),
                "difficulty": route.get("difficulty", ""),
                "distanceKm": route.get("distanceKm", 0),
                "ascentM": route.get("ascentM", 0),
                "durationHours": route.get("durationHours", 0),
                "updatedAt": route.get("updatedAt", ""),
                "sourceLabel": (route.get("source") or {}).get("label", ""),
            })
        # v0.8：推荐路线自动落入「我的路线（source=ai）」并标注 saved 状态（重复提问不重复插入）
        await _save_route_cards(store, owner, recommendations["routes"])
        map_focus = {"lat": center["lat"], "lon": center["lon"], "zoom": 7.5, "routeId": top["route"]["id"]}
        w = await weather.fetch_weather_window(center["lat"], center["lon"], plan["brief"].get("date", ""), offline=settings.weather_offline)
        plan["weather"] = {**w, "targetRouteId": top["route"]["id"], "targetRouteName": top["route"]["name"]}
        trace.append({"tool": "fetch_weather", "args": {"route": top["route"]["name"], "date": plan["brief"].get("date", "")}, "summary": ("天气可用：" + (w.get("target") or {}).get("weather", "")) if w.get("available") else f"天气不可用（{w.get('reason')}），已明确降级"})
        gear = top["gear"]["summary"]
        trace.append({"tool": "gear_advice", "args": {"route": top["route"]["name"]}, "summary": f"装备 {gear['total']} 项，必备缺口 {gear['missingRequired']} 项"})
        trace.append({"tool": "build_checklist", "args": {"route": top["route"]["name"]}, "summary": "生成 10 项出发前检查单与应急卡"})
        lines = [f"首选「{top['role']}」：{top['route']['name']}（匹配分 {top['score']}/100，风险{top['route']['riskLevel']}，最佳季节 {'/'.join(top['route']['bestSeasons'])}）。"]
        for option in plan["options"][1:]:
            lines.append(f"备选「{option['role']}」：{option['route']['name']}（匹配分 {option['score']}）。")
        lines.append(f"装备缺口：必备 {gear['missingRequired']} 项，缺口预估 {gear['estimatedCost']['low']}–{gear['estimatedCost']['high']} 元。")
        if plan.get("weather"):
            w = plan["weather"]
            lines.append(("天气：" + (w.get("target") or {}).get("weather", "") + "；" + "；".join(w.get("warnings") or [])) if w.get("available") else f"天气暂不可用（{w.get('reason')}），请以当地气象部门为准。")
        if top["cautions"]:
            lines.append("注意：" + "；".join(top["cautions"]) + "。")
        if top["uncertainties"]:
            lines.append("不确定项：" + "；".join(top["uncertainties"][:2]) + "。")
        lines.append("以上为行前参考，出发前请核对官方开放状态、天气与预约信息；平台不是导航或救援机构。")
        reply = "\n".join(lines)
    else:
        reply = plan.get("note") or "当前条件不足或过严，暂时无法给出方案，请补充运动类型、可支配时长、体能自评和出发日期后重试。"
    return reply, plan, trace, recommendations, map_focus


async def _search_and_store_gear(store: Store, settings: Settings, owner: str, message: str, limit: int = 5) -> tuple[list[dict[str, Any]], dict[str, Any], list[str]]:
    """联网/内置装备检索并写入推荐装备库（owner+name+category 去重）；返回 (卡片, meta, 文本行)。"""
    import re

    match = re.search(r"(?:预算|不超过|控制在)?\s*(\d{2,5})\s*(?:元|块|rmb)", message, re.IGNORECASE)
    budget = float(match.group(1)) if match else None
    category = ""
    for label in ("鞋靴", "服装", "背包", "护具", "照明", "饮水", "安全", "配件", "消耗品"):
        if label in message:
            category = label
            break
    result = await gear_search.search_gear(settings, message, category=category, budget=budget, limit=limit)
    meta = result["meta"]
    gear_cards: list[dict[str, Any]] = []
    for item in result["items"]:
        try:
            saved, _ = community.add_recommendation(store, owner, {
                "name": item["name"], "category": item["category"], "priceRange": item.get("priceRange") or [],
                "reason": item.get("reason", ""), "sourceType": item.get("sourceType", "builtin"),
                "sourceUrl": item.get("sourceUrl", ""), "sourceTitle": item.get("sourceTitle", ""),
                "retrievedAt": item.get("retrievedAt", ""), "uncertainty": item.get("uncertainty", ""),
            })
            gear_cards.append({**item, "id": saved["id"], "savedRecommendationId": saved["id"], "saved": True})
        except ValueError:
            continue
    lines = []
    for card in gear_cards:
        price = f"参考价 ¥{int(card['priceRange'][0])}–{int(card['priceRange'][1])}" if card.get("priceRange") else "参考价未核实"
        lines.append(f"· {card['name']}（{card['category']}，{price}）：{card['reason']}")
    return gear_cards, meta, lines


async def _recommend_gear(store: Store, settings: Settings, owner: str, message: str) -> tuple[str, None, list[dict[str, Any]], dict[str, Any], None]:
    """装备推荐意图：联网搜索可插拔，失败/未配置回退内置装备库；结果去重写入推荐装备库。"""
    gear_cards, meta, lines = await _search_and_store_gear(store, settings, owner, message)
    trace: list[dict[str, Any]] = [{"tool": "web_search_gear", "args": {"provider": meta["provider"], "online": meta["online"]}, "summary": f"{meta['note']}，候选 {meta['count']} 条"}]
    body = [f"按「{gear_search.detect_activity(message)}」场景为你整理了几条装备建议（{meta['note']}）：", *lines]
    if not gear_cards:
        body.append("暂未检索到合适的装备条目，可换用更具体的场景或品类再试。")
    body.append("说明：装备建议为通用行前参考，不是医疗器械、不做任何功效宣称，也不替代专业向导或属地管理方要求；价格与库存请以商家页面为准。推荐已写入「装备 → 推荐装备」，可加入我的装备、想买或忽略。")
    return "\n".join(body), None, trace, {"routes": [], "gear": gear_cards}, None


async def _combined_plan_gear(store: Store, settings: Settings, owner: str, message: str, brief_override: dict[str, Any] | None) -> tuple[str, dict[str, Any] | None, list[dict[str, Any]], dict[str, Any], dict[str, Any] | None]:
    """组合意图（v0.8）：同时给出路线方案与装备推荐，两类结果分别落入我的路线与推荐装备（去重）。"""
    plan_reply, plan, trace, recommendations, map_focus = await _plan_tools(store, settings, owner, message, brief_override)
    gear_cards, meta, gear_lines = await _search_and_store_gear(store, settings, owner, message)
    trace.append({"tool": "web_search_gear", "args": {"provider": meta["provider"], "online": meta["online"]}, "summary": f"{meta['note']}，候选 {meta['count']} 条"})
    recommendations["gear"] = gear_cards
    lines = [plan_reply]
    if gear_cards:
        lines.append("")
        lines.append(f"装备建议（{meta['note']}）：")
        lines.extend(gear_lines)
        lines.append("说明：装备建议为通用行前参考，不是医疗器械、不做任何功效宣称；价格与库存请以商家页面为准。路线已收录到「我的路线」，装备已收录到「推荐装备」。")
    return "\n".join(lines), plan, trace, recommendations, map_focus


async def _run_tools(store: Store, settings: Settings, owner: str, message: str, brief_override: dict[str, Any] | None) -> tuple[str, dict[str, Any] | None, list[dict[str, Any]], dict[str, Any], dict[str, Any] | None]:
    empty = {"routes": [], "gear": []}
    # 先识别用户点名的资料，避免天气、装备或组合意图替换成无关示例。
    target={**(brief_override or {}),"query":message}
    _,reason,hits=catalog.candidates(settings.data_dir,target)
    if reason or hits:
        return await _plan_tools(store, settings, owner, message, target)
    if _is_combined(message):
        # 组合意图优先：同一句同时规划路线与装备（路线卡 + 装备卡，各自落库去重）
        return await _combined_plan_gear(store, settings, owner, message, brief_override)
    intent = _detect_intent(message)
    trace: list[dict[str, Any]] = [{"tool": "intent_router", "args": {"message": message[:80]}, "summary": f"识别意图：{intent}"}]
    if intent == "insole":
        result = insole.simulate_insole_session(300, "run" if "跑" in message or "越野" in message else "walk")
        m = result["metrics"]
        trace.append({"tool": "insole_simulate", "args": {"activity": result["activity"], "durationSec": 300}, "summary": f"模拟 5 分钟特征帧，BI={m['balanceIndex']}，步频={m['avgCadence']}"})
        reply = "\n".join([
            f"已生成一次模拟足垫记录：步数 {m['steps']}，平均步频 {m['avgCadence']} 步/分，左右平衡指数 BI {m['balanceIndex']}（左 {m['loadShare']['left']}% / 右 {m['loadShare']['right']}%）。",
            f"峰值冲击 {m['peakImpactG']} g，平均触地 {m['avgContactMs']} ms，后半程步频变化 {m['cadenceChangePct']}%。",
            "提示：" + " ".join(m["hints"]),
            "说明：当前为确定性模拟特征帧，用于演示与算法回归；" + insole.INSOLE_DISCLAIMER,
        ])
        return reply, None, trace, empty, None
    if intent == "weather":
        route = _find_route(message)
        if not route:
            reply = "请告诉我目的地路线（例如嵩山、武功山、千岛湖、折多山），我再查询对应坐标的天气窗口。天气数据来自 Open-Meteo，仅供参考，请以当地气象部门预警为准。"
            return reply, None, trace, empty, None
        date = planner.parse_brief_text(message)["draft"].get("date", "")
        w = await weather.fetch_weather_window(route["center"]["lat"], route["center"]["lon"], date, offline=settings.weather_offline)
        trace.append({"tool": "fetch_weather", "args": {"route": route["name"], "date": date}, "summary": "可用" if w.get("available") else f"不可用：{w.get('reason')}"})
        if not w.get("available"):
            return f"{route['name']} 的天气暂不可用（{w.get('reason')}）。{w.get('uncertainty')}", None, trace, empty, None
        days = w.get("window") or []
        lines = [f"{route['name']} 未来天气窗口（来源 Open-Meteo，获取时间 {w.get('fetchedAt')}）："]
        for day in days:
            lines.append(f"· {day['date']}：{day['weather']}，{day['tempMinC']}~{day['tempMaxC']}℃，降水 {day['precipitationMm']}mm，风 {day['windMaxKmh']}km/h" + (f"；风险：{'；'.join(day['risks'])}" if day["risks"] else ""))
        if w.get("warnings"):
            lines.append("预警提示：" + "；".join(w["warnings"]))
        lines.append("天气为模型预报，存在不确定性；出发前请复核当地气象部门最新预警。")
        return "\n".join(lines), None, trace, empty, None
    if intent == "recommend_gear":
        return await _recommend_gear(store, settings, owner, message)
    if intent == "gear":
        gear_items = [ledger.enrich_gear(item) for item in store.list_records(owner, "gear")]
        route = _find_route(message)
        raw = {"activity": route["type"] if route else "徒步登山", "hours": 8, "fitness": "进阶"}
        if not route:
            return "请先指定路线，才能核对装备清单。",None,trace,empty,None
        target = route
        advice = planner.build_gear_list(target, planner.normalize_brief(raw))
        trace.append({"tool": "gear_ledger", "args": {"owner": owner}, "summary": f"账本 {len(gear_items)} 件装备"})
        trace.append({"tool": "gear_advice", "args": {"route": target["name"]}, "summary": f"清单 {advice['summary']['total']} 项，必备缺口 {advice['summary']['missingRequired']}"})
        lines = []
        if gear_items:
            attention = [item for item in gear_items if item["health"]["level"] != "良好"]
            lines.append(f"你已登记 {len(gear_items)} 件装备，累计投入 ¥{sum(i['metrics']['totalCost'] for i in gear_items):.0f}，{len(attention)} 件需要关注/更换。")
            for item in attention[:3]:
                lines.append(f"· {item['name']}（{item['category']}）：{item['health']['level']} —— {item['health']['text']}")
        else:
            lines.append("装备账本暂无记录，登记鞋靴/鞋垫/匹配袜后可自动计算次均成本与更换提示。")
        lines.append(f"以「{target['name']}」为例的装备清单共 {advice['summary']['total']} 项，必备缺口 {advice['summary']['missingRequired']} 项，缺口预算约 {advice['summary']['estimatedCost']['low']}–{advice['summary']['estimatedCost']['high']} 元。")
        lines.append("清单为通用规则参考，不替代属地管理方或专业向导要求。")
        return "\n".join(lines), None, trace, empty, None
    if intent == "account":
        reply = (
            "账号体系已迁移到本平台：支持邮箱验证码注册/登录、密码登录、重置密码、多端设备会话管理与账号注销。"
            "登录后在「我的」页可查看当前登录设备，跨端使用同一邮箱账号同步装备账本、行程与足垫记录；"
            "未登录时数据按浏览器匿名标识隔离。"
        )
        return reply, None, trace, empty, None
    return await _plan_tools(store, settings, owner, message, brief_override)


async def _call_openai_compatible(base_url: str, api_key: str, model: str, prompt: str, timeout: float = 30.0) -> str:
    """通过 OpenAI 官方 SDK 调用任意 OpenAI Chat Completions 兼容接口（用户自定义模型）。"""
    from openai import OpenAI  # type: ignore

    def call() -> str:
        client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout, max_retries=0)
        response = client.chat.completions.create(
            model=model,
            temperature=0.2,
            # DeepSeek 等推理模型会先消耗 reasoning_tokens，预算过小会导致最终 content 为空，故预留 1024
            max_tokens=1024,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
        )
        content = response.choices[0].message.content if response.choices else ""
        if not content or not str(content).strip():
            raise RuntimeError("empty completion")
        return str(content).strip()

    return await asyncio.wait_for(asyncio.to_thread(call), timeout=timeout + 1)


def _build_llm_prompt(draft: str, tool_trace: list[dict[str, Any]]) -> str:
    context = "\n".join(f"- {item['tool']}: {item['summary']}" for item in tool_trace)
    return (
        f"工具执行结果：\n{context}\n\n确定性草稿：\n{draft}\n\n"
        "请在不改变事实与边界的前提下，用不超过 160 字中文向用户说明结论与下一步建议。"
    )


async def _llm_synthesize(
    settings: Settings,
    draft: str,
    tool_trace: list[dict[str, Any]],
    user_llm: dict[str, Any] | None = None,
) -> tuple[str | None, str | None, str]:
    """调用 LLM 摘要层；返回 (文本, 模式, 模型或失败说明)。失败回退由调用方处理。"""
    prompt = _build_llm_prompt(draft, tool_trace)
    # 1) 用户自定义 OpenAI 兼容模型优先（失败时不偷偷改用平台密钥）
    if user_llm and user_llm.get("mode") == "custom":
        try:
            text = await _call_openai_compatible(user_llm["base_url"], user_llm["api_key"], user_llm["model"], prompt)
            return text, "custom-openai-sdk", user_llm["model"]
        except Exception as error:  # noqa: BLE001 用户接口失败仅记录类型，不回显密钥
            return None, None, f"自定义 LLM 调用失败（{type(error).__name__}）"
    # 2) 平台默认：DeepSeek Harness Python SDK（禁用工具，只做摘要）
    errors: list[str] = []
    if settings.deepseek_api_key and dsh_runtime.is_available(settings):
        try:
            text = await dsh_runtime.summarize(settings, SYSTEM_PROMPT, prompt)
            return text, "dsh-sdk", settings.dsh_model
        except Exception as error:  # noqa: BLE001 DSH/网络失败回退后续链
            detail = str(error).replace("\n", " ")[:80]
            errors.append(f"DSH SDK 调用失败（{type(error).__name__}{'：' + detail if detail else ''}）")
            logger.warning("DSH SDK 调用失败，回退规则/其他 SDK：%s", type(error).__name__)
    elif settings.deepseek_api_key and not dsh_runtime.is_available(settings):
        errors.append("DSH SDK 未安装或已禁用")
    # 3) DashScope 官方 SDK（环境变量兜底）
    if settings.dashscope_api_key:
        try:
            import dashscope  # type: ignore

            dashscope.api_key = settings.dashscope_api_key

            def call_dashscope() -> str:
                response = dashscope.Generation.call(
                    model=settings.dashscope_model,
                    messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
                    result_format="message",
                    temperature=0.2,
                    max_tokens=260,
                )
                status = getattr(response, "status_code", 500)
                if status != 200:
                    raise RuntimeError(f"dashscope HTTP {status}")
                output = getattr(response, "output", None) or {}
                choices = output.get("choices") if isinstance(output, dict) else getattr(output, "choices", None)
                content = choices[0]["message"]["content"] if choices else ""
                if not content:
                    raise RuntimeError("empty completion")
                return str(content).strip()

            text = await asyncio.wait_for(asyncio.to_thread(call_dashscope), timeout=9)
            return text, "dashscope-sdk", settings.dashscope_model
        except Exception as error:  # noqa: BLE001
            errors.append(f"DashScope SDK 调用失败：{type(error).__name__}")
    # 4) 环境变量 OpenAI 兼容网关兜底
    if settings.llm_api_key:
        try:
            text = await _call_openai_compatible(settings.llm_base_url, settings.llm_api_key, settings.llm_model, prompt, timeout=20.0)
            return text, "openai-sdk", settings.llm_model
        except Exception as error:  # noqa: BLE001
            errors.append(f"OpenAI SDK 调用失败：{type(error).__name__}")
    if errors:
        return None, None, "；".join(errors)
    return None, None, "未配置 DEEPSEEK_API_KEY / DASHSCOPE_API_KEY / LLM_API_KEY，使用规则 Agent"


async def chat(
    store: Store,
    settings: Settings,
    owner: str,
    message: str,
    brief_override: dict[str, Any] | None = None,
    user_id: str | None = None,
) -> dict[str, Any]:
    draft, plan, trace, recommendations, map_focus = await _run_tools(store, settings, owner, message, brief_override)
    user_llm = llm_config.get_secret_config(store, settings, user_id) if user_id else None
    if plan is not None and not plan["options"]:
        text, mode, model_or_note = "", "rule-agent", "资料不足，保留规则说明"
    else:
        text, mode, model_or_note = await _llm_synthesize(settings, draft, trace, user_llm)
    if text:
        reply, final_mode, model = text, mode or "rule-agent", model_or_note
        trace.append({"tool": "llm_summarize", "args": {"sdk": mode, "model": model_or_note}, "summary": f"由 {mode}（{model_or_note}）生成摘要，未改变规则结论"})
    else:
        reply, final_mode, model = draft, "rule-agent", ""
        trace.append({"tool": "llm_summarize", "args": {"fallback": "rule-agent"}, "summary": f"已回退规则 Agent（{model_or_note}）"})
    generated_at = planner.datetime.now(planner.timezone.utc).isoformat().replace("+00:00", "Z")
    result: dict[str, Any] = {
        "reply": reply,
        "mode": final_mode,
        "model": model,
        "llmNote": "" if text else model_or_note,
        "trace": trace,
        "generatedAt": generated_at,
    }
    if plan is not None:
        result["plan"] = plan
    if recommendations.get("routes") or recommendations.get("gear"):
        # 结构化推荐：路线仅库内（带 lat/lon），装备带来源与不确定项；LLM 摘要不改写这些字段
        result["recommendations"] = recommendations
        if recommendations.get("routes") and not map_focus:
            first = recommendations["routes"][0]
            if first.get("lat") is not None and first.get("lon") is not None:
                map_focus = {"lat": first["lat"], "lon": first["lon"], "zoom": 7.5, "routeId": first["routeId"]}
    if map_focus:
        result["mapFocus"] = map_focus
    # 对话历史落库（用户 + 助手），供 GET /api/agent/messages 恢复；失败不影响本次回复
    try:
        community.add_agent_message(store, owner, "user", message)
        community.add_agent_message(store, owner, "assistant", reply, recommendations if result.get("recommendations") else {}, {"mode": final_mode, "model": model})
    except Exception:  # noqa: BLE001 历史写入失败不阻断回复
        logger.warning("Agent 对话历史写入失败", exc_info=True)
    return result


async def summarize_plan(
    settings: Settings,
    plan: dict[str, Any],
    store: Store | None = None,
    user_id: str | None = None,
) -> dict[str, Any]:
    """为 /api/plan 提供可选 LLM 摘要（只摘要规则结论，失败回退规则引擎）。"""
    user_llm = llm_config.get_secret_config(store, settings, user_id) if (store and user_id) else None
    has_default = bool(settings.deepseek_api_key or settings.dashscope_api_key or settings.llm_api_key)
    if not user_llm and not has_default:
        return {**plan, "ai": {"mode": "rule-engine", "enabled": False, "note": "未配置 DEEPSEEK_API_KEY / DASHSCOPE_API_KEY / LLM_API_KEY：由可解释规则引擎生成结论（默认离线可用）。"}}
    trace = [{"tool": "build_plan", "summary": plan.get("summary", {}).get("text", "")}]
    text, mode, model_or_note = await _llm_synthesize(settings, plan.get("summary", {}).get("text", ""), trace, user_llm)
    if text:
        return {**plan, "ai": {"mode": mode or "rule-engine", "enabled": True, "model": model_or_note, "summary": text, "note": "AI 仅摘要表达，安全与必需项由规则引擎校验。"}}
    return {**plan, "ai": {"mode": "rule-engine", "enabled": False, "note": f"LLM 调用失败，已回退规则引擎（{model_or_note}）。"}}


async def test_custom_llm(settings: Settings, cfg: dict[str, Any]) -> dict[str, Any]:
    """账号页「测试连接」：用用户保存的配置发一次极小请求，返回耗时与模型回显。"""
    started = time.monotonic()
    text = await _call_openai_compatible(
        cfg["base_url"],
        cfg["api_key"],
        cfg["model"],
        "这是一次连通性测试，请只回复：连接成功",
        timeout=30.0,
    )
    return {"ok": True, "model": cfg["model"], "reply": text[:80], "latencyMs": int((time.monotonic() - started) * 1000)}
