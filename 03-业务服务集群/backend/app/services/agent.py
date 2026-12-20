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
from . import dsh_runtime, insole, ledger, llm_config, planner, weather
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


async def _plan_tools(store: Store, settings: Settings, owner: str, message: str, brief_override: dict[str, Any] | None) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    raw = dict(brief_override or {})
    raw["query"] = raw.get("query") or message
    trace: list[dict[str, Any]] = []
    brief = planner.normalize_brief(raw)
    trace.append({"tool": "parse_brief", "args": {"text": raw["query"]}, "summary": f"运动类型={brief.get('activity')}，时长={brief.get('hours')}h，体能={brief.get('fitness') or '未填写'}"})
    filtered, note = planner._filter_routes(get_routes(), brief)
    trace.append({"tool": "search_routes", "args": {"activity": brief.get("activity"), "placeHints": brief.get("placeHints")}, "summary": f"匹配候选 {len(filtered)} 条" + (f"；{note}" if note else "")})
    plan = planner.build_plan(raw)
    trace.append({"tool": "build_plan", "args": {"options": len(plan["options"])}, "summary": f"生成 {len(plan['options'])} 套方案，首选 {plan['options'][0]['route']['name'] if plan['options'] else '无'}"})
    if plan["options"]:
        top = plan["options"][0]
        center = top["route"]["center"]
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
        reply = "当前条件不足或过严，暂时无法给出方案，请补充运动类型、可支配时长、体能自评和出发日期后重试。"
    return reply, plan, trace


async def _run_tools(store: Store, settings: Settings, owner: str, message: str, brief_override: dict[str, Any] | None) -> tuple[str, dict[str, Any] | None, list[dict[str, Any]]]:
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
        return reply, None, trace
    if intent == "weather":
        route = _find_route(message)
        if not route:
            reply = "请告诉我目的地路线（例如嵩山、武功山、千岛湖、折多山），我再查询对应坐标的天气窗口。天气数据来自 Open-Meteo，仅供参考，请以当地气象部门预警为准。"
            return reply, None, trace
        date = planner.parse_brief_text(message)["draft"].get("date", "")
        w = await weather.fetch_weather_window(route["center"]["lat"], route["center"]["lon"], date, offline=settings.weather_offline)
        trace.append({"tool": "fetch_weather", "args": {"route": route["name"], "date": date}, "summary": "可用" if w.get("available") else f"不可用：{w.get('reason')}"})
        if not w.get("available"):
            return f"{route['name']} 的天气暂不可用（{w.get('reason')}）。{w.get('uncertainty')}", None, trace
        days = w.get("window") or []
        lines = [f"{route['name']} 未来天气窗口（来源 Open-Meteo，获取时间 {w.get('fetchedAt')}）："]
        for day in days:
            lines.append(f"· {day['date']}：{day['weather']}，{day['tempMinC']}~{day['tempMaxC']}℃，降水 {day['precipitationMm']}mm，风 {day['windMaxKmh']}km/h" + (f"；风险：{'；'.join(day['risks'])}" if day["risks"] else ""))
        if w.get("warnings"):
            lines.append("预警提示：" + "；".join(w["warnings"]))
        lines.append("天气为模型预报，存在不确定性；出发前请复核当地气象部门最新预警。")
        return "\n".join(lines), None, trace
    if intent == "gear":
        gear_items = [ledger.enrich_gear(item) for item in store.list_records(owner, "gear")]
        route = _find_route(message)
        raw = {"activity": route["type"] if route else "徒步登山", "hours": 8, "fitness": "进阶"}
        target = route or get_routes()[0]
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
        return "\n".join(lines), None, trace
    if intent == "account":
        reply = (
            "账号体系已迁移到本平台：支持邮箱验证码注册/登录、密码登录、重置密码、多端设备会话管理与账号注销。"
            "登录后在「我的」页可查看当前登录设备，跨端使用同一邮箱账号同步装备账本、行程与足垫记录；"
            "未登录时数据按浏览器匿名标识隔离。"
        )
        return reply, None, trace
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
    draft, plan, trace = await _run_tools(store, settings, owner, message, brief_override)
    user_llm = llm_config.get_secret_config(store, settings, user_id) if user_id else None
    text, mode, model_or_note = await _llm_synthesize(settings, draft, trace, user_llm)
    if text:
        reply, final_mode, model = text, mode or "rule-agent", model_or_note
        trace.append({"tool": "llm_summarize", "args": {"sdk": mode, "model": model_or_note}, "summary": f"由 {mode}（{model_or_note}）生成摘要，未改变规则结论"})
    else:
        reply, final_mode, model = draft, "rule-agent", ""
        trace.append({"tool": "llm_summarize", "args": {"fallback": "rule-agent"}, "summary": f"已回退规则 Agent（{model_or_note}）"})
    result: dict[str, Any] = {
        "reply": reply,
        "mode": final_mode,
        "model": model,
        "llmNote": "" if text else model_or_note,
        "trace": trace,
        "generatedAt": planner.datetime.now(planner.timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    if plan is not None:
        result["plan"] = plan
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
