"""Agent 接口（agent.py）

职责：自然语言对话并调度规则工具（可选 LLM 摘要），以及 v0.4 的对话历史读取与清空。
- POST /api/agent/chat：兼容旧字段 {reply, mode, model, trace, generatedAt, plan?}，新增可选
  recommendations {routes[], gear[]} 与 mapFocus；每轮自动落入 agent_messages（按 owner 保留最近 50 条）。
- GET /api/agent/messages：读取当前 owner（登录用户或匿名 clientId）的最近对话。
- DELETE /api/agent/messages：清空当前对话（不影响装备、路线与方案）。
"""
from __future__ import annotations

from fastapi import APIRouter, File, Form, Request, UploadFile

from ..deps import get_owner, get_settings, get_store, optional_auth
from ..schemas import AgentChatInput
from ..services import agent as agent_service
from ..services import community, speech, vision

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/chat")
async def chat(body: AgentChatInput, request: Request):
    brief = body.brief.model_dump(by_alias=True) if body.brief else None
    if body.route_id:
        brief = {**(brief or {}), "routeId":body.route_id}
    resolved = optional_auth(request)
    user_id = resolved[0]["id"] if resolved else None
    return await agent_service.chat(get_store(request), get_settings(request), get_owner(request), body.message, brief, user_id)


@router.post("/gear-scan")
async def gear_scan(request: Request, image: UploadFile = File(...), hint: str = Form(default="")):
    """拍照识别装备：图片只读入内存，校验魔数后交平台多模态模型，不落盘不入库。"""
    data = await image.read()
    return await vision.scan_gear(get_settings(request), get_owner(request), data, hint)


@router.post("/transcribe")
async def transcribe(
    request: Request,
    audio: UploadFile = File(...),
    durationMs: str = Form(default=""),
    platform: str = Form(default=""),
):
    """语音转写：音频只读入内存，转写文本回填输入框（不自动发送）。"""
    data = await audio.read()
    duration: int | None = None
    raw_duration = (durationMs or "").strip()
    if raw_duration:
        try:
            duration = int(float(raw_duration))
        except ValueError:
            duration = None
    return await speech.transcribe(
        get_settings(request), get_owner(request), data,
        declared_mime=image_mime(audio), filename=audio.filename or "",
        duration_ms=duration, platform=platform,
    )


def image_mime(upload: UploadFile) -> str:
    return (upload.content_type or "").split(";")[0].strip().lower()


@router.get("/messages")
def list_messages(request: Request):
    return {"items": community.list_agent_messages(get_store(request), get_owner(request))}


@router.delete("/messages")
def clear_messages(request: Request):
    removed = community.clear_agent_messages(get_store(request), get_owner(request))
    return {"ok": True, "removed": removed}
