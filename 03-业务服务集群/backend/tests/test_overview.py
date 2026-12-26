"""总览回归。覆盖榜外选择、指定路线、天气归属及手动快照。"""


def test_off_list_and_pin(client):
    winter = client.get("/api/routes/recommended?season=冬&limit=6&includeProfile=true").json()["items"]
    for route_id in ("qiandaohu-cycling", "moganshan-trailrun", "yangshuo-climbing", "zheduoshan-drive"):
        assert route_id not in {item["id"] for item in winter}
        detail = client.get(f"/api/routes/{route_id}").json()["route"]
        assert len(detail["track"]) >= 3
        plan = client.post("/api/plan", json={"activity": "徒步登山", "routeId": route_id}).json()
        assert plan["note"]
        assert [o["route"]["id"] for o in plan["options"]] == [route_id]
        assert plan["weather"]["targetRouteId"] == route_id
    missing = client.post("/api/plan", json={"routeId": "missing"}).json()
    assert not missing["options"] and "下线" in missing["note"]
    chat = client.post("/api/agent/chat", json={
        "message": "推荐一条徒步路线，半日4小时", "brief": {"routeId": "moganshan-gudao"},
    }).json()
    assert chat["mapFocus"]["routeId"] == "moganshan-gudao"
    assert chat["recommendations"]["routes"][0]["routeId"] == "moganshan-gudao"


def test_manual_snapshot_round_trip(client):
    ids = {"xiangshan-zhiwuyuan", "moganshan-gudao"}
    for route_id in ids:
        response = client.post("/api/me/routes", json={
            "source": "manual", "title": route_id, "distanceKm": 8, "plan": {"routeId": route_id},
        })
        assert response.status_code == 201
    items = client.get("/api/me/routes?source=manual").json()["items"]
    assert {item["plan"]["routeId"] for item in items} == ids
    assert not any(item["libraryRouteId"] for item in items)
