from app.services.insole import simulate_insole_session


def test_catalog_profile_opt_in(client):
    result = client.get("/api/routes", params={"q":"武功山","includeProfile":True}).json()["routes"]
    route = next(r for r in result if r["name"] == "武功山金顶穿越")
    assert route["elevationProfile"] == client.get("/api/routes/"+route["id"]).json()["route"]["elevationProfile"]
    assert client.get("/api/routes/recommended?includeProfile=true").json()["items"][0]["elevationProfile"]
    assert "elevationProfile" not in client.get("/api/routes").json()["routes"][0]


def test_simulation_windows():
    result = simulate_insole_session(47,"walk",42)
    series = result["metrics"]["cadenceSeries"]
    assert [p["elapsedSec"] for p in series] == [15,30,45,47]
    assert series[-1]["stepsPerMinute"] == 30 * sum(f["steps"] for f in result["frames"][-2:])
    assert "cadenceSeries" not in simulate_insole_session(60,"ride",42)["metrics"]


def test_series_saved(client):
    headers = {"X-Client-Id":"atlas-test-001"}
    s = client.post("/api/insole/simulate",json={"activity":"run"},headers=headers).json()["session"]
    item = client.get("/api/insole/sessions/"+s["id"],headers=headers).json()["session"]
    assert item["metrics"]["cadenceSeries"] == s["metrics"]["cadenceSeries"]


def test_h5_reload_policy(tmp_path, monkeypatch):
    from app.main import create_app
    from app.config import Settings
    from fastapi.testclient import TestClient
    (tmp_path / "index.html").write_text("<html></html>")
    monkeypatch.setenv("WEB_DIST", str(tmp_path))
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    with TestClient(create_app(Settings.from_env())) as browser:
        page = browser.get("/")
        cached = browser.get("/", headers={"If-None-Match":page.headers["etag"]})
        assert cached.status_code == 304
        for response in (page, cached):
            assert "microphone=(self)" in response.headers["permissions-policy"]
        assert "microphone=()" in browser.get("/api/health").headers["permissions-policy"]
