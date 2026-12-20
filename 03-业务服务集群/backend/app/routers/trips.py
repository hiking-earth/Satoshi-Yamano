"""行程与复盘接口（trips.py）。"""
from __future__ import annotations

from fastapi import APIRouter, Request

from ..deps import get_owner, get_store
from ..errors import ApiError
from ..schemas import TripCreateInput, TripPatchInput
from ..services.ledger import build_trip_report

router = APIRouter(prefix="/api/trips", tags=["trips"])


def _with_report(trip: dict) -> dict:
    return {**trip, "report": build_trip_report(trip)}


@router.get("")
def list_trips(request: Request):
    store, owner = get_store(request), get_owner(request)
    return {"items": [_with_report(trip) for trip in store.list_records(owner, "trips")]}


@router.post("", status_code=201)
def create_trip(body: TripCreateInput, request: Request):
    store, owner = get_store(request), get_owner(request)
    title = (body.title or body.route_name or "").strip()[:100]
    if not title:
        raise ApiError(400, "INVALID_TRIP", "行程标题不能为空")
    plan_raw = body.plan or {}
    record = {
        "title": title,
        "routeId": (body.route_id or "")[:80],
        "routeName": (body.route_name or "")[:100],
        "date": (body.date or "")[:10],
        "status": body.status,
        "role": (body.role or "")[:20],
        "plan": {
            "distanceKm": float(plan_raw.get("distanceKm") or 0),
            "ascentM": float(plan_raw.get("ascentM") or 0),
            "durationHours": float(plan_raw.get("durationHours") or 0),
            "difficulty": str(plan_raw.get("difficulty") or "")[:20],
        },
        "actual": {"distanceKm": 0, "ascentM": 0, "durationHours": 0, **(body.actual or {})},
        "gearUsed": list(body.gear_used or [])[:50],
        "feedback": body.feedback or {},
    }
    trip = store.create_record(owner, "trips", record)
    return {"trip": _with_report(trip)}


@router.get("/{trip_id}")
def get_trip(trip_id: str, request: Request):
    store, owner = get_store(request), get_owner(request)
    trip = store.get_record(owner, "trips", trip_id)
    if not trip:
        raise ApiError(404, "TRIP_NOT_FOUND", "行程不存在")
    return {"trip": _with_report(trip)}


@router.api_route("/{trip_id}", methods=["PATCH", "PUT"])
def update_trip(trip_id: str, body: TripPatchInput, request: Request):
    store, owner = get_store(request), get_owner(request)
    existing = store.get_record(owner, "trips", trip_id)
    if not existing:
        raise ApiError(404, "TRIP_NOT_FOUND", "行程不存在")
    patch: dict = {}
    if body.title is not None:
        patch["title"] = body.title.strip()[:100]
    if body.status is not None:
        patch["status"] = body.status
    if body.actual is not None:
        old = existing.get("actual") or {}
        def num(key: str) -> float:
            value = body.actual.get(key, old.get(key, 0)) if body.actual else old.get(key, 0)
            try:
                return float(value)
            except (TypeError, ValueError):
                return float(old.get(key) or 0)
        patch["actual"] = {
            "distanceKm": num("distanceKm"),
            "ascentM": num("ascentM"),
            "durationHours": num("durationHours"),
            "weatherNote": str(body.actual.get("weatherNote", old.get("weatherNote", "")))[:200],
        }
    if body.feedback is not None:
        patch["feedback"] = {**(existing.get("feedback") or {}), **body.feedback}
    if body.gear_used is not None:
        patch["gearUsed"] = [str(item)[:80] for item in body.gear_used[:50]]
    if patch:
        merged = {**existing, **patch}
        patch["report"] = build_trip_report(merged)
    trip = store.update_record(owner, "trips", trip_id, patch)
    return {"trip": _with_report(trip)}


@router.delete("/{trip_id}")
def delete_trip(trip_id: str, request: Request):
    store, owner = get_store(request), get_owner(request)
    if not store.delete_record(owner, "trips", trip_id):
        raise ApiError(404, "TRIP_NOT_FOUND", "行程不存在")
    return {"ok": True}
