"""接口请求模型（schemas.py）

职责：用 Pydantic 校验所有请求体；字段采用 snake_case，外部 JSON 通过 alias_generator 统一为 camelCase，
与前端 TypeScript 契约保持一致。响应体由业务层直接输出 camelCase 字典。
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


def to_camel(value: str) -> str:
    head, *rest = value.split("_")
    return head + "".join(part.title() for part in rest)


class ApiModel(BaseModel):
    """统一允许 camelCase 输入与 snake_case 内部字段。"""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="ignore")


class BriefInput(ApiModel):
    route_id: str = Field(default="", max_length=80)
    query: str = Field(default="", max_length=300)
    activity: str = Field(default="不限", max_length=20)
    hours: float | None = None
    fitness: str = Field(default="", max_length=10)
    date: str = Field(default="", max_length=10)
    party: str = Field(default="", max_length=10)
    budget: float | None = None
    risk_tolerance: str = Field(default="均衡", max_length=10)
    owned_gear: list[str] = Field(default_factory=list)
    emergency_contact: str = Field(default="", max_length=100)


class BriefParseInput(ApiModel):
    text: str = Field(default="", max_length=300)


class GearInput(ApiModel):
    name: str = Field(default="", max_length=80)
    category: str = Field(default="其他", max_length=20)
    brand: str = Field(default="", max_length=60)
    size: str = Field(default="", max_length=30)
    purchase_date: str = Field(default="", max_length=10)
    purchase_price: float = 0
    uses: float = 0
    distance_km: float = 0
    wash_count: float = 0
    notes: str = Field(default="", max_length=300)


class GearPatchInput(ApiModel):
    name: str | None = Field(default=None, max_length=80)
    category: str | None = Field(default=None, max_length=20)
    brand: str | None = Field(default=None, max_length=60)
    size: str | None = Field(default=None, max_length=30)
    purchase_date: str | None = Field(default=None, max_length=10)
    purchase_price: float | None = None
    uses: float | None = None
    distance_km: float | None = None
    wash_count: float | None = None
    notes: str | None = Field(default=None, max_length=300)


class GearBulkInput(ApiModel):
    """v0.5 批量入库（拍照识别确认后一次写入 1–10 件，整体原子校验）。"""
    items: list[GearInput] = Field(min_length=1, max_length=10)


class TripCreateInput(ApiModel):
    title: str = Field(default="", max_length=100)
    route_id: str = Field(default="", max_length=80)
    route_name: str = Field(default="", max_length=100)
    date: str = Field(default="", max_length=10)
    status: Literal["planned", "completed"] = "planned"
    role: str = Field(default="", max_length=20)
    plan: dict[str, Any] = Field(default_factory=dict)
    actual: dict[str, Any] = Field(default_factory=dict)
    gear_used: list[str] = Field(default_factory=list)
    feedback: dict[str, Any] = Field(default_factory=dict)


class TripPatchInput(ApiModel):
    title: str | None = Field(default=None, max_length=100)
    status: Literal["planned", "completed"] | None = None
    actual: dict[str, Any] | None = None
    feedback: dict[str, Any] | None = None
    gear_used: list[str] | None = None


class InsoleSessionInput(ApiModel):
    name: str = Field(default="足垫记录", max_length=60)
    # v0.8：新增滑雪 ski / 攀岩 climb / 骑行 ride（非步态或低步频场景的示意模拟）
    activity: Literal["walk", "run", "ski", "climb", "ride"] = "walk"
    frames: list[dict[str, Any]] = Field(default_factory=list)


class InsoleSimulateInput(ApiModel):
    activity: Literal["walk", "run", "ski", "climb", "ride"] = "walk"
    duration_sec: int = 600
    seed: int = 20261220


class EmailCodeInput(ApiModel):
    email: EmailStr
    purpose: Literal["register", "login", "reset"] = "register"


class RegisterInput(ApiModel):
    email: EmailStr
    code: str = Field(min_length=4, max_length=8)
    password: str = Field(min_length=8, max_length=128)
    nickname: str = Field(default="", max_length=30)


class LoginInput(ApiModel):
    email: EmailStr
    password: str | None = Field(default=None, max_length=128)
    code: str | None = Field(default=None, min_length=4, max_length=8)


class ResetPasswordInput(ApiModel):
    email: EmailStr
    code: str = Field(min_length=4, max_length=8)
    new_password: str = Field(min_length=8, max_length=128)


class UpdateProfileInput(ApiModel):
    nickname: str = Field(min_length=1, max_length=30)


class DeleteAccountInput(ApiModel):
    password: str = Field(min_length=8, max_length=128)


class AgentChatInput(ApiModel):
    route_id: str = Field(default="", max_length=80)
    message: str = Field(min_length=1, max_length=500)
    brief: BriefInput | None = None


class LLMConfigInput(ApiModel):
    mode: Literal["default", "custom"] = "default"
    base_url: str = Field(default="", max_length=300)
    api_key: str = Field(default="", max_length=256)
    model: str = Field(default="", max_length=80)


# ---------------- v0.4：我的路线 / 推荐装备 / 论坛 / 偏好 ----------------
class UserRouteInput(ApiModel):
    source: Literal["ai", "manual", "favorite"] = "manual"
    library_route_id: str = Field(default="", max_length=80)
    # 非空校验由 ledger.validate_user_route_fields 统一处理（返回 400 INVALID_ROUTE 中文消息）
    title: str = Field(default="", max_length=100)
    activity: str = Field(default="", max_length=30)
    summary: str = Field(default="", max_length=400)
    distance_km: float = 0
    ascent_m: float = 0
    duration_hours: float = 0
    difficulty: str = Field(default="", max_length=20)
    score: float = 0
    lat: float | None = None
    lon: float | None = None
    plan: dict[str, Any] = Field(default_factory=dict)


class UserRoutePatchInput(ApiModel):
    title: str | None = Field(default=None, max_length=100)
    summary: str | None = Field(default=None, max_length=400)
    source: Literal["ai", "manual", "favorite"] | None = None
    # v0.8：已登记字段可部分更新（边界由 ledger.validate_user_route_fields 统一校验）
    activity: str | None = Field(default=None, max_length=30)
    difficulty: str | None = Field(default=None, max_length=20)
    distance_km: float | None = None
    ascent_m: float | None = None
    duration_hours: float | None = None
    score: float | None = None
    lat: float | None = None
    lon: float | None = None
    plan: dict[str, Any] | None = None


class GearRecommendationInput(ApiModel):
    name: str = Field(min_length=2, max_length=80)
    category: str = Field(default="其他", max_length=20)
    price_range: list[float] = Field(default_factory=list)
    reason: str = Field(default="", max_length=400)
    source_type: Literal["ai", "forum", "builtin"] = "builtin"
    source_url: str = Field(default="", max_length=500)
    source_title: str = Field(default="", max_length=160)
    source_post_id: str = Field(default="", max_length=64)
    author_name: str = Field(default="", max_length=40)
    retrieved_at: str = Field(default="", max_length=40)
    uncertainty: str = Field(default="", max_length=200)


class GearRecommendationStatusInput(ApiModel):
    status: Literal["active", "wishlist", "ignored", "owned"]


class GearFromPostInput(ApiModel):
    post_id: str = Field(min_length=4, max_length=64)


class ForumPostInput(ApiModel):
    title: str = Field(min_length=4, max_length=60)
    body: str = Field(min_length=10, max_length=5000)
    category: Literal["gear", "route", "qa"] = "qa"
    tags: list[str] = Field(default_factory=list, max_length=5)
    route_id: str = Field(default="", max_length=80)
    route_name: str = Field(default="", max_length=100)
    gear_name: str = Field(default="", max_length=80)
    images: list[str] = Field(default_factory=list, max_length=3)


class ForumPostPatchInput(ApiModel):
    title: str | None = Field(default=None, max_length=60)
    body: str | None = Field(default=None, max_length=5000)
    category: Literal["gear", "route", "qa"] | None = None
    tags: list[str] | None = Field(default=None, max_length=5)


class ForumCommentInput(ApiModel):
    body: str = Field(min_length=1, max_length=500)


class ForumReportInput(ApiModel):
    reason: str = Field(default="", max_length=200)


class PreferencesInput(ApiModel):
    theme: str = Field(min_length=2, max_length=40)
