"""论坛接口（forum.py）

职责：帖子列表/搜索/分类/排序/分页、详情、发帖/编辑/删除、点赞、评论、举报。
权限：游客可读；发帖/编辑/删除/点赞/评论/举报需要登录（require_user）。
"""
from __future__ import annotations

from fastapi import APIRouter, Request

from ..deps import get_owner, get_store, require_user
from ..errors import ApiError
from ..schemas import ForumCommentInput, ForumPostInput, ForumPostPatchInput, ForumReportInput
from ..services import community, forum

router = APIRouter(prefix="/api/forum", tags=["forum"])


def _bad(error: ValueError) -> ApiError:
    return ApiError(400, "INVALID_CONTENT", str(error))


@router.get("/posts")
def list_posts(request: Request, category: str = "", q: str = "", sort: str = "latest", page: int = 1, pageSize: int = 20):
    store, owner = get_store(request), get_owner(request)
    return forum.list_posts(store, owner, category, q, sort, page, pageSize)


@router.post("/posts", status_code=201)
def create_post(body: ForumPostInput, request: Request):
    user, _ = require_user(request)
    try:
        post = forum.create_post(get_store(request), user, body.model_dump(by_alias=True))
    except ValueError as error:
        raise _bad(error) from error
    return {"post": post}


@router.get("/posts/{post_id}")
def get_post(post_id: str, request: Request):
    store, owner = get_store(request), get_owner(request)
    post = forum.get_post(store, owner, post_id)
    if not post:
        raise ApiError(404, "POST_NOT_FOUND", "帖子不存在")
    return {"post": post, "comments": forum.list_comments(store, post_id)}


@router.api_route("/posts/{post_id}", methods=["PUT", "PATCH"])
def update_post(post_id: str, body: ForumPostPatchInput, request: Request):
    user, _ = require_user(request)
    try:
        post = forum.update_post(get_store(request), user, post_id, body.model_dump(by_alias=True, exclude_unset=True))
    except PermissionError as error:
        raise ApiError(403, "FORBIDDEN", str(error)) from error
    except ValueError as error:
        raise _bad(error) from error
    if not post:
        raise ApiError(404, "POST_NOT_FOUND", "帖子不存在")
    return {"post": post}


@router.delete("/posts/{post_id}")
def delete_post(post_id: str, request: Request):
    user, _ = require_user(request)
    try:
        ok = forum.delete_post(get_store(request), user, post_id)
    except PermissionError as error:
        raise ApiError(403, "FORBIDDEN", str(error)) from error
    if not ok:
        raise ApiError(404, "POST_NOT_FOUND", "帖子不存在")
    return {"ok": True}


@router.post("/posts/{post_id}/like")
def like_post(post_id: str, request: Request):
    user, _ = require_user(request)
    try:
        return forum.toggle_like(get_store(request), user, post_id, True)
    except LookupError as error:
        raise ApiError(404, "POST_NOT_FOUND", str(error)) from error


@router.delete("/posts/{post_id}/like")
def unlike_post(post_id: str, request: Request):
    user, _ = require_user(request)
    try:
        return forum.toggle_like(get_store(request), user, post_id, False)
    except LookupError as error:
        raise ApiError(404, "POST_NOT_FOUND", str(error)) from error


@router.get("/posts/{post_id}/comments")
def list_comments(post_id: str, request: Request):
    store = get_store(request)
    if not forum.get_post(store, "", post_id):
        raise ApiError(404, "POST_NOT_FOUND", "帖子不存在")
    return {"items": forum.list_comments(store, post_id)}


@router.post("/posts/{post_id}/comments", status_code=201)
def create_comment(post_id: str, body: ForumCommentInput, request: Request):
    user, _ = require_user(request)
    try:
        comment = forum.create_comment(get_store(request), user, post_id, body.body)
    except LookupError as error:
        raise ApiError(404, "POST_NOT_FOUND", str(error)) from error
    except ValueError as error:
        raise _bad(error) from error
    return {"comment": comment}


@router.delete("/comments/{comment_id}")
def delete_comment(comment_id: str, request: Request):
    user, _ = require_user(request)
    try:
        ok = forum.delete_comment(get_store(request), user, comment_id)
    except PermissionError as error:
        raise ApiError(403, "FORBIDDEN", str(error)) from error
    if not ok:
        raise ApiError(404, "COMMENT_NOT_FOUND", "评论不存在")
    return {"ok": True}


@router.post("/posts/{post_id}/report")
def report_post(post_id: str, body: ForumReportInput, request: Request):
    user, _ = require_user(request)
    try:
        return forum.report_post(get_store(request), f"user:{user['id']}", post_id, body.reason)
    except LookupError as error:
        raise ApiError(404, "POST_NOT_FOUND", str(error)) from error
    except ValueError as error:
        raise _bad(error) from error
