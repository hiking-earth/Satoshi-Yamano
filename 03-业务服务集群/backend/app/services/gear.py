"""装备匹配规则（gear.py）

职责：按“场景 — 能力 — 装备”三层规则生成清单：必备/建议/可选、已有装备复用、
缺口优先级、参考价区间与可租赁替代。规则沿用徒步地球的保守清单思路并扩展为山野智途三级体系。
边界：清单为行前决策参考，不替代属地管理方与专业向导要求。
"""
from __future__ import annotations

from typing import Any

from ..data import get_activities  # noqa: F401  (保证数据文件可用)

BASE_ITEMS: list[dict[str, Any]] = [
    {"id": "offline-map-power", "name": "离线地图与充电宝", "category": "导航与电源", "necessity": "必备", "ownedTag": "导航", "why": "山区信号不稳定，离线地图与持续供电是返程底线。", "canRent": False, "alt": "手机离线地图 + 充电宝；可另带纸质地图", "priceRange": [100, 300]},
    {"id": "headlamp", "name": "头灯与备用电量", "category": "照明", "necessity": "必备", "ownedTag": "照明", "why": "行程延误或天气突变时可能天黑，头灯解放双手更安全。", "canRent": False, "alt": "头灯 + 备用电池/充电仓", "priceRange": [80, 300]},
    {"id": "water-food", "name": "饮水与应急能量食品", "category": "饮水与食品", "necessity": "必备", "ownedTag": "饮水", "why": "按时长与强度准备饮水与高热量补给，并多备一份应急口粮。", "canRent": False, "alt": "水袋/水壶 + 能量棒、坚果、葡萄糖", "priceRange": [30, 100]},
    {"id": "first-aid", "name": "基础急救包", "category": "急救与修护", "necessity": "必备", "ownedTag": "急救", "why": "处理擦伤、水泡、扭伤与常见不适，含个人常用药。", "canRent": False, "alt": "成品急救包 + 个人常用药（遵医嘱）", "priceRange": [50, 150]},
    {"id": "rain-layer", "name": "轻便防雨层", "category": "服装与防护", "necessity": "必备", "ownedTag": "防雨", "why": "山地小气候多变，防雨层同时具备防风保温作用。", "canRent": False, "alt": "轻量冲锋衣或雨衣，避免一次性薄雨披", "priceRange": [100, 400]},
    {"id": "sun-id", "name": "防晒与个人证件", "category": "防护与证件", "necessity": "建议", "ownedTag": "防晒", "why": "高海拔与雪面紫外线强；证件与应急信息便于核验和联络。", "canRent": False, "alt": "防晒霜、遮阳帽、证件与少量现金", "priceRange": [20, 80]},
]

BY_ACTIVITY: dict[str, list[dict[str, Any]]] = {
    "徒步登山": [
        {"id": "hiking-shoes", "name": "防滑徒步鞋", "category": "鞋靴与足部", "necessity": "必备", "ownedTag": "鞋靴", "why": "抓地与支撑是湿滑石阶、土路和碎石路的基本保障。", "canRent": True, "alt": "鞋底齿纹清晰的徒步鞋/越野跑鞋；不合脚时先磨合", "priceRange": [300, 900]},
        {"id": "quickdry-socks", "name": "速干层与备用袜", "category": "鞋靴与足部", "necessity": "必备", "ownedTag": "鞋靴", "why": "保持足部干爽，降低水泡与磨伤风险。", "canRent": False, "alt": "速干排汗袜 + 备用一双，勿穿纯棉厚袜", "priceRange": [40, 150]},
        {"id": "daypack", "name": "15–25L 日用背包", "category": "背负系统", "necessity": "建议", "ownedTag": "背包", "why": "合理分担负重，解放双手并固定装备。", "canRent": True, "alt": "有腰带与胸带的轻量背包，配防雨罩", "priceRange": [150, 500]},
    ],
    "越野跑": [
        {"id": "trail-shoes", "name": "越野跑鞋", "category": "鞋靴与足部", "necessity": "必备", "ownedTag": "鞋靴", "why": "抓地大底与包裹性对碎石、土路和下坡保护关键。", "canRent": False, "alt": "齿纹较深的越野跑鞋，赛前充分磨合", "priceRange": [400, 1200]},
        {"id": "trail-vest", "name": "越野水袋包", "category": "背负系统", "necessity": "必备", "ownedTag": "背包", "why": "贴身携带水、能量补给、急救毯与手机。", "canRent": True, "alt": "5L 左右越野背心包，含水壶/软水袋", "priceRange": [200, 700]},
        {"id": "energy-gel", "name": "能量胶与盐丸", "category": "饮水与食品", "necessity": "建议", "ownedTag": "饮水", "why": "长时间越野需按计划补充碳水与电解质。", "canRent": False, "alt": "按每小时 30–60g 碳水准备，结合个人肠胃测试", "priceRange": [30, 120]},
    ],
    "骑行": [
        {"id": "helmet", "name": "骑行头盔", "category": "专项装备", "necessity": "必备", "ownedTag": "骑行头盔", "why": "头部保护是骑行底线装备。", "canRent": True, "alt": "通过安全认证的自行车头盔", "priceRange": [150, 600]},
        {"id": "bike-lights", "name": "前后车灯", "category": "照明", "necessity": "必备", "ownedTag": "照明", "why": "隧道、阴影与延误至傍晚都需要主动照明和警示。", "canRent": False, "alt": "前灯 + 红色尾灯，检查续航", "priceRange": [60, 250]},
        {"id": "repair-kit", "name": "补胎工具与备用内胎", "category": "修护工具", "necessity": "必备", "ownedTag": "修车", "why": "远离补给点的扎胎需要能自行处理。", "canRent": False, "alt": "撬胎棒、补胎片、便携打气筒、备用内胎", "priceRange": [50, 150]},
    ],
    "滑雪": [
        {"id": "ski-helmet", "name": "头盔与护具", "category": "专项装备", "necessity": "必备", "ownedTag": "雪具", "why": "冰雪运动摔倒冲击大，头盔、护腕护臀不可省略。", "canRent": True, "alt": "雪场可租赁，确认尺码与消毒情况", "priceRange": [200, 800]},
        {"id": "goggles", "name": "雪镜与防晒", "category": "服装与防护", "necessity": "必备", "ownedTag": "雪镜", "why": "雪面反光强、风雪天能见度低。", "canRent": True, "alt": "防雾雪镜 + 高倍防晒唇膏", "priceRange": [150, 600]},
        {"id": "warm-gloves", "name": "防水保暖手套", "category": "服装与防护", "necessity": "必备", "ownedTag": "保暖", "why": "低温与摔倒时手部最先失温或受伤。", "canRent": True, "alt": "防水滑雪手套，备用一副", "priceRange": [100, 400]},
    ],
    "自驾": [
        {"id": "car-safety", "name": "车辆防滑链与三角警示牌", "category": "专项装备", "necessity": "必备", "ownedTag": "车载", "why": "高原垭口雨雪结冰与临时停车都需要。", "canRent": True, "alt": "适配轮胎规格的防滑链、反光背心、警示牌", "priceRange": [150, 500]},
        {"id": "offline-nav", "name": "离线地图与纸质应急卡", "category": "导航与电源", "necessity": "必备", "ownedTag": "导航", "why": "信号盲区需提前下载离线地图并记录路线与联系人。", "canRent": False, "alt": "离线导航 App + 纸质行程卡", "priceRange": [0, 50]},
    ],
    "攀岩": [
        {"id": "climb-helmet", "name": "攀岩头盔", "category": "专项装备", "necessity": "必备", "ownedTag": "绳索", "why": "落石与脱落时保护头部。", "canRent": True, "alt": "UIAA/CE 认证攀岩头盔", "priceRange": [200, 600]},
        {"id": "climb-harness", "name": "安全带与主锁", "category": "专项装备", "necessity": "必备", "ownedTag": "绳索", "why": "攀登与保护的基础装备，需检查磨损与认证。", "canRent": True, "alt": "坐式安全带、丝扣主锁、保护器", "priceRange": [300, 900]},
        {"id": "climb-shoes", "name": "攀岩鞋与镁粉", "category": "鞋靴与足部", "necessity": "建议", "ownedTag": "鞋靴", "why": "提升踩点稳定性，镁粉保持手部干燥。", "canRent": True, "alt": "入门级攀岩鞋 + 镁粉袋", "priceRange": [200, 600]},
    ],
    "水上": [
        {"id": "swim-sun", "name": "防晒衣与防水防晒", "category": "服装与防护", "necessity": "必备", "ownedTag": "防晒", "why": "水面反射紫外线强，长时间暴露易晒伤。", "canRent": False, "alt": "长袖防晒衣 + 海洋友好防晒", "priceRange": [80, 300]},
        {"id": "beach-shoes", "name": "沙滩鞋/防割鞋", "category": "鞋靴与足部", "necessity": "建议", "ownedTag": "鞋靴", "why": "礁石与贝壳可能割伤足底。", "canRent": False, "alt": "包趾沙滩鞋或潜水袜", "priceRange": [50, 200]},
        {"id": "float-aid", "name": "合规浮具/救生衣", "category": "专项装备", "necessity": "必备", "ownedTag": "水上", "why": "水上运动必须确认浮具与俱乐部安全规则。", "canRent": True, "alt": "浮袖/救生衣（按现场要求）", "priceRange": [80, 300]},
    ],
}

GEAR_CATEGORIES = ["鞋靴", "鞋垫", "匹配袜", "背负", "服装", "照明", "导航", "急救", "露营", "其他"]


def _needs_cold_kit(route: dict[str, Any]) -> bool:
    region = str(route.get("region", ""))
    return any(part in region for part in ("川", "甘孜", "江西")) or route.get("type") in ("滑雪", "自驾") or route.get("riskLevel") == "高"


def build_gear_list(route: dict[str, Any], brief: dict[str, Any]) -> dict[str, Any]:
    """按路线与需求条件生成装备清单与缺口（输出 camelCase 字典，供 API 直接返回）。"""
    items: list[dict[str, Any]] = [dict(item) for item in BASE_ITEMS]
    existing_ids = {item["id"] for item in items}

    def add(item: dict[str, Any]) -> None:
        if item["id"] not in existing_ids:
            items.append(dict(item))
            existing_ids.add(item["id"])

    for item in BY_ACTIVITY.get(str(route.get("type")), []):
        add(item)

    if route.get("packStyle") == "重装" or float(route.get("durationHours", 0)) >= 10:
        add({"id": "big-pack", "name": "45–60L 重装背包", "category": "背负系统", "necessity": "必备", "ownedTag": "背包", "why": "长线或重装需携带露营、保暖与补给，背负系统决定舒适与安全。", "canRent": True, "alt": "有腰封与背负调节的登山包 + 防雨罩", "priceRange": [400, 1200]})
        add({"id": "camp-kit", "name": "露营与睡眠装备", "category": "露营装备", "necessity": "建议", "ownedTag": "露营", "why": "长线若遇延误或计划营地扎营，需要适温睡袋与防潮垫。", "canRent": True, "alt": "按温标选择睡袋、轻量帐篷、头灯与炊具", "priceRange": [800, 2500]})

    if _needs_cold_kit(route):
        add({"id": "insulation", "name": "保暖中层与帽手套", "category": "服装与防护", "necessity": "必备", "ownedTag": "保暖", "why": "低温、大风或高海拔环境需分层保暖，预防失温。", "canRent": False, "alt": "抓绒/羽绒中层、保暖帽、手套", "priceRange": [150, 600]})
        add({"id": "emergency-blanket", "name": "应急保温毯", "category": "急救与修护", "necessity": "建议", "ownedTag": "急救", "why": "低成本、轻量，用于等待救援或意外滞留时保温。", "canRent": False, "alt": "铝膜应急毯 + 哨子", "priceRange": [10, 50]})

    if route.get("riskLevel") == "高":
        add({"id": "comm-redundancy", "name": "通信冗余（哨子/卫星通信）", "category": "导航与电源", "necessity": "建议", "ownedTag": "通信", "why": "高风险或信号弱路段需要多一种求助方式。", "canRent": True, "alt": "高频哨 + 可选卫星通信器/对讲机", "priceRange": [20, 3000]})

    if brief.get("party") in ("家庭", "团队"):
        add({"id": "group-kit", "name": "团队公共补给与常用药品", "category": "急救与修护", "necessity": "建议", "ownedTag": "急救", "why": "多人同行需统一携带公共药品、补给与应急联络信息。", "canRent": False, "alt": "按人数分配公共装备，明确领队与收队", "priceRange": [50, 200]})

    owned_raw = brief.get("ownedGear") or []
    owned_tags = {str(tag) for tag in owned_raw if isinstance(tag, (str, int, float))}
    owned_names = {str(name) for name in owned_raw if isinstance(name, (str, int, float))}
    enriched: list[dict[str, Any]] = []
    for item in items:
        enriched.append({**item, "quantity": 1, "owned": item["ownedTag"] in owned_tags or item["name"] in owned_names})

    order = {"必备": 0, "建议": 1, "可选": 2}
    enriched.sort(key=lambda item: order.get(item["necessity"], 9))
    gaps = [item for item in enriched if not item["owned"] and item["necessity"] != "可选"]
    for index, item in enumerate(gaps, 1):
        item["priority"] = index

    estimated = {
        "low": sum(item["priceRange"][0] for item in gaps),
        "high": sum(item["priceRange"][1] for item in gaps),
    }
    notes = [
        "清单为行前决策参考，不替代属地管理方、景区或专业向导要求。",
        "优先补齐“必备”缺口；可租赁或借用替代项后再决定是否购买。",
    ]
    if route.get("riskLevel") == "高":
        notes.append("该路线风险等级较高：请结伴同行、确认通信方案并遵循现场专业人员指引。")
    if route.get("type") in ("攀岩", "水上", "滑雪"):
        notes.append("高风险运动须在专业人员/教练指导下进行，并遵守场地规则。")

    return {
        "items": enriched,
        "gaps": gaps,
        "summary": {
            "total": len(enriched),
            "owned": sum(1 for item in enriched if item["owned"]),
            "missingRequired": sum(1 for item in gaps if item["necessity"] == "必备"),
            "estimatedCost": estimated,
        },
        "notes": notes,
    }
