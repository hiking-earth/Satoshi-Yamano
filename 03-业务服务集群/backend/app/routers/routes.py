"""路线、需求解析与规划接口（routes.py）

v0.4 扩展：GET /api/routes 支持 q/activity/difficulty/duration/region 过滤（无参数时保持旧行为）；
新增 /api/me/routes 我的路线（收藏 / 手动规划 / AI 推荐）CRUD，写入接口统一 PUT/PATCH 兼容。
"""
from __future__ import annotations

from fastapi import APIRouter, Request

from ..data import get_route, get_routes
from ..deps import get_owner, get_settings, get_store, optional_auth
from ..errors import ApiError
from ..schemas import BriefInput, BriefParseInput, UserRouteInput, UserRoutePatchInput
from ..services import catalog, community, ledger, planner
from ..services.agent import summarize_plan
from ..services.weather import fetch_weather_window

router = APIRouter(prefix="/api", tags=["routes"])


def _summary(route: dict) -> dict:
    return {key: value for key, value in route.items() if key not in ("elevationProfile", "track")}


@router.get("/routes")
def list_routes(
    request: Request,
    q: str = "",
    activity: str = "",
    difficulty: str = "",
    duration: str = "",
    region: str = "",
):
    settings = get_settings(request)
    routes = get_routes()
    keyword = q.strip().lower()
    items = []
    for route in routes:
        if keyword and keyword not in f"{route['name']} {route['region']} {route.get('summary', '')} {route.get('type', '')} {route.get('difficulty', '')}".lower():
            continue
        if activity and activity not in ("不限", "全部") and route.get("type") != activity:
            continue
        if difficulty and route.get("difficulty") != difficulty:
            continue
        if region and region not in route.get("region", ""):
            continue
        if duration:
            hours = float(route.get("durationHours") or 0)
            raw = duration.strip().lower()
            is_plus = raw.endswith("+")
            try:
                limit = float(raw.rstrip("h+"))
            except ValueError:
                limit = 0
            if limit > 0:
                # 时长筛选：按「半日 4h / 1 日 8h / 2 日+ 16h」分档，±50% 容差避免边界路线被误杀
                if is_plus and hours < limit:
                    continue
                if not is_plus and abs(hours - limit) > limit * 0.6:
                    continue
        items.append(_summary(route))
    return {"version": settings.version, "routes": items}


@router.get("/routes/recommended")
def recommended_routes(request: Request, season: str = "", limit: int = 6):
    """v0.8 季节推荐榜单：公共路线库按季节规则排序；season 缺省按当前月份判定。"""
    try:
        ranked = planner.rank_recommended(season, limit, catalog.candidates(get_settings(request).data_dir,{})[0])
    except ValueError as error:
        raise ApiError(400, "INVALID_ROUTE_QUERY", str(error)) from error
    ranked["items"] = [{**r, **catalog.classify(r)} for r in ranked["items"]]
    return {"version": get_settings(request).version, **ranked}


@router.get("/routes/{route_id}")
def route_detail(route_id: str, request: Request):
    route = get_route(route_id)
    if route_id.startswith("ext-"):
        pool, _, _ = catalog.candidates(get_settings(request).data_dir, {"routeId":route_id})
        route = pool[0] if pool else None
    if not route:
        raise ApiError(404, "ROUTE_NOT_FOUND", "路线不存在")
    return {"route": route}


@router.post("/brief/parse")
def parse_brief(body: BriefParseInput):
    brief = planner.normalize_brief({"query": body.text})
    return {"brief": brief, "hints": brief.get("parsedHints", []), "followUps": planner.build_follow_ups(brief)}


@router.post("/plan")
async def create_plan(body: BriefInput, request: Request):
    settings = get_settings(request)
    raw = body.model_dump(by_alias=True)
    plan = catalog.make_plan(raw, catalog.candidates(settings.data_dir,raw))
    if plan["options"]:
        top = plan["options"][0]
        center = top["route"]["center"]
        weather = await fetch_weather_window(center["lat"], center["lon"], plan["brief"].get("date", ""), offline=settings.weather_offline)
        plan["weather"] = {**weather, "targetRouteId": top["route"]["id"], "targetRouteName": top["route"]["name"]}
    resolved = optional_auth(request)
    user_id = resolved[0]["id"] if resolved else None
    if plan["options"]:
        plan = await summarize_plan(settings, plan, get_store(request), user_id)
    return {"version": settings.version, **plan}


# ---------------- 我的路线（v0.4） ----------------
@router.get("/me/routes")
def list_my_routes(request: Request, source: str = "", q: str = ""):
    store, owner = get_store(request), get_owner(request)
    items = community.list_user_routes(store, owner, source, q)
    # 只向当前用户的已授权记录补充项目标签，不返回其他用户的计数。
    if items:
        lookup = {r["id"]: r for r in catalog.directory(get_settings(request).data_dir)}
        for r in items:
            linked=lookup.get(r.get("libraryRouteId"))
            r.update(catalog.classify(linked or r))
            if str(r.get("libraryRouteId") or "").startswith("ext-"):
                r["catalogNotice"]="资料已下线" if not linked else "；".join(linked["reasons"][:2])
    return {"items": items, "total": len(items)}


@router.post("/me/routes", status_code=201)
def create_my_route(body: UserRouteInput, request: Request):
    store, owner = get_store(request), get_owner(request)
    raw = body.model_dump(by_alias=True)
    try:
        checked = ledger.validate_user_route_fields(raw, partial=False)
        item = community.create_user_route(store, owner, {**raw, **checked})
    except ValueError as error:
        raise ApiError(400, "INVALID_ROUTE", str(error)) from error
    return {"item": item}


@router.api_route("/me/routes/{route_id}", methods=["PUT", "PATCH"])
def update_my_route(route_id: str, body: UserRoutePatchInput, request: Request):
    store, owner = get_store(request), get_owner(request)
    raw = body.model_dump(by_alias=True, exclude_unset=True)
    try:
        checked = ledger.validate_user_route_fields(raw, partial=True)
        item = community.update_user_route(store, owner, route_id, {**raw, **checked})
    except ValueError as error:
        raise ApiError(400, "INVALID_ROUTE", str(error)) from error
    if not item:
        raise ApiError(404, "ROUTE_NOT_FOUND", "我的路线不存在")
    return {"item": item}


@router.delete("/me/routes/{route_id}")
def delete_my_route(route_id: str, request: Request):
    store, owner = get_store(request), get_owner(request)
    if not community.delete_user_route(store, owner, route_id):
        raise ApiError(404, "ROUTE_NOT_FOUND", "我的路线不存在")
    return {"ok": True}
