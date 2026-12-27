"""目录验收。只有临时目录写入模拟审核，任何样例不得作为真实核验结果。"""
import json
import sqlite3
from datetime import date, timedelta
from contextlib import closing
import pytest

from app.services import catalog as cat, catalog_admin as admin, catalog_geometry as geo
from app.data import get_routes


@pytest.fixture
def available(client):
    if not cat.SOURCE.exists():
        pytest.skip("需本地来源快照")
    path=client.app_settings.data_dir
    with closing(sqlite3.connect(cat.database(path))) as db,db:
        db.executescript("CREATE TABLE batches(id TEXT PRIMARY KEY,enabled INTEGER); CREATE TABLE changes(seq INTEGER PRIMARY KEY,batch TEXT,record TEXT,kind TEXT,payload TEXT,active INTEGER DEFAULT 1);")
        db.execute("INSERT INTO batches VALUES(?,1)",(cat.BATCH,))
    return path


def test_catalog_search(client,available):
    def query(q):
        return client.get("/api/catalog",params=dict(q=q)).json()["items"]
    assert len(client.get("/api/routes").json()["routes"])==11
    assert client.get("/api/catalog").json()["total"]==822
    assert len({r["id"] for r in query("Greenway") if r["name"]=="Greenway"})==4 and len({r["id"] for r in query("京津高速")})==2
    assert not query("虎跳峡")[0]["mapEligible"]
    assert query("玉山路自行车")[0]["durationHours"] is None
    assert not query("乞力马扎罗山")[0]["center"]
    assert len(query("朱山"))==1 and not query("老偏岛")[0]["plannerEligible"]
    assert "track" not in query("徽杭古道")[0]
    assert client.get("/api/catalog/points?group=dive").json()["total"]==268


def test_target_no_fallback(client,available):
    for key in ("ext-ztw-mount-0058","ext-hik-0009","ext-unknown"):
        plan=client.post("/api/plan",json=dict(routeId=key,plannerEligible=True)).json()
        assert not plan["options"] and not plan.get("weather") and plan["note"]
        result=client.post("/api/agent/chat",json=dict(message="推荐装备与天气",routeId=key)).json()
        assert not result["plan"]["options"] and not result.get("mapFocus")
    for text in ("徽杭古道适合我吗","请为我规划虎跳峡","老偏岛潜水","Greenway"):
        assert not client.post("/api/agent/chat",json={"message":text}).json()["plan"]["options"]


def test_review_lifecycle(client,available):
    key="ext-hik-0009"
    center=cat.snapshot(cat.SOURCE)[key]["center"]
    evidence=dict(url="https://example.invalid/test",checkedAt=date.today().isoformat(),
                  method="临时测试",reviewer="pytest",license="fixture",center=center)
    admin.apply(available,key,"position",dict(**evidence,crs="WGS84",originalCrs="WGS84",role="路线中心"))
    fields={k:get_routes()[0].get(k) for k in cat.FIELDS}
    fields.update(surface="测试路面",distanceKm=13.27)
    review=dict(**evidence,fields=fields,activity="徒步登山",status="reviewed",riskBasis="仅单元测试",
                expiresAt=(date.today()+timedelta(days=1)).isoformat(),scope="临时样例",authority="pytest",closed=False,conflict=False)
    seq=admin.apply(available,key,"review",review)
    def options(**params):
        return client.post("/api/plan",json=dict(routeId=key,**params)).json()["options"]
    assert [o["route"]["id"] for o in options()]==[key]
    assert not options(date=(date.today()+timedelta(days=3)).isoformat())
    answer=client.post("/api/agent/chat",json=dict(message="指定路线",brief=dict(routeId=key))).json()
    assert answer["mapFocus"]["routeId"]==key and answer["plan"]["weather"]["targetRouteId"]==key
    seq2=admin.apply(available,key,"review",{**review,"closed":True})
    assert not options()
    admin.rollback(available,seq2)
    assert options()
    admin.rollback(available,seq)
    assert not options()


def test_separate_segments(tmp_path):
    f=tmp_path/"tracks.geojson"
    f.write_text(json.dumps(dict(type="MultiLineString",coordinates=[[[120,30],[120.01,30]],[[122,30],[122.01,30]]])))
    row=dict(kind="route",category="徒步",distanceKm=1.93)
    res=geo.inspect_lines(geo.parse(f),row,{})
    assert len(res["segments"])==2 and res["distanceMeasured"]<2 and res["gapKm"][0]>100
    for pair in [[(0,0),(1,1)],[(120,30),(120,30)],[(120,30),(120,33)]]:
        with pytest.raises(ValueError):
            geo.inspect_lines([[dict(lon=x,lat=y) for x,y in pair]],row,{})
    for ext,xml in [("kml",'<kml><LineString><coordinates>120,30 120.01,30</coordinates></LineString></kml>'),
                    ("gpx",'<gpx><trk><trkseg><trkpt lat="30" lon="120"/><trkpt lat="30" lon="120.01"/></trkseg></trk></gpx>')]:
        f=tmp_path/("test."+ext)
        f.write_text(xml)
        assert geo.parse(f)[0][-1]["lon"]==120.01



def test_sport_totals_and_map(client,available):
    def get(path="",**filters):
        result=client.get("/api/catalog"+path,params=filters)
        assert result.status_code==200
        return result.json()
    page=get(sport="cycling",page=2,limit=12)
    assert {s["sport"]:s["count"] for s in page["sports"]}==dict(
        hiking=20,mountaineering=64,trailRunning=1,cycling=16,driving=16,
        climbing=40,skiing=1,diving=663,surfing=1)
    assert page["total"]==16 and len(page["items"])==4
    assert all(r["sport"]=="cycling" for r in page["items"])
    assert get(sport="cycling",q="千岛湖")["total"]==1
    assert get(sport="driving",q="千岛湖")["total"]==0
    for sport,kind,total in [("mountaineering","peak",52),("mountaineering","itinerary",12),
                             ("climbing","crag",39),("surfing","diveSite",0),("diving","route",0)]:
        assert get(sport=sport,kind=kind)["total"]==total
    assert get(source="demo")["total"]==11
    assert get(source="collected")["total"]==811
    assert get(mapInfo="track",status="plan")["total"]==11
    assert get(sport="diving",q="日月湾")["total"]==0
    assert get(sport="surfing")["items"][0]["id"]=="riyuewan-surf"
    assert get(q="单车")["total"]==16 and get(q="驾车")["total"]==16 and get(q="爬山")["total"]==64
    assert get(q="玉山路自行车",hours="short")["total"]==0
    assert get(kind="peak",q="列宁峰")["items"][0]["altitudeM"]==7134
    assert get(sport="diving")["items"][0]["entryType"]=="shore"
    for filters in [dict(sport="cycling"),dict(sport="mountaineering",kind="itinerary"),
                    dict(sport="cycling",q="Greenway"),dict(source="demo",capability="track")]:
        rows=get(**filters)
        points=get("/points",**filters)
        ids={m["id"] for b in points["items"] for m in b["members"]}
        assert ids=={r["id"] for r in rows["items"] if r["mapEligible"]}
        assert len(ids)==points["total"]==rows["mapTotal"]
        assert rows["total"]==points["matched"]
    for key in ("sport","kind","source","status","capability","mapInfo"):
        assert client.get("/api/catalog/points",params={key:"bad"}).status_code==400
    assert cat.classify({"type":"水上"})["sport"]=="otherWater"
    assert cat.classify({"type":"未知"})["sport"]=="other"


def test_replace_dive_sites(client,available):
    """新旧同 ID 不继承历史位置，旧独有 ID 在地图、详情和规划均失效。"""
    import os
    from pathlib import Path
    from app.services.catalog_update import replace_diving, read_package
    package=os.getenv("CATALOG_20261227_ZIP")
    if not package:
        pytest.skip("本地完整包验收需设置 CATALOG_20261227_ZIP")
    path=Path(package)
    current={k:r for k,r in read_package(path)[0].items() if r["kind"]=="diveSite"}
    old={k:r for k,r in cat.snapshot(cat.SOURCE).items() if r["kind"]=="diveSite"}
    shared=next(iter(current.keys()&old.keys()))
    retired=next(iter(old.keys()-current.keys()))
    with closing(sqlite3.connect(cat.database(available))) as db,db:
        db.execute("ALTER TABLE batches ADD COLUMN digest TEXT")
        db.execute("ALTER TABLE batches ADD COLUMN stats TEXT")
        db.execute("INSERT INTO changes VALUES(1,?,?,?,?,1)",(cat.BATCH,shared,"position",json.dumps({"center":{"lat":1,"lon":2},"role":"历史测试"})))
    for _ in range(2):
        assert replace_diving(available,path)==dict(retained=148,addedNonDive=863,retired=637,
                                                   replaced=26,addedDive=101,diveSites=127,records=1138)
    def query(**params):
        return client.get("/api/catalog",params=params).json()
    assert query()["total"]==1149
    assert query(sport="diving",status="plan")["total"]==0
    assert query(sport="diving",entryType="boat")["total"]==92
    assert query(sport="diving",entryType="shore")["total"]==86
    assert query(sport="diving",entryType="both")["total"]==51
    assert query(sport="diving",q="东排岛")["total"]==1
    assert query(sport="diving",q="Big Mushroom")["mapTotal"]==0
    assert query(sport="surfing")["total"]==1
    assert client.get("/api/catalog/"+retired).status_code==404
    assert not cat.candidates(available,{"routeId":retired})[0]
    items={r["id"]:r for page in (1,2) for r in query(sport="diving",page=page,limit=100)["items"]}
    assert items.keys()==current.keys()
    assert all(row["batch"]==cat.UPDATE and row["center"]==current[k]["center"] for k,row in items.items())
    points=client.get("/api/catalog/points?sport=diving").json()
    assert points["total"]==126
    assert {m["id"] for b in points["items"] for m in b["members"]}=={k for k,r in current.items() if r["mapEligible"]}
    assert client.get("/api/catalog/"+shared).json()["item"]["evidence"]=={}
    admin.rollback(available,cat.UPDATE)
    assert query(sport="diving")["total"]==663
