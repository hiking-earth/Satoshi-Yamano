"""路线、需求解析与规划接口（routes.py）。"""
from __future__ import annotations

from fastapi import APIRouter, Request

from ..data import get_route, get_routes
from ..deps import get_settings, get_store, optional_auth
from ..errors import ApiError
from ..schemas import BriefInput, BriefParseInput
from ..services import planner
from ..services.agent import summarize_plan
from ..services.weather import fetch_weather_window

router = APIRouter(prefix="/api", tags=["routes"])


def _summary(route: dict) -> dict:
    return {key: value for key, value in route.items() if key not in ("elevationProfile", "track")}


@router.get("/routes")
def list_routes(request: Request):
    settings = get_settings(request)
    return {"version": settings.version, "routes": [_summary(route) for route in get_routes()]}


@router.get("/routes/{route_id}")
def route_detail(route_id: str):
    route = get_route(route_id)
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
    plan = planner.build_plan(raw)
    if plan["options"]:
        top = plan["options"][0]
        center = top["route"]["center"]
        weather = await fetch_weather_window(center["lat"], center["lon"], plan["brief"].get("date", ""), offline=settings.weather_offline)
        plan["weather"] = {**weather, "targetRouteId": top["route"]["id"], "targetRouteName": top["route"]["name"]}
    resolved = optional_auth(request)
    user_id = resolved[0]["id"] if resolved else None
    plan = await summarize_plan(settings, plan, get_store(request), user_id)
    return {"version": settings.version, **plan}
