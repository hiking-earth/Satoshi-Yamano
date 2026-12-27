"""用户内容与偏好服务（community.py）

职责：管理 v0.4 新增的「我的路线」「推荐装备库」「用户偏好」「Agent 对话历史」四类 SQLite 数据。
- 我的路线：source ∈ ai / manual / favorite；收藏同一库内路线按 (owner, library_route_id) 去重，
  AI/手动规划结果各自独立保存；所有写操作按 owner 校验归属。
- 推荐装备库：按 (owner, name, category) 去重；论坛收录保留帖子与作者来源，AI 联网保留抓取时间与不确定项；
  状态 active / wishlist / ignored / owned 用于「加入台账/想买/忽略」流转。
- 偏好：当前仅保存主题 id，未知主题拒绝写入（避免脏值导致样式失效）。
- Agent 对话：按 owner 保留最近 50 条，单轮写入用户与助手消息及结构化卡片快照。
"""
from __future__ import annotations

import json
import uuid
from contextlib import closing
from typing import Any

from .ledger import map_to_ledger_category
from .store import Store, now_iso

ROUTE_SOURCES = {"ai", "manual", "favorite"}
REC_STATUSES = {"active", "wishlist", "ignored", "owned"}
THEME_IDS = {"alpine-pop", "trail-neon", "mist-mint", "air-white", "sunset-ridge", "acid-cargo", "editorial-zine", "clay-pop"}
MAX_AGENT_MESSAGES = 50


def _clamp_text(value: Any, limit: int) -> str:
    return str(value or "").strip()[:limit]


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _opt_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if -180 <= number <= 180 else None


# ---------------- 我的路线 ----------------
def _public_route(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "source": row["source"],
        "libraryRouteId": row["library_route_id"],
        "title": row["title"],
        "activity": row["activity"],
        "summary": row["summary"],
        "distanceKm": row["distance_km"],
        "ascentM": row["ascent_m"],
        "durationHours": row["duration_hours"],
        "difficulty": row["difficulty"],
        "score": row["score"],
        "lat": row["lat"],
        "lon": row["lon"],
        "plan": json.loads(row["plan_json"] or "{}"),
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def list_user_routes(store: Store, owner: str, source: str = "", q: str = "") -> list[dict[str, Any]]:
    sql = "SELECT * FROM user_routes WHERE owner=?"
    args: list[Any] = [owner]
    if source in ROUTE_SOURCES:
        sql += " AND source=?"
        args.append(source)
    sql += " ORDER BY created_at DESC"
    with closing(store._connect()) as conn:  # noqa: SLF001 同模块持久化访问
        rows = [dict(row) for row in conn.execute(sql, args).fetchall()]
    items = [_public_route(row) for row in rows]
    keyword = q.strip().lower()
    if keyword:
        items = [item for item in items if keyword in f"{item['title']} {item['activity']} {item['summary']} {item['difficulty']}".lower()]
    return items


def create_user_route(store: Store, owner: str, data: dict[str, Any]) -> dict[str, Any]:
    source = str(data.get("source") or "manual")
    if source not in ROUTE_SOURCES:
        raise ValueError("来源只能是 ai / manual / favorite")
    title = _clamp_text(data.get("title"), 100)
    if not title:
        raise ValueError("路线标题不能为空")
    library_id = _clamp_text(data.get("libraryRouteId"), 80) if source == "favorite" or str(data.get("libraryRouteId","")).startswith("ext-") else ""
    now = now_iso()
    if source == "favorite" and library_id:
        with closing(store._connect()) as conn:
            existing = conn.execute(
                "SELECT * FROM user_routes WHERE owner=? AND library_route_id=?", (owner, library_id)
            ).fetchone()
        if existing:
            return _public_route(dict(existing))
    route_id = uuid.uuid4().hex
    plan_json = json.dumps(data.get("plan") or {}, ensure_ascii=False)[:20000]
    with closing(store._connect()) as conn, conn:
        conn.execute(
            "INSERT INTO user_routes(id,owner,source,library_route_id,title,activity,summary,distance_km,ascent_m,"
            "duration_hours,difficulty,score,lat,lon,plan_json,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                route_id, owner, source, library_id, title,
                _clamp_text(data.get("activity"), 30), _clamp_text(data.get("summary"), 400),
                _float(data.get("distanceKm")), _float(data.get("ascentM")), _float(data.get("durationHours")),
                _clamp_text(data.get("difficulty"), 20), _float(data.get("score")),
                _opt_float(data.get("lat")), _opt_float(data.get("lon")), plan_json, now, now,
            ),
        )
        row = conn.execute("SELECT * FROM user_routes WHERE id=?", (route_id,)).fetchone()
    return _public_route(dict(row))


def update_user_route(store: Store, owner: str, route_id: str, patch: dict[str, Any]) -> dict[str, Any] | None:
    fields: list[str] = []
    args: list[Any] = []
    if patch.get("title") is not None:
        title = _clamp_text(patch["title"], 100)
        if not title:
            raise ValueError("路线标题不能为空")
        fields.append("title=?"); args.append(title)
    if patch.get("summary") is not None:
        fields.append("summary=?"); args.append(_clamp_text(patch["summary"], 400))
    if patch.get("source") is not None:
        source = str(patch["source"])
        if source not in ROUTE_SOURCES:
            raise ValueError("来源只能是 ai / manual / favorite")
        fields.append("source=?"); args.append(source)
    # v0.8：支持部分更新活动类型/难度/数值/坐标/方案（边界已由 ledger.validate_user_route_fields 校验）
    for key, column in (("activity", "activity"), ("difficulty", "difficulty")):
        if patch.get(key) is not None:
            fields.append(f"{column}=?"); args.append(_clamp_text(patch[key], 30 if key == "activity" else 20))
    for key, column in (("distanceKm", "distance_km"), ("ascentM", "ascent_m"), ("durationHours", "duration_hours"), ("score", "score"), ("lat", "lat"), ("lon", "lon")):
        if patch.get(key) is not None:
            fields.append(f"{column}=?"); args.append(_float(patch[key]))
    if patch.get("plan") is not None:
        fields.append("plan_json=?"); args.append(json.dumps(patch["plan"], ensure_ascii=False)[:20000])
    with closing(store._connect()) as conn, conn:
        existing = conn.execute("SELECT id FROM user_routes WHERE id=? AND owner=?", (route_id, owner)).fetchone()
        if not existing:
            return None
        if fields:
            fields.append("updated_at=?"); args.append(now_iso())
            conn.execute(f"UPDATE user_routes SET {', '.join(fields)} WHERE id=? AND owner=?", (*args, route_id, owner))
        row = conn.execute("SELECT * FROM user_routes WHERE id=?", (route_id,)).fetchone()
    return _public_route(dict(row)) if row else None


def delete_user_route(store: Store, owner: str, route_id: str) -> bool:
    with closing(store._connect()) as conn, conn:
        cursor = conn.execute("DELETE FROM user_routes WHERE id=? AND owner=?", (route_id, owner))
    return cursor.rowcount > 0


# ---------------- 推荐装备库 ----------------
def _public_rec(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "category": row["category"],
        "priceRange": json.loads(row["price_range"] or "[]"),
        "reason": row["reason"],
        "sourceType": row["source_type"],
        "sourceUrl": row["source_url"],
        "sourceTitle": row["source_title"],
        "sourcePostId": row["source_post_id"],
        "authorName": row["author_name"],
        "retrievedAt": row["retrieved_at"],
        "uncertainty": row["uncertainty"],
        "status": row["status"],
        "ledgerCategory": map_to_ledger_category(row["category"]),
        "createdAt": row["created_at"],
    }


def list_recommendations(store: Store, owner: str, source: str = "", category: str = "", q: str = "") -> list[dict[str, Any]]:
    sql = "SELECT * FROM gear_recommendations WHERE owner=?"
    args: list[Any] = [owner]
    if source in {"ai", "forum", "builtin"}:
        sql += " AND source_type=?"
        args.append(source)
    if category:
        sql += " AND category=?"
        args.append(category)
    sql += " ORDER BY created_at DESC"
    with closing(store._connect()) as conn:
        rows = [dict(row) for row in conn.execute(sql, args).fetchall()]
    items = [_public_rec(row) for row in rows]
    keyword = q.strip().lower()
    if keyword:
        items = [item for item in items if keyword in f"{item['name']} {item['category']} {item['reason']}".lower()]
    return items


def add_recommendation(store: Store, owner: str, data: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """写入推荐装备（按 owner+name+category 去重）；返回 (记录, 是否新建)。"""
    name = _clamp_text(data.get("name"), 80)
    category = _clamp_text(data.get("category"), 20) or "其他"
    if len(name) < 2:
        raise ValueError("装备名称至少 2 个字")
    source_type = str(data.get("sourceType") or "builtin")
    if source_type not in {"ai", "forum", "builtin"}:
        raise ValueError("来源类型只能是 ai / forum / builtin")
    source_url = _clamp_text(data.get("sourceUrl"), 500)
    if source_url and not source_url.lower().startswith(("http://", "https://")):
        raise ValueError("来源链接只允许 http/https")
    price = data.get("priceRange") or []
    if not isinstance(price, list):
        price = []
    price = [round(_float(price[0]), 0), round(_float(price[1]), 0)] if len(price) >= 2 else []
    with closing(store._connect()) as conn, conn:
        existing = conn.execute(
            "SELECT * FROM gear_recommendations WHERE owner=? AND name=? AND category=?", (owner, name, category)
        ).fetchone()
        if existing:
            return _public_rec(dict(existing)), False
        rec_id = uuid.uuid4().hex
        now = now_iso()
        conn.execute(
            "INSERT INTO gear_recommendations(id,owner,name,category,price_range,reason,source_type,source_url,source_title,"
            "source_post_id,author_name,retrieved_at,uncertainty,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                rec_id, owner, name, category, json.dumps(price), _clamp_text(data.get("reason"), 400), source_type,
                source_url, _clamp_text(data.get("sourceTitle"), 160), _clamp_text(data.get("sourcePostId"), 64),
                _clamp_text(data.get("authorName"), 40), _clamp_text(data.get("retrievedAt"), 40) or now,
                _clamp_text(data.get("uncertainty"), 200) or "信息来自推荐来源，价格、库存与适用性请以商家页面和自身情况为准。",
                "active", now,
            ),
        )
        row = conn.execute("SELECT * FROM gear_recommendations WHERE id=?", (rec_id,)).fetchone()
    return _public_rec(dict(row)), True


def update_recommendation_status(store: Store, owner: str, rec_id: str, status: str) -> dict[str, Any] | None:
    if status not in REC_STATUSES:
        raise ValueError("状态只能是 active / wishlist / ignored / owned")
    with closing(store._connect()) as conn, conn:
        cursor = conn.execute("UPDATE gear_recommendations SET status=? WHERE id=? AND owner=?", (status, rec_id, owner))
        if cursor.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM gear_recommendations WHERE id=?", (rec_id,)).fetchone()
    return _public_rec(dict(row)) if row else None


# ---------------- 用户偏好 ----------------
def get_preferences(store: Store, owner: str) -> dict[str, Any]:
    with closing(store._connect()) as conn:
        row = conn.execute("SELECT theme, updated_at FROM user_preferences WHERE owner=?", (owner,)).fetchone()
    return {"theme": row["theme"] if row else "alpine-pop", "updatedAt": row["updated_at"] if row else ""}


def set_preferences(store: Store, owner: str, theme: str) -> dict[str, Any]:
    if theme not in THEME_IDS:
        raise ValueError("未知主题")
    now = now_iso()
    with closing(store._connect()) as conn, conn:
        conn.execute(
            "INSERT INTO user_preferences(owner,theme,updated_at) VALUES(?,?,?) "
            "ON CONFLICT(owner) DO UPDATE SET theme=excluded.theme, updated_at=excluded.updated_at",
            (owner, theme, now),
        )
    return {"theme": theme, "updatedAt": now}


# ---------------- Agent 对话历史 ----------------
def add_agent_message(store: Store, owner: str, role: str, content: str, cards: dict[str, Any] | None = None, meta: dict[str, Any] | None = None) -> dict[str, Any]:
    message_id = uuid.uuid4().hex
    now = now_iso()
    with closing(store._connect()) as conn, conn:
        conn.execute(
            "INSERT INTO agent_messages(id,owner,role,content,cards_json,meta_json,created_at) VALUES(?,?,?,?,?,?,?)",
            (message_id, owner, role, _clamp_text(content, 8000), json.dumps(cards or {}, ensure_ascii=False),
             json.dumps(meta or {}, ensure_ascii=False), now),
        )
        # 仅保留最近 50 条，避免无限增长（按 created_at + rowid 排序）
        conn.execute(
            "DELETE FROM agent_messages WHERE owner=? AND id NOT IN ("
            "SELECT id FROM agent_messages WHERE owner=? ORDER BY created_at DESC, rowid DESC LIMIT ?)",
            (owner, owner, MAX_AGENT_MESSAGES),
        )
        row = conn.execute("SELECT * FROM agent_messages WHERE id=?", (message_id,)).fetchone()
    return _public_agent_message(dict(row))


def _public_agent_message(row: dict[str, Any]) -> dict[str, Any]:
    meta = json.loads(row["meta_json"] or "{}")
    return {
        "id": row["id"],
        "role": row["role"],
        "content": row["content"],
        "cards": json.loads(row["cards_json"] or "{}"),
        "mode": meta.get("mode", ""),
        "model": meta.get("model", ""),
        "generatedAt": row["created_at"],
    }


def list_agent_messages(store: Store, owner: str) -> list[dict[str, Any]]:
    with closing(store._connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM agent_messages WHERE owner=? ORDER BY created_at ASC, rowid ASC", (owner,)
        ).fetchall()
    return [_public_agent_message(dict(row)) for row in rows][-MAX_AGENT_MESSAGES:]


def clear_agent_messages(store: Store, owner: str) -> int:
    with closing(store._connect()) as conn, conn:
        cursor = conn.execute("DELETE FROM agent_messages WHERE owner=?", (owner,))
    return cursor.rowcount


def ensure_ai_route(store: Store, owner: str, card: dict[str, Any]) -> dict[str, Any]:
    """Agent 推荐路线自动落入「我的路线（source=ai）」，按 libraryRouteId 或标题去重。

    说明：同一路线若已被收藏/AI 收录则直接复用原记录（不重复插入）；返回含 savedRouteId 与 created 标记，
    便于 Agent 卡片显示「已收录到我的路线」并避免前端重复调用。仅保存卡片已有字段，不补造坐标或评分。
    """
    library_id = _clamp_text(card.get("routeId"), 80)
    title = _clamp_text(card.get("title") or card.get("name"), 100)
    if not title:
        raise ValueError("路线标题不能为空")
    with closing(store._connect()) as conn:
        existing = None
        if library_id:
            existing = conn.execute(
                "SELECT * FROM user_routes WHERE owner=? AND library_route_id=?", (owner, library_id)
            ).fetchone()
        if existing is None:
            existing = conn.execute(
                "SELECT * FROM user_routes WHERE owner=? AND title=?", (owner, title)
            ).fetchone()
    if existing is not None:
        public = _public_route(dict(existing))
        return {**public, "savedRouteId": public["id"], "created": False}
    item = create_user_route(store, owner, {
        "source": "ai",
        "libraryRouteId": library_id,
        "title": title,
        "activity": card.get("activity") or card.get("type") or "",
        "summary": card.get("reason") or card.get("summary") or "",
        "distanceKm": card.get("distanceKm") or 0,
        "ascentM": card.get("ascentM") or 0,
        "durationHours": card.get("durationHours") or 0,
        "difficulty": card.get("difficulty") or "",
        "score": card.get("score") or 0,
        "lat": card.get("lat"),
        "lon": card.get("lon"),
        "plan": {"reasons": [card.get("reason")] if card.get("reason") else [], "sourceLabel": card.get("sourceLabel") or ""},
    })
    return {**item, "savedRouteId": item["id"], "created": True}
