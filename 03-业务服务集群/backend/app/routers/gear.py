"""装备账本与推荐装备库接口（gear.py）

v0.4 新增推荐装备库：GET/POST /api/gear/recommendations、PUT /api/gear/recommendations/{id}、
POST /api/gear/recommendations/from-post（论坛「推荐装备」帖一键收录，需登录）。
"""
from __future__ import annotations

from fastapi import APIRouter, Request

from ..deps import get_owner, get_settings, get_store, require_user
from ..errors import ApiError
from ..schemas import GearBulkInput, GearFromPostInput, GearInput, GearPatchInput, GearRecommendationInput, GearRecommendationStatusInput
from ..services import community, forum, gear_library
from ..services.ledger import enrich_gear, map_to_ledger_category, sanitize_gear_input

router = APIRouter(prefix="/api/gear", tags=["gear"])


def _safe_input(body: dict, partial: bool = False) -> dict:
    try:
        return sanitize_gear_input(body, partial=partial)
    except ValueError as error:
        raise ApiError(400, "INVALID_GEAR", str(error)) from error


@router.get("")
def list_gear(request: Request):
    store, owner = get_store(request), get_owner(request)
    items = [enrich_gear(item) for item in store.list_records(owner, "gear")]
    total_cost = round(sum(item["metrics"]["totalCost"] for item in items), 2)
    attention = sum(1 for item in items if item["health"]["level"] != "良好")
    return {"items": items, "summary": {"count": len(items), "totalCost": total_cost, "attention": attention}}


@router.post("", status_code=201)
def create_gear(body: GearInput, request: Request):
    store, owner = get_store(request), get_owner(request)
    data = _safe_input(body.model_dump(by_alias=True))
    record = {"brand": "", "size": "", "purchaseDate": "", "notes": "", "purchasePrice": 0, "uses": 0, "distanceKm": 0, "washCount": 0, **data}
    item = store.create_record(owner, "gear", record)
    return {"item": enrich_gear(item)}


@router.post("/bulk", status_code=201)
def create_gear_bulk(body: GearBulkInput, request: Request):
    """v0.5 拍照识别确认后的批量入库：先整体校验（含类别枚举/数值非负），任一条非法整体 400 不部分写入。"""
    store, owner = get_store(request), get_owner(request)
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(body.items, start=1):
        try:
            data = _safe_input(item.model_dump(by_alias=True))
        except ApiError as error:
            raise ApiError(400, "INVALID_GEAR", f"第 {index} 件装备无效：{error.message}") from error
        normalized.append({"brand": "", "size": "", "purchaseDate": "", "notes": "", "purchasePrice": 0, "uses": 0, "distanceKm": 0, "washCount": 0, **data})
    created = store.create_records(owner, "gear", normalized)
    return {"items": [enrich_gear(item) for item in created], "count": len(created)}


@router.api_route("/{item_id}", methods=["PATCH", "PUT"])
def update_gear(item_id: str, body: GearPatchInput, request: Request):
    store, owner = get_store(request), get_owner(request)
    patch = _safe_input(body.model_dump(by_alias=True, exclude_unset=True), partial=True)
    updated = store.update_record(owner, "gear", item_id, patch)
    if not updated:
        raise ApiError(404, "GEAR_NOT_FOUND", "装备记录不存在")
    return {"item": enrich_gear(updated)}


@router.delete("/{item_id}")
def delete_gear(item_id: str, request: Request):
    store, owner = get_store(request), get_owner(request)
    if not store.delete_record(owner, "gear", item_id):
        raise ApiError(404, "GEAR_NOT_FOUND", "装备记录不存在")
    return {"ok": True}


# ---------------- 公共装备库（v0.8：公开只读，不要求登录） ----------------
@router.get("/library")
def list_gear_library(request: Request, q: str = "", category: str = "", activity: str = ""):
    """内置公共装备库：品类级参考价、非实时价格、不含品牌型号与购买链接；支持关键词/品类/适用运动过滤。"""
    items = gear_library.filter_library(q=q, category=category, activity=activity)
    for item in items:
        item["ledgerCategory"] = map_to_ledger_category(item["category"])
    all_items = gear_library.library_items()
    return {
        "version": get_settings(request).version,
        "items": items,
        "total": len(items),
        "source": gear_library.LIBRARY_SOURCE,
        "updatedAt": gear_library.LIBRARY_UPDATED_AT,
        "categories": list(dict.fromkeys(item["category"] for item in all_items)),
        "activities": list(dict.fromkeys(act for item in all_items for act in item["activities"])),
    }


# ---------------- 推荐装备库（v0.4） ----------------
@router.get("/recommendations")
def list_recommendations(request: Request, source: str = "", category: str = "", q: str = ""):
    store, owner = get_store(request), get_owner(request)
    items = community.list_recommendations(store, owner, source, category, q)
    return {"items": items, "total": len(items)}


@router.post("/recommendations", status_code=201)
def create_recommendation(body: GearRecommendationInput, request: Request):
    store, owner = get_store(request), get_owner(request)
    try:
        item, created = community.add_recommendation(store, owner, body.model_dump(by_alias=True))
    except ValueError as error:
        raise ApiError(400, "INVALID_RECOMMENDATION", str(error)) from error
    return {"item": item, "created": created}


@router.put("/recommendations/{rec_id}")
def update_recommendation(rec_id: str, body: GearRecommendationStatusInput, request: Request):
    store, owner = get_store(request), get_owner(request)
    try:
        item = community.update_recommendation_status(store, owner, rec_id, body.status)
    except ValueError as error:
        raise ApiError(400, "INVALID_STATUS", str(error)) from error
    if not item:
        raise ApiError(404, "RECOMMENDATION_NOT_FOUND", "推荐装备不存在")
    return {"item": item}


@router.post("/recommendations/from-post", status_code=201)
def create_recommendation_from_post(body: GearFromPostInput, request: Request):
    user, _ = require_user(request)
    store, owner = get_store(request), get_owner(request)
    post = forum.get_post(store, owner, body.post_id)
    if not post:
        raise ApiError(404, "POST_NOT_FOUND", "帖子不存在")
    if post["category"] != "gear" or not post["gearName"]:
        raise ApiError(400, "NOT_GEAR_POST", "仅「推荐装备」分类且填写了装备名的帖子可收录到装备库")
    data = {
        "name": post["gearName"],
        "category": "其他",
        "reason": post["title"],
        "sourceType": "forum",
        "sourcePostId": post["id"],
        "sourceTitle": post["title"],
        "authorName": post["authorName"],
        "retrievedAt": post["createdAt"],
        "uncertainty": "来自论坛用户分享，非平台实测；请结合帖子内容与自身需求判断。",
    }
    try:
        item, created = community.add_recommendation(store, owner, data)
    except ValueError as error:
        raise ApiError(400, "INVALID_RECOMMENDATION", str(error)) from error
    return {"item": item, "created": created}
