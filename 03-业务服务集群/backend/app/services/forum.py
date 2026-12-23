"""论坛服务（forum.py）

职责：论坛帖子、评论、点赞、举报与基础内容安全校验（POST /api/forum/* 均经此层）。
- 分类：gear（推荐装备）/ route（路线分享）/ qa（经验问答）；游客只读，发帖/评论/点赞/举报需登录。
- 内容安全：标题 4–60 字、正文 10–5000 字、标签 ≤5、评论 1–500 字；
  拦截敏感词与医疗宣称（治疗/治愈/根治/保命/预防疾病等）以及非 http/https 链接；
  所有用户输入仅做文本存储，前端按纯文本渲染，不解析 HTML。
- 列表排序：latest 按创建时间倒序、hot 按点赞+评论倒序；分页 page/pageSize ≤50。
"""
from __future__ import annotations

import json
import re
import uuid
from contextlib import closing
from typing import Any

from .store import Store, now_iso

CATEGORIES = {"gear", "route", "qa"}
CATEGORY_LABELS = {"gear": "推荐装备", "route": "路线分享", "qa": "经验问答"}

# 基础敏感词与医疗宣称（不做医疗器械/治疗功效宣称，禁止广告与违法信息）
BLOCKED_WORDS = (
    "治疗", "治愈", "根治", "包治", "药到病除", "神药", "保命", "预防疾病", "降血压", "抗癌",
    "医学奇迹", "替代药物", "加微信", "加v", "代购", "刷单", "博彩", "涉黄", "暴恐", "办证",
)
UNSAFE_URL = re.compile(r"(?:javascript|data|vbscript)\s*:", re.IGNORECASE)
HTTP_URL = re.compile(r"https?://[^\s]+", re.IGNORECASE)


def _clean(value: Any, limit: int) -> str:
    return str(value or "").strip()[:limit]


def _check_text(text: str, field: str) -> None:
    lowered = text.lower()
    for word in BLOCKED_WORDS:
        if word in lowered:
            raise ValueError(f"{field}包含禁止内容（{word}），请修改后重试")
    if UNSAFE_URL.search(text):
        raise ValueError(f"{field}中的链接只允许 http/https")
    for url in HTTP_URL.findall(text):
        if url.lower().startswith(("http://", "https://")):
            continue
        raise ValueError(f"{field}中的链接只允许 http/https")


def _author_nickname(user: dict[str, Any]) -> str:
    """公开昵称：优先昵称，其次邮箱前缀；不回显完整邮箱，避免论坛暴露隐私。"""
    nickname = _clean(user.get("nickname"), 30)
    if nickname:
        return nickname
    return _clean(str(user.get("email") or "山友").split("@")[0], 24) or "山友"


def _public_post(row: dict[str, Any], liked: bool = False, liked_ids: set[str] | None = None) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "body": row["body"],
        "category": row["category"],
        "categoryLabel": CATEGORY_LABELS.get(row["category"], row["category"]),
        "tags": json.loads(row["tags_json"] or "[]"),
        "routeId": row["route_id"],
        "routeName": row["route_name"],
        "gearName": row["gear_name"],
        "images": json.loads(row["images_json"] or "[]"),
        "likes": row["likes_count"],
        "comments": row["comments_count"],
        "liked": liked or (row["id"] in liked_ids if liked_ids is not None else False),
        "authorName": row["author_name"],
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def _public_comment(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "postId": row["post_id"],
        "authorName": row["author_name"],
        "body": row["body"],
        "createdAt": row["created_at"],
    }


def _liked_set(store: Store, owner: str, post_ids: list[str]) -> set[str]:
    if not post_ids:
        return set()
    marks = ",".join("?" for _ in post_ids)
    with closing(store._connect()) as conn:
        rows = conn.execute(
            f"SELECT post_id FROM forum_likes WHERE owner=? AND post_id IN ({marks})", (owner, *post_ids)
        ).fetchall()
    return {row["post_id"] for row in rows}


def list_posts(store: Store, owner: str, category: str = "", q: str = "", sort: str = "latest", page: int = 1, page_size: int = 20) -> dict[str, Any]:
    page = max(1, page)
    page_size = max(1, min(50, page_size))
    sql = "SELECT * FROM forum_posts WHERE status='published'"
    args: list[Any] = []
    if category in CATEGORIES:
        sql += " AND category=?"
        args.append(category)
    order = "ORDER BY (likes_count + comments_count * 2) DESC, created_at DESC" if sort == "hot" else "ORDER BY created_at DESC"
    sql += " " + order
    with closing(store._connect()) as conn:
        rows = [dict(row) for row in conn.execute(sql, args).fetchall()]
    keyword = q.strip().lower()
    if keyword:
        rows = [row for row in rows if keyword in f"{row['title']} {row['body']} {row['gear_name']} {row['route_name']} {row['tags_json']}".lower()]
    total = len(rows)
    start = (page - 1) * page_size
    page_rows = rows[start:start + page_size]
    liked = _liked_set(store, owner, [row["id"] for row in page_rows])
    return {
        "items": [_public_post(row, liked_ids=liked) for row in page_rows],
        "total": total,
        "page": page,
        "pageSize": page_size,
        "hasMore": start + page_size < total,
    }


def create_post(store: Store, user: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    title = _clean(data.get("title"), 120)
    body = _clean(data.get("body"), 5200)
    category = str(data.get("category") or "qa")
    if category not in CATEGORIES:
        raise ValueError("分类只能是 gear / route / qa")
    if not (4 <= len(title) <= 60):
        raise ValueError("标题需为 4–60 字")
    if not (10 <= len(body) <= 5000):
        raise ValueError("正文需为 10–5000 字")
    _check_text(title, "标题")
    _check_text(body, "正文")
    tags = []
    for tag in (data.get("tags") or [])[:5]:
        text = _clean(tag, 12)
        if text and text not in tags:
            _check_text(text, "标签")
            tags.append(text)
    images = [str(item)[:300] for item in (data.get("images") or [])[:3] if str(item).startswith(("http://", "https://", "/static/"))]
    author = _author_nickname(user)
    post_id = uuid.uuid4().hex
    now = now_iso()
    with closing(store._connect()) as conn, conn:
        conn.execute(
            "INSERT INTO forum_posts(id,owner,author_name,title,body,category,tags_json,route_id,route_name,gear_name,"
            "images_json,likes_count,comments_count,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,0,0,'published',?,?)",
            (
                post_id, f"user:{user['id']}", author, title, body, category, json.dumps(tags, ensure_ascii=False),
                _clean(data.get("routeId"), 80), _clean(data.get("routeName"), 100),
                _clean(data.get("gearName"), 80), json.dumps(images, ensure_ascii=False), now, now,
            ),
        )
        row = conn.execute("SELECT * FROM forum_posts WHERE id=?", (post_id,)).fetchone()
    return _public_post(dict(row))


def _get_post_row(store: Store, post_id: str) -> dict[str, Any] | None:
    with closing(store._connect()) as conn:
        row = conn.execute("SELECT * FROM forum_posts WHERE id=? AND status='published'", (post_id,)).fetchone()
    return dict(row) if row else None


def get_post(store: Store, owner: str, post_id: str) -> dict[str, Any] | None:
    row = _get_post_row(store, post_id)
    if not row:
        return None
    liked = _liked_set(store, owner, [post_id])
    return _public_post(row, liked_ids=liked)


def update_post(store: Store, user: dict[str, Any], post_id: str, patch: dict[str, Any]) -> dict[str, Any] | None:
    owner = f"user:{user['id']}"
    row = _get_post_row(store, post_id)
    if not row:
        return None
    if row["owner"] != owner:
        raise PermissionError("只能编辑自己发布的帖子")
    fields: list[str] = []
    args: list[Any] = []
    if patch.get("title") is not None:
        title = _clean(patch["title"], 120)
        if not (4 <= len(title) <= 60):
            raise ValueError("标题需为 4–60 字")
        _check_text(title, "标题")
        fields.append("title=?"); args.append(title)
    if patch.get("body") is not None:
        body = _clean(patch["body"], 5200)
        if not (10 <= len(body) <= 5000):
            raise ValueError("正文需为 10–5000 字")
        _check_text(body, "正文")
        fields.append("body=?"); args.append(body)
    if patch.get("category") is not None:
        category = str(patch["category"])
        if category not in CATEGORIES:
            raise ValueError("分类只能是 gear / route / qa")
        fields.append("category=?"); args.append(category)
    if patch.get("tags") is not None:
        tags = [_clean(tag, 12) for tag in patch["tags"][:5] if _clean(tag, 12)]
        for tag in tags:
            _check_text(tag, "标签")
        fields.append("tags_json=?"); args.append(json.dumps(tags, ensure_ascii=False))
    if fields:
        fields.append("updated_at=?"); args.append(now_iso())
        with closing(store._connect()) as conn, conn:
            conn.execute(f"UPDATE forum_posts SET {', '.join(fields)} WHERE id=?", (*args, post_id))
    updated = _get_post_row(store, post_id)
    return _public_post(updated) if updated else None


def delete_post(store: Store, user: dict[str, Any], post_id: str) -> bool:
    owner = f"user:{user['id']}"
    with closing(store._connect()) as conn, conn:
        row = conn.execute("SELECT owner FROM forum_posts WHERE id=?", (post_id,)).fetchone()
        if not row:
            return False
        if row["owner"] != owner:
            raise PermissionError("只能删除自己发布的帖子")
        conn.execute("DELETE FROM forum_comments WHERE post_id=?", (post_id,))
        conn.execute("DELETE FROM forum_likes WHERE post_id=?", (post_id,))
        conn.execute("DELETE FROM forum_posts WHERE id=?", (post_id,))
    return True


def toggle_like(store: Store, user: dict[str, Any], post_id: str, like: bool = True) -> dict[str, Any]:
    row = _get_post_row(store, post_id)
    if not row:
        raise LookupError("帖子不存在")
    owner = f"user:{user['id']}"
    now = now_iso()
    with closing(store._connect()) as conn, conn:
        if like:
            conn.execute("INSERT OR IGNORE INTO forum_likes(post_id,owner,created_at) VALUES(?,?,?)", (post_id, owner, now))
        else:
            conn.execute("DELETE FROM forum_likes WHERE post_id=? AND owner=?", (post_id, owner))
        count = conn.execute("SELECT COUNT(*) AS c FROM forum_likes WHERE post_id=?", (post_id,)).fetchone()["c"]
        conn.execute("UPDATE forum_posts SET likes_count=? WHERE id=?", (count, post_id))
    return {"ok": True, "liked": like, "likes": count}


def list_comments(store: Store, post_id: str) -> list[dict[str, Any]]:
    with closing(store._connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM forum_comments WHERE post_id=? AND status='published' ORDER BY created_at ASC", (post_id,)
        ).fetchall()
    return [_public_comment(dict(row)) for row in rows]


def create_comment(store: Store, user: dict[str, Any], post_id: str, body: str) -> dict[str, Any]:
    if not _get_post_row(store, post_id):
        raise LookupError("帖子不存在")
    text = _clean(body, 520)
    if not (1 <= len(text) <= 500):
        raise ValueError("评论需为 1–500 字")
    _check_text(text, "评论")
    owner = f"user:{user['id']}"
    comment_id = uuid.uuid4().hex
    now = now_iso()
    with closing(store._connect()) as conn, conn:
        conn.execute(
            "INSERT INTO forum_comments(id,post_id,owner,author_name,body,status,created_at) VALUES(?,?,?,?,?,'published',?)",
            (comment_id, post_id, owner, _author_nickname(user), text, now),
        )
        count = conn.execute("SELECT COUNT(*) AS c FROM forum_comments WHERE post_id=? AND status='published'", (post_id,)).fetchone()["c"]
        conn.execute("UPDATE forum_posts SET comments_count=? WHERE id=?", (count, post_id))
        row = conn.execute("SELECT * FROM forum_comments WHERE id=?", (comment_id,)).fetchone()
    return _public_comment(dict(row))


def delete_comment(store: Store, user: dict[str, Any], comment_id: str) -> bool:
    owner = f"user:{user['id']}"
    with closing(store._connect()) as conn, conn:
        row = conn.execute("SELECT post_id, owner FROM forum_comments WHERE id=?", (comment_id,)).fetchone()
        if not row:
            return False
        if row["owner"] != owner:
            raise PermissionError("只能删除自己的评论")
        conn.execute("DELETE FROM forum_comments WHERE id=?", (comment_id,))
        count = conn.execute("SELECT COUNT(*) AS c FROM forum_comments WHERE post_id=?", (row["post_id"],)).fetchone()["c"]
        conn.execute("UPDATE forum_posts SET comments_count=? WHERE id=?", (count, row["post_id"]))
    return True


def report_post(store: Store, owner: str, post_id: str, reason: str) -> dict[str, Any]:
    if not _get_post_row(store, post_id):
        raise LookupError("帖子不存在")
    text = _clean(reason, 200) or "未填写原因"
    _check_text(text, "举报原因")
    report_id = uuid.uuid4().hex
    with closing(store._connect()) as conn, conn:
        conn.execute(
            "INSERT INTO forum_reports(id,post_id,owner,reason,created_at) VALUES(?,?,?,?,?)",
            (report_id, post_id, owner, text, now_iso()),
        )
    return {"ok": True, "message": "举报已记录，我们会尽快核查"}
