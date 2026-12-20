"""Agent 接口（agent.py）：自然语言对话并调度规则工具，可选 LLM SDK 摘要。"""
from __future__ import annotations

from fastapi import APIRouter, Request

from ..deps import get_owner, get_settings, get_store, optional_auth
from ..schemas import AgentChatInput
from ..services import agent as agent_service

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/chat")
async def chat(body: AgentChatInput, request: Request):
    brief = body.brief.model_dump(by_alias=True) if body.brief else None
    resolved = optional_auth(request)
    user_id = resolved[0]["id"] if resolved else None
    return await agent_service.chat(get_store(request), get_settings(request), get_owner(request), body.message, brief, user_id)
