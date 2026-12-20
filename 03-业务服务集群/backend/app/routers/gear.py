"""装备账本接口（gear.py）。"""
from __future__ import annotations

from fastapi import APIRouter, Request

from ..deps import get_owner, get_store
from ..errors import ApiError
from ..schemas import GearInput, GearPatchInput
from ..services.ledger import enrich_gear, sanitize_gear_input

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
