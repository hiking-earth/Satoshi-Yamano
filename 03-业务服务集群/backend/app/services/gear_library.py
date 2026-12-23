"""公共装备库数据（app/services/gear_library.py）

职责：v0.8 新增「装备库」公共只读数据源（内置装备库，≥18 条），同时作为 Agent 联网搜索失败时的回退库。
字段：id / name / category（装备库品类，写入台账前经 ledger.map_to_ledger_category 映射）/ activities（适用运动）/
priceRange（品类级参考价区间，非实时价格）/ reason（推荐理由，来自通用户外常识，不涉及医疗功效）/
source（固定「内置装备库」）/ updatedAt / uncertainty（不确定项提示）。
红线：不写具体品牌型号与购买链接，不宣称医疗功效；参考价仅品类级估算，以商家页面为准。
"""
from __future__ import annotations

from typing import Any

LIBRARY_SOURCE = "内置装备库"
LIBRARY_UPDATED_AT = "2026-12-20"
LIBRARY_UNCERTAINTY = "品类级参考价，非实时价格；不含具体品牌型号与购买链接，请以商家页面与自身需求为准。"
ACTIVITIES = ["徒步登山", "越野跑", "骑行", "滑雪", "自驾", "攀岩", "水上"]

# 18 条精选公共装备条目（覆盖 鞋靴/背包/服装/照明/护具/配件/饮水/安全/消耗品/其他 与 7 类运动）
RAW_GEAR: list[dict[str, Any]] = [
    {"id": "gl-hiking-boots", "name": "中帮防水徒步鞋", "category": "鞋靴", "activities": ["徒步登山", "越野跑", "自驾", "攀岩"], "priceRange": [500, 1200], "reason": "中帮护踝、防水膜应对湿滑与碎石路段，是单日山野徒步的核心装备。"},
    {"id": "gl-trail-shoes", "name": "轻量越野跑鞋（抓地大底）", "category": "鞋靴", "activities": ["越野跑", "徒步登山"], "priceRange": [400, 1000], "reason": "深齿大底提升湿滑土路抓地力，鞋面透气排汗适合中短距离跑山。"},
    {"id": "gl-hiking-socks", "name": "美利奴羊毛徒步袜", "category": "其他", "activities": ["徒步登山", "越野跑", "滑雪", "攀岩"], "priceRange": [60, 180], "reason": "羊毛混纺减少水泡与异味，中高筒包覆脚踝并搭配鞋垫使用。"},
    {"id": "gl-insole", "name": "缓震运动鞋垫", "category": "其他", "activities": ["徒步登山", "越野跑", "骑行", "滑雪"], "priceRange": [50, 200], "reason": "替换原装薄垫提升缓冲与贴合，需按鞋码裁剪并定期检查磨损。"},
    {"id": "gl-daypack", "name": "双肩徒步背包 20–35L", "category": "背包", "activities": ["徒步登山", "自驾", "攀岩"], "priceRange": [250, 800], "reason": "带腰带与胸扣分散负重，容量按 1 日到 2 日行程选择。"},
    {"id": "gl-trail-vest", "name": "越野跑水袋背心 5–10L", "category": "背包", "activities": ["越野跑"], "priceRange": [300, 900], "reason": "贴合跑动不晃动，前置软水壶便于补给。"},
    {"id": "gl-base-layer", "name": "速干排汗内层衣", "category": "服装", "activities": ["徒步登山", "越野跑", "骑行", "滑雪", "攀岩"], "priceRange": [150, 400], "reason": "贴身排汗避免棉质吸汗后失温，按季节选择薄厚。"},
    {"id": "gl-shell", "name": "轻量硬壳冲锋衣", "category": "服装", "activities": ["徒步登山", "越野跑", "骑行", "滑雪", "自驾", "攀岩"], "priceRange": [600, 2000], "reason": "防风防雨的最外层保险，山区天气变化快时必备。"},
    {"id": "gl-insulation", "name": "轻量抓绒/羽绒中层", "category": "服装", "activities": ["徒步登山", "滑雪", "自驾", "攀岩"], "priceRange": [200, 800], "reason": "休息与高海拔时保温，按温度选择抓绒或羽绒。"},
    {"id": "gl-headlamp", "name": "头灯（含备用电池）", "category": "照明", "activities": ["徒步登山", "越野跑", "滑雪", "自驾", "攀岩"], "priceRange": [100, 350], "reason": "行程延误或天黑时解放双手，比手机照明更可靠。"},
    {"id": "gl-poles", "name": "登山杖（一对）", "category": "配件", "activities": ["徒步登山", "攀岩"], "priceRange": [120, 500], "reason": "长下坡减少膝部负担，湿滑路面提升平衡。"},
    {"id": "gl-bottle", "name": "保温水壶 / 软水壶", "category": "饮水", "activities": ["徒步登山", "越野跑", "骑行", "滑雪", "自驾", "攀岩", "水上"], "priceRange": [80, 300], "reason": "按行程时长与补给点规划饮水，冬季优先保温壶。"},
    {"id": "gl-firstaid", "name": "急救包与保温毯", "category": "安全", "activities": ["徒步登山", "越野跑", "骑行", "滑雪", "自驾", "攀岩", "水上"], "priceRange": [80, 250], "reason": "创可贴、弹性绷带、消毒片与保温毯应对常见擦伤与失温风险。"},
    {"id": "gl-helmet-climb", "name": "攀岩头盔与安全带", "category": "护具", "activities": ["攀岩"], "priceRange": [600, 1600], "reason": "落石防护与坠落制动的基础个人防护装备，需按规范检查。"},
    {"id": "gl-goggle", "name": "滑雪护目镜与面罩", "category": "护具", "activities": ["滑雪"], "priceRange": [200, 900], "reason": "雪面强反光与寒风环境下保护眼睛和面部。"},
    {"id": "gl-bike-helmet", "name": "骑行头盔与手套", "category": "护具", "activities": ["骑行"], "priceRange": [200, 800], "reason": "头盔是骑行必需护具，手套缓解长途握把麻木。"},
    {"id": "gl-lifejacket", "name": "救生衣（合格浮力等级）", "category": "护具", "activities": ["水上"], "priceRange": [150, 500], "reason": "水上活动必备浮力装备，须选择合格产品并正确穿戴。"},
    {"id": "gl-car-kit", "name": "车载充气泵与拖车绳", "category": "配件", "activities": ["自驾"], "priceRange": [150, 500], "reason": "非铺装路面胎压调整与脱困应急使用。"},
    {"id": "gl-sun-care", "name": "防晒与驱蚊用品", "category": "消耗品", "activities": ["徒步登山", "越野跑", "骑行", "自驾", "攀岩", "水上"], "priceRange": [40, 150], "reason": "高海拔与林区紫外线、蚊虫防护。"},
    {"id": "gl-drybag", "name": "防水袋 / 电子产品防水套", "category": "配件", "activities": ["水上", "徒步登山", "骑行", "滑雪"], "priceRange": [30, 150], "reason": "保护手机、证件与备用衣物免受雨水或浸水影响。"},
]


def library_items() -> list[dict[str, Any]]:
    """返回带统一来源、更新时间与不确定项说明的公共装备库副本。"""
    return [
        {
            "id": item["id"],
            "name": item["name"],
            "category": item["category"],
            "activities": list(item["activities"]),
            "priceRange": list(item["priceRange"]),
            "reason": item["reason"],
            "source": LIBRARY_SOURCE,
            "updatedAt": LIBRARY_UPDATED_AT,
            "uncertainty": LIBRARY_UNCERTAINTY,
        }
        for item in RAW_GEAR
    ]


def filter_library(q: str = "", category: str = "", activity: str = "") -> list[dict[str, Any]]:
    """按关键词（名称/类别/理由/适用运动）、品类与运动过滤公共装备库；均为空时返回全部。"""
    keyword = (q or "").strip().lower()
    cat = (category or "").strip()
    act = (activity or "").strip()
    items = library_items()
    if cat and cat not in ("全部", "不限"):
        items = [item for item in items if item["category"] == cat]
    if act and act not in ("全部", "不限"):
        items = [item for item in items if act in item["activities"]]
    if keyword:
        items = [
            item for item in items
            if keyword in f"{item['name']} {item['category']} {item['reason']} {' '.join(item['activities'])}".lower()
        ]
    return items
