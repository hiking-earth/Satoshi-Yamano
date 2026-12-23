"""v0.4 新接口与 Agent 扩展测试（test_v04.py）

覆盖：路线筛选、我的路线 CRUD 与归属隔离、推荐装备库（含论坛收录）、论坛（权限/校验/互动）、
外观主题偏好、Agent 对话历史与结构化推荐（含联网搜索成功 mock 与内置库回退）、旧接口兼容。
"""
from __future__ import annotations

import pytest

from .conftest import register


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_routes_filters_and_me_routes(client):
    all_routes = client.get("/api/routes").json()["routes"]
    assert len(all_routes) >= 10
    hiking = client.get("/api/routes?activity=徒步登山").json()["routes"]
    assert hiking and all(item["type"] == "徒步登山" for item in hiking)
    keyword = client.get("/api/routes?q=嵩山").json()["routes"]
    assert any(item["id"] == "songshan-sanhuangzhai" for item in keyword)
    assert client.get("/api/routes?q=不存在的关键词xyz").json()["routes"] == []

    account = register(client, "route-owner@example.com")
    headers = auth(account["token"])
    saved = client.post("/api/me/routes", json={
        "source": "favorite", "libraryRouteId": "songshan-sanhuangzhai", "title": "嵩山三皇寨—少林寺穿越",
        "activity": "徒步登山", "distanceKm": 12, "ascentM": 760, "durationHours": 6, "score": 92,
        "lat": 34.5, "lon": 113.0,
    }, headers=headers)
    assert saved.status_code == 201
    item = saved.json()["item"]
    # 同一库内路线重复收藏按 owner+libraryRouteId 去重
    again = client.post("/api/me/routes", json={"source": "favorite", "libraryRouteId": "songshan-sanhuangzhai", "title": "重复收藏"}, headers=headers)
    assert again.status_code == 201 and again.json()["item"]["id"] == item["id"]
    ai = client.post("/api/me/routes", json={"source": "ai", "title": "AI 推荐方案", "score": 88, "plan": {"options": 3}}, headers=headers).json()["item"]
    manual = client.post("/api/me/routes", json={"source": "manual", "title": "手动规划结果", "distanceKm": 8}, headers=headers).json()["item"]
    assert len(client.get("/api/me/routes", headers=headers).json()["items"]) == 3
    assert len(client.get("/api/me/routes?source=ai", headers=headers).json()["items"]) == 1
    assert len(client.get("/api/me/routes?q=手动", headers=headers).json()["items"]) == 1
    updated = client.put(f"/api/me/routes/{ai['id']}", json={"title": "更新后的 AI 方案"}, headers=headers)
    assert updated.status_code == 200 and updated.json()["item"]["title"] == "更新后的 AI 方案"
    assert client.put(f"/api/me/routes/{manual['id']}", json={"source": "bad"}, headers=headers).status_code == 400
    # 其他账号（匿名 owner）不可见也不可改
    other = register(client, "route-other@example.com")
    assert client.get("/api/me/routes", headers=auth(other["token"])).json()["items"] == []
    assert client.put(f"/api/me/routes/{ai['id']}", json={"title": "越权"}, headers=auth(other["token"])).status_code == 404
    assert client.delete(f"/api/me/routes/{ai['id']}", headers=auth(other["token"])).status_code == 404
    assert client.delete(f"/api/me/routes/{ai['id']}", headers=headers).json()["ok"] is True
    assert client.post("/api/me/routes", json={"source": "manual", "title": ""}, headers=headers).status_code == 400


def test_gear_recommendations_and_from_post(client):
    account = register(client, "gear-rec@example.com")
    headers = auth(account["token"])
    created = client.post("/api/gear/recommendations", json={
        "name": "中帮防水徒步鞋", "category": "鞋靴", "priceRange": [500, 1200], "reason": "湿滑碎石路段更稳",
        "sourceType": "ai", "sourceUrl": "https://example.com/a", "retrievedAt": "2026-12-23T00:00:00Z",
    }, headers=headers)
    assert created.status_code == 201 and created.json()["created"] is True
    rec_id = created.json()["item"]["id"]
    # owner+name+category 去重
    dup = client.post("/api/gear/recommendations", json={"name": "中帮防水徒步鞋", "category": "鞋靴"}, headers=headers)
    assert dup.json()["created"] is False and dup.json()["item"]["id"] == rec_id
    assert client.post("/api/gear/recommendations", json={"name": "坏链接", "sourceUrl": "javascript:alert(1)"}, headers=headers).status_code == 400
    wish = client.put(f"/api/gear/recommendations/{rec_id}", json={"status": "wishlist"}, headers=headers)
    assert wish.status_code == 200 and wish.json()["item"]["status"] == "wishlist"
    assert client.put(f"/api/gear/recommendations/{rec_id}", json={"status": "unknown"}, headers=headers).status_code == 400
    assert len(client.get("/api/gear/recommendations?source=ai", headers=headers).json()["items"]) == 1
    assert client.get("/api/gear/recommendations?category=鞋靴", headers=headers).json()["items"][0]["name"] == "中帮防水徒步鞋"

    # 论坛「推荐装备」帖一键收录（需登录）
    post = client.post("/api/forum/posts", json={
        "title": "推荐一双轻量徒步鞋", "body": "走了一整个夏天，防滑和透气都不错，分享给同好参考。",
        "category": "gear", "gearName": "轻量防滑徒步鞋", "tags": ["鞋靴"],
    }, headers=headers).json()["post"]
    assert client.post("/api/gear/recommendations/from-post", json={"postId": post["id"]}).status_code == 401
    from_post = client.post("/api/gear/recommendations/from-post", json={"postId": post["id"]}, headers=headers)
    assert from_post.status_code == 201
    assert from_post.json()["item"]["sourceType"] == "forum" and from_post.json()["item"]["sourcePostId"] == post["id"]
    assert from_post.json()["item"]["authorName"] == account["user"]["nickname"]


def test_forum_permissions_validation_and_interactions(client):
    listing = client.get("/api/forum/posts")
    assert listing.status_code == 200 and listing.json()["items"] == []

    guest = {"title": "游客不能发帖", "body": "这是一段超过十个字的正文内容。", "category": "qa"}
    assert client.post("/api/forum/posts", json=guest).status_code == 401

    owner = register(client, "forum-a@example.com", nickname="山友甲")
    other = register(client, "forum-b@example.com", nickname="山友乙")
    ho, hb = auth(owner["token"]), auth(other["token"])

    # 标题过短、医疗宣称、标签超过 5 个均应拦截
    assert client.post("/api/forum/posts", json={"title": "短", "body": "足够长的正文内容超过十个字", "category": "qa"}, headers=ho).status_code == 400
    assert client.post("/api/forum/posts", json={"title": "这双鞋可以治疗膝盖疼", "body": "足够长的正文内容超过十个字", "category": "qa"}, headers=ho).status_code == 400
    assert client.post("/api/forum/posts", json={"title": "正常标题四个字", "body": "足够长的正文内容超过十个字", "category": "qa", "tags": ["1", "2", "3", "4", "5", "6"]}, headers=ho).status_code == 400

    post = client.post("/api/forum/posts", json={
        "title": "周末轻徒步装备经验", "body": "分享一套轻量化装备组合，适合半日徒步与新手参考。",
        "category": "qa", "tags": ["新手", "轻量"], "routeName": "示例路线",
    }, headers=ho).json()["post"]
    assert post["authorName"] == "山友甲" and post["likes"] == 0 and post["categoryLabel"] == "经验问答"

    assert client.post(f"/api/forum/posts/{post['id']}/like", headers=hb).json()["likes"] == 1
    assert client.post(f"/api/forum/posts/{post['id']}/like", headers=hb).json()["likes"] == 1  # 幂等
    assert client.get(f"/api/forum/posts/{post['id']}", headers=hb).json()["post"]["liked"] is True
    assert client.delete(f"/api/forum/posts/{post['id']}/like", headers=hb).json()["likes"] == 0

    comment = client.post(f"/api/forum/posts/{post['id']}/comments", json={"body": "很实用的经验，感谢分享"}, headers=hb)
    assert comment.status_code == 201
    comment_id = comment.json()["comment"]["id"]
    assert client.post(f"/api/forum/posts/{post['id']}/comments", json={"body": "这款产品可以治愈关节炎"}, headers=hb).status_code == 400
    detail = client.get(f"/api/forum/posts/{post['id']}").json()
    assert detail["post"]["comments"] == 1 and detail["comments"][0]["authorName"] == "山友乙"
    assert client.delete(f"/api/forum/comments/{comment_id}", headers=ho).status_code == 403
    assert client.delete(f"/api/forum/comments/{comment_id}", headers=hb).json()["ok"] is True

    assert client.post(f"/api/forum/posts/{post['id']}/report", json={"reason": "疑似广告"}, headers=hb).json()["ok"] is True
    assert client.put(f"/api/forum/posts/{post['id']}", json={"title": "乙试图修改甲的帖子"}, headers=hb).status_code == 403
    assert client.put(f"/api/forum/posts/{post['id']}", json={"title": "更新后的经验标题"}, headers=ho).json()["post"]["title"] == "更新后的经验标题"
    assert client.get("/api/forum/posts?q=更新后的经验&sort=hot").json()["total"] == 1
    assert client.get("/api/forum/posts?category=gear").json()["total"] == 0
    assert client.delete(f"/api/forum/posts/{post['id']}", headers=hb).status_code == 403
    assert client.delete(f"/api/forum/posts/{post['id']}", headers=ho).json()["ok"] is True
    assert client.get("/api/forum/posts").json()["total"] == 0


def test_preferences_and_agent_messages(client):
    account = register(client, "prefs@example.com")
    headers = auth(account["token"])
    assert client.get("/api/account/preferences", headers=headers).json()["theme"] == "alpine-pop"
    saved = client.put("/api/account/preferences", json={"theme": "trail-neon"}, headers=headers)
    assert saved.status_code == 200 and saved.json()["theme"] == "trail-neon"
    assert client.get("/api/account/preferences", headers=headers).json()["theme"] == "trail-neon"
    assert client.put("/api/account/preferences", json={"theme": "air-white"}, headers=headers).status_code == 200
    assert client.get("/api/account/preferences", headers=headers).json()["theme"] == "air-white"
    assert client.put("/api/account/preferences", json={"theme": "not-a-theme"}, headers=headers).status_code == 400
    assert client.get("/api/account/preferences").status_code == 401

    assert client.get("/api/agent/messages").json()["items"] == []
    reply = client.post("/api/agent/chat", json={"message": "周末想徒步半天，新手，预算 500"}, headers=headers).json()
    # 旧字段保持
    assert reply["reply"] and reply["mode"] == "rule-agent" and reply["trace"] and reply["plan"]["options"]
    # 新增结构化推荐与地图焦点
    routes = reply["recommendations"]["routes"]
    assert len(routes) >= 2 and all(item["inLibrary"] and item["lat"] is not None for item in routes)
    assert reply["mapFocus"]["routeId"] == routes[0]["routeId"]
    history = client.get("/api/agent/messages", headers=headers).json()["items"]
    assert [item["role"] for item in history] == ["user", "assistant"]
    assert history[1]["cards"]["routes"][0]["routeId"] == routes[0]["routeId"]
    cleared = client.delete("/api/agent/messages", headers=headers)
    assert cleared.json()["ok"] is True and cleared.json()["removed"] == 2
    assert client.get("/api/agent/messages", headers=headers).json()["items"] == []


def test_agent_recommend_gear_fallback_and_online_mock(client, monkeypatch):
    from app.services import gear_search

    account = register(client, "agent-gear@example.com")
    headers = auth(account["token"])

    # 未配置搜索密钥：回退内置装备库，标注「未联网 · 来自内置装备库」
    offline = client.post("/api/agent/chat", json={"message": "新手徒步推荐装备，预算 800"}, headers=headers).json()
    assert any(item["tool"] == "web_search_gear" for item in offline["trace"])
    gear = offline["recommendations"]["gear"]
    assert gear and all(item["sourceType"] == "builtin" for item in gear)
    assert "未联网" in offline["reply"] and "不是医疗器械" in offline["reply"]
    stored = client.get("/api/gear/recommendations?source=builtin", headers=headers).json()["items"]
    assert len(stored) == len(gear)

    # 模拟联网搜索成功：结果标注 sourceType=ai 并保留来源链接
    async def fake_remote(settings, query, limit):
        return ([{
            "name": "某品牌轻量登山杖", "category": "推荐", "priceRange": [], "reason": "搜索结果摘要",
            "sourceType": "ai", "sourceUrl": "https://example.com/poles", "sourceTitle": "example.com",
            "retrievedAt": "2026-12-23T00:00:00Z", "uncertainty": "AI 联网检索摘要，请以商家页面为准。",
        }], "tavily")

    monkeypatch.setattr(gear_search, "_remote_search", fake_remote)
    client.app_settings.web_search_provider = "tavily"
    client.app_settings.web_search_api_key = "test-key"
    try:
        online = client.post("/api/agent/chat", json={"message": "徒步登山杖推荐装备"}, headers=headers).json()
    finally:
        client.app_settings.web_search_provider = ""
        client.app_settings.web_search_api_key = ""
    online_gear = online["recommendations"]["gear"]
    assert online_gear and online_gear[0]["sourceType"] == "ai" and online_gear[0]["sourceUrl"] == "https://example.com/poles"
    trace = next(item for item in online["trace"] if item["tool"] == "web_search_gear")
    assert "tavily" in trace["summary"]
    ai_stored = client.get("/api/gear/recommendations?source=ai", headers=headers).json()["items"]
    assert ai_stored and ai_stored[0]["name"] == "某品牌轻量登山杖"
