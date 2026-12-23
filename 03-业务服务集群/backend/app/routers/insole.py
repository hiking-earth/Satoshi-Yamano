"""足垫数据接口（insole.py）：特征帧解算、确定性模拟与会话记录。"""
from __future__ import annotations

from fastapi import APIRouter, Request

from ..deps import get_owner, get_store
from ..errors import ApiError
from ..schemas import InsoleSessionInput, InsoleSimulateInput
from ..services.insole import ACTIVITY_LABELS, compute_insole_metrics, simulate_insole_session

router = APIRouter(prefix="/api/insole", tags=["insole"])


@router.get("/sessions")
def list_sessions(request: Request):
    store, owner = get_store(request), get_owner(request)
    return {"items": store.list_records(owner, "insole")}


@router.post("/sessions", status_code=201)
def create_session(body: InsoleSessionInput, request: Request):
    store, owner = get_store(request), get_owner(request)
    try:
        metrics = compute_insole_metrics(body.frames)
    except ValueError as error:
        raise ApiError(400, "INVALID_FRAMES", str(error)) from error
    session = store.create_record(owner, "insole", {
        "name": body.name.strip()[:60] or "足垫记录",
        "activity": body.activity,
        "source": "frames",
        "metrics": metrics,
    })
    return {"session": session}


@router.post("/simulate", status_code=201)
def simulate(body: InsoleSimulateInput, request: Request):
    store, owner = get_store(request), get_owner(request)
    result = simulate_insole_session(body.duration_sec, body.activity, body.seed)
    session = store.create_record(owner, "insole", {
        "name": f"模拟{ACTIVITY_LABELS.get(body.activity, '徒步')} {max(1, round(min(1800, max(30, body.duration_sec)) / 60))} 分钟",
        "activity": body.activity,
        "source": "simulated",
        "metrics": result["metrics"],
        "frameCount": len(result["frames"]),
    })
    return {"session": session}


@router.get("/sessions/{session_id}")
def get_session(session_id: str, request: Request):
    store, owner = get_store(request), get_owner(request)
    session = store.get_record(owner, "insole", session_id)
    if not session:
        raise ApiError(404, "INSOLE_NOT_FOUND", "足垫记录不存在")
    return {"session": session}
