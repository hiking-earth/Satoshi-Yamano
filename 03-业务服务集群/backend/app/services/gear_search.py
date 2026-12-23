"""装备推荐与联网搜索服务（gear_search.py）

职责：为 Agent 的「推荐装备」意图提供可插拔的联网检索能力，未配置搜索密钥、超时或失败时
自动回退内置装备知识库，并在结果与 trace 中明确标注来源（AI 联网 / 内置库）。
- 环境变量：WEB_SEARCH_PROVIDER（tavily | serper）与 WEB_SEARCH_API_KEY；超时 6 秒、最多取 5 条。
- 红线：只取搜索结果的标题/摘要/链接/站点，绝不编造价格、库存或购买链接；参考价区间仅内置库给出，
  联网条目的 priceRange 始终为空并提示「以商家页面为准」；装备建议不涉及任何医疗功效。
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from ..config import Settings

# 内置装备知识库：仅给出品类级参考价区间与使用理由（非具体品牌/型号导购）
BUILTIN_GEAR: list[dict[str, Any]] = [
    {"name": "中帮防水徒步鞋", "category": "鞋靴", "priceRange": [500, 1200], "activities": ["徒步登山", "越野跑", "自驾", "攀岩"], "reason": "中帮护踝、防水膜应对湿滑与碎石路段，是单日山野徒步的核心装备。"},
    {"name": "速干排汗内层衣", "category": "服装", "priceRange": [150, 400], "activities": ["徒步登山", "越野跑", "骑行", "滑雪", "攀岩"], "reason": "贴身排汗避免棉质吸汗后失温，按季节选择薄厚。"},
    {"name": "轻量硬壳冲锋衣", "category": "服装", "priceRange": [600, 2000], "activities": ["徒步登山", "越野跑", "骑行", "滑雪", "自驾", "攀岩"], "reason": "防风防雨的最外层保险，山区天气变化快时必备。"},
    {"name": "头灯（含备用电池）", "category": "照明", "priceRange": [100, 350], "activities": ["徒步登山", "越野跑", "滑雪", "自驾", "攀岩"], "reason": "行程延误或天黑时解放双手，比手机照明更可靠。"},
    {"name": "双肩徒步背包 20–35L", "category": "背包", "priceRange": [250, 800], "activities": ["徒步登山", "自驾", "攀岩"], "reason": "带腰带与胸扣分散负重，容量按 1 日到 2 日行程选择。"},
    {"name": "越野跑水袋背心 5–10L", "category": "背包", "priceRange": [300, 900], "activities": ["越野跑"], "reason": "贴合跑动不晃动，前置软水壶便于补给。"},
    {"name": "登山杖（一对）", "category": "配件", "priceRange": [120, 500], "activities": ["徒步登山", "攀岩"], "reason": "长下坡减少膝部负担，湿滑路面提升平衡。"},
    {"name": "保温水壶 / 软水壶", "category": "饮水", "priceRange": [80, 300], "activities": ["徒步登山", "越野跑", "骑行", "滑雪", "自驾", "攀岩", "水上"], "reason": "按行程时长与补给点规划饮水，冬季优先保温壶。"},
    {"name": "急救包与保温毯", "category": "安全", "priceRange": [80, 250], "activities": ["徒步登山", "越野跑", "骑行", "滑雪", "自驾", "攀岩", "水上"], "reason": "创可贴、弹性绷带、消毒片与保温毯应对常见擦伤与失温风险。"},
    {"name": "骑行头盔与手套", "category": "护具", "priceRange": [200, 800], "activities": ["骑行"], "reason": "头盔是骑行必需护具，手套缓解长途握把麻木。"},
    {"name": "滑雪护目镜与面罩", "category": "护具", "priceRange": [200, 900], "activities": ["滑雪"], "reason": "雪面强反光与寒风环境下保护眼睛和面部。"},
    {"name": "攀岩头盔与安全带", "category": "护具", "priceRange": [600, 1600], "activities": ["攀岩"], "reason": "落石防护与坠落制动的基础个人防护装备，需按规范检查。"},
    {"name": "车载充气泵与拖车绳", "category": "配件", "priceRange": [150, 500], "activities": ["自驾"], "reason": "非铺装路面胎压调整与脱困应急使用。"},
    {"name": "救生衣（合格浮力等级）", "category": "护具", "priceRange": [150, 500], "activities": ["水上"], "reason": "水上活动必备浮力装备，须选择合格产品并正确穿戴。"},
    {"name": "防晒与驱蚊用品", "category": "消耗品", "priceRange": [40, 150], "activities": ["徒步登山", "越野跑", "骑行", "自驾", "攀岩", "水上"], "reason": "高海拔与林区紫外线、蚊虫防护。"},
]

ACTIVITY_KEYWORDS = {
    "徒步登山": ("徒步", "登山", "爬山", "hiking", "trek"),
    "越野跑": ("越野跑", "跑步", "trail"),
    "骑行": ("骑行", "单车", "自行车", "cycling"),
    "滑雪": ("滑雪", "雪", "ski"),
    "自驾": ("自驾", "开车", "露营", "drive"),
    "攀岩": ("攀岩", "岩", "climb"),
    "水上": ("水上", "桨板", "皮划艇", "游泳", "sup", "kayak"),
}


def detect_activity(message: str) -> str:
    lowered = message.lower()
    for activity, words in ACTIVITY_KEYWORDS.items():
        if activity in message or any(word in lowered for word in words):
            return activity
    return "徒步登山"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _builtin_items(activity: str, category: str, limit: int) -> list[dict[str, Any]]:
    matched = [item for item in BUILTIN_GEAR if activity in item["activities"] or not activity]
    if category:
        filtered = [item for item in matched if category in item["category"]]
        if filtered:
            matched = filtered
    return [
        {
            "name": item["name"],
            "category": item["category"],
            "priceRange": list(item["priceRange"]),
            "reason": item["reason"],
            "sourceType": "builtin",
            "sourceUrl": "",
            "sourceTitle": "内置装备库",
            "retrievedAt": _now(),
            "uncertainty": "未联网 · 来自内置装备库；参考价区间为品类级估算，请以商家页面与自身需求为准。",
        }
        for item in matched[:limit]
    ]


def _build_query(activity: str, category: str, budget: float | None, message: str) -> str:
    parts = [activity or "户外"]
    parts.append(category or "徒步装备")
    parts.append("推荐 选购 清单")
    if budget:
        parts.append(f"预算 {int(budget)} 元")
    else:
        parts.append(message[:40])
    return " ".join(part for part in parts if part)


def _parse_web_results(provider: str, payload: dict[str, Any], limit: int) -> list[dict[str, Any]]:
    raw: list[dict[str, Any]] = []
    if provider == "tavily":
        raw = list(payload.get("results") or [])
    elif provider == "serper":
        raw = list(payload.get("organic") or [])
    items: list[dict[str, Any]] = []
    for entry in raw[:limit]:
        title = str(entry.get("title") or "").strip()
        url = str(entry.get("url") or entry.get("link") or "").strip()
        snippet = str(entry.get("content") or entry.get("snippet") or "").strip()
        if not title or not url.lower().startswith(("http://", "https://")):
            continue
        host = urlparse(url).hostname or ""
        items.append({
            "name": title[:60],
            "category": "推荐",
            "priceRange": [],
            "reason": snippet[:220] or "搜索结果摘要，请打开来源页面核对。",
            "sourceType": "ai",
            "sourceUrl": url[:500],
            "sourceTitle": host or title[:60],
            "retrievedAt": _now(),
            "uncertainty": "AI 联网检索摘要，未核实价格、库存与适用性；请以商家页面和官方信息为准。",
        })
    return items


async def _remote_search(settings: Settings, query: str, limit: int) -> tuple[list[dict[str, Any]], str]:
    """调用可插拔搜索 API；仅返回 (结果, 提供方名称)，失败抛出异常由调用方回退内置库。"""
    import httpx

    provider = settings.web_search_provider.lower().strip()
    headers = {"Content-Type": "application/json"}
    if provider == "tavily":
        url = "https://api.tavily.com/search"
        body = {"api_key": settings.web_search_api_key, "query": query, "max_results": limit, "search_depth": "basic"}
    elif provider == "serper":
        url = "https://google.serper.dev/search"
        headers["X-API-KEY"] = settings.web_search_api_key
        body = {"q": query, "num": limit}
    else:
        raise ValueError(f"不支持的搜索提供方：{provider}")
    async with httpx.AsyncClient(timeout=6.0) as client:
        response = await client.post(url, json=body, headers=headers)
        response.raise_for_status()
        payload = response.json()
    return _parse_web_results(provider, payload, limit), provider


async def search_gear(settings: Settings, message: str, activity: str = "", category: str = "", budget: float | None = None, limit: int = 5) -> dict[str, Any]:
    """返回 {items, meta}；未配置或失败时回退内置库，meta.note 说明原因（写进 Agent trace）。"""
    activity = activity or detect_activity(message)
    configured = bool(settings.web_search_provider and settings.web_search_api_key)
    if configured:
        try:
            items, provider = await asyncio.wait_for(
                _remote_search(settings, _build_query(activity, category, budget, message), limit), timeout=7.0
            )
            if items:
                return {
                    "items": items,
                    "meta": {"provider": provider, "online": True, "count": len(items), "note": f"AI 联网检索（{provider}）返回 {len(items)} 条"},
                }
            note = f"未联网 · {provider} 检索无结果，已回退内置装备库"
        except Exception as error:  # noqa: BLE001 联网失败只记录类型，不阻塞演示
            note = f"未联网 · 联网检索失败（{type(error).__name__}），已回退内置装备库"
    else:
        note = "未联网 · 来自内置装备库（未配置 WEB_SEARCH_PROVIDER / WEB_SEARCH_API_KEY）"
    items = _builtin_items(activity, category, limit)
    return {"items": items, "meta": {"provider": "builtin", "online": False, "count": len(items), "note": note}}
