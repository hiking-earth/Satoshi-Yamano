"""仅在隔离库插入合成记录。校验角色、真实会话、审核事务及公开候选的一致性。"""
import json
import sqlite3
from contextlib import closing
from datetime import date,timedelta
from uuid import uuid4

import pytest
from tests.conftest import register
from app.services import catalog as cat,route_review as review

ROOT="/api/admin/route-reviews"
KEY="ext-review-fixture"
CENTER={"lat":30.0,"lon":110.0}


def seed(folder):
    row=dict(id=KEY,name="云杉谷 · 隔离测试线",type="徒步登山",kind="route",category="徒步",region="隔离测试",
             details={},center=CENTER,flags=[],track=[],mapEligible=True,plannerEligible=False,
             distanceKm=1.11,durationHours=1,durationEstimated=True,durationDays=None,
             sources=[dict(label="合成测试数据",recordId="TEST",url="https://example.invalid/test",collectedAt="2000-01-01")])
    with closing(sqlite3.connect(cat.database(folder))) as db,db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS batches(id TEXT PRIMARY KEY,enabled INTEGER);
        CREATE TABLE IF NOT EXISTS active_catalog(id TEXT PRIMARY KEY,batch TEXT,payload TEXT);
        CREATE TABLE IF NOT EXISTS changes(seq INTEGER PRIMARY KEY,batch TEXT,record TEXT,kind TEXT,payload TEXT,active INTEGER DEFAULT 1);
        """)
        for b in (cat.BATCH,cat.UPDATE):
            db.execute("INSERT OR IGNORE INTO batches(id,enabled) VALUES(?,1)",(b,))
        db.execute("INSERT INTO active_catalog VALUES(?,?,?)",(KEY,cat.UPDATE,json.dumps(row)))
        db.execute("INSERT INTO active_catalog VALUES(?,?,?)",("ext-place",cat.UPDATE,json.dumps(
            dict(row,id="ext-place",name="隔离测试峰",category="爬山",kind="peak",mapEligible=False,center=None))))


def evidence():
    return dict(url="https://example.invalid/test",method="隔离样例交叉核对",license="仅供测试",
                checkedAt=str(date.today()),expiresAt=str(date.today()+timedelta(days=5)),
                scope="隔离验证",authority="测试机构",center=CENTER,role="路线中心",originalCrs="WGS84",
                locationBasis="合成坐标，与样例区域及半球一致")


def risk():
    return dict(**evidence(),activity="徒步登山",closed=False,conflict=False,riskBasis="隔离规则测试",
        fields=dict(distanceKm=1.11,ascentM=10,durationHours=1,difficulty="新手",bestSeasons=["春","秋"],
                    riskLevel="低",signal="一般",permit="合成开放条件",supplies=["样例补给"],exits=["样例下撤"],
                    rescue=dict(name="测试",phone="000"),riskPoints=["样例风险"],gearNeeds=["样例装备"],
                    surface="样例路面",packStyle="轻装",summary="仅用于自动化验收"))


@pytest.fixture
def actors(client,monkeypatch):
    seed(client.app_settings.data_dir)
    headers=[]
    for i,role in enumerate(("ROUTE_ADMIN_IDS","ROUTE_REVIEWER_IDS",None)):
        account=register(client,f"test-review-{i}@example.com")
        if role:
            monkeypatch.setenv(role,account["user"]["id"])
        headers.append({"Authorization":"Bearer "+account["token"]})
    return headers


def command(v,action,part="position",proof=None,**args):
    return dict(batch=cat.UPDATE,expectedVersion=v,action=action,part=part,requestId=uuid4().hex,
                proof=proof or evidence(),reason="仅限隔离验收",**args)


def send(client,headers,body,key=KEY):
    path=ROOT+"/"+key+"/"
    if body["action"] in ("approve","pause","resume","undo"):
        preview=client.post(path+"preview",headers=headers,json=body)
        if not preview.is_success:
            return preview
        body["previewId"]=preview.json()["previewId"]
    if body["action"]=="draft":
        return client.put(path+"draft",headers=headers,json=body)
    return client.post(path+("undo" if body["action"]=="undo" else "decision"),headers=headers,json=body)


def test_review_permissions_and_audit(client,actors):
    boss,staff,ordinary=actors
    for path in ("","/me","/history","/"+KEY):
        assert client.get(ROOT+path).status_code==401
        assert client.get(ROOT+path,headers=ordinary).status_code==403
    assert client.get(ROOT,headers=staff).json()["total"]==1
    assert client.get(ROOT+"?section=places",headers=staff).json()["total"]==1
    assert client.get(ROOT+"/xiangshan-zhiwuyuan",headers=boss).status_code==404
    assert send(client,staff,command(0,"approve","review",risk())).status_code==403
    assert send(client,staff,command(0,"pause")).status_code==403
    assert send(client,boss,command(0,"return")).status_code==400
    assert send(client,boss,command(0,"approve","review",risk()),"ext-place").status_code==400
    assert send(client,staff,command(0,"approve",proof={"url":"https://example.invalid"})).status_code==400
    claim=command(0,"claim")
    assert send(client,staff,claim).json()==send(client,staff,claim).json()
    assert send(client,boss,command(0,"draft")).status_code==409
    assert send(client,staff,command(1,"return",missing=["位置依据"])).is_success
    assert send(client,staff,command(2,"draft")).is_success
    assert send(client,staff,command(3,"submit")).is_success
    assert client.get("/api/catalog/"+KEY).json()["item"]["coordinateStatus"]=="reference"
    assert send(client,staff,command(4,"approve")).is_success
    detail=client.get("/api/catalog/"+KEY).json()["item"]
    assert not detail["plannerEligible"] and "reviewer" not in str(detail)
    assert send(client,staff,command(5,"approve","basic",dict(evidence(),name="测试修订名"))).is_success
    assert client.get("/api/catalog/"+KEY).json()["item"]["name"]=="测试修订名"
    assert client.get(ROOT+"/history",headers=boss).json()["total"]==6


def test_review_claim_protection(client,actors):
    boss,staff,ordinary=actors
    assert client.get(ROOT+"?limit=0").status_code==401
    assert send(client,ordinary,command(0,"draft")).status_code==403
    assert send(client,boss,command(0,"claim")).is_success
    for action in ("claim","draft","submit"):
        assert send(client,staff,command(1,action)).status_code==409
    assert client.get(ROOT+"/history",headers=boss).json()["total"]==1


def test_review_publishing(client,actors):
    boss,staff,_=actors
    def eligible(expected):
        options=client.post("/api/plan",json={"routeId":KEY}).json()["options"]
        reply=client.post("/api/agent/chat",json={"routeId":KEY,"message":"指定路线"}).json()
        assert bool(options)==bool(reply["plan"]["options"])==expected
        assert client.get("/api/catalog/"+KEY).json()["item"]["plannerEligible"]==expected
    eligible(False)
    assert send(client,staff,command(0,"approve")).is_success
    eligible(False)
    approved=send(client,boss,command(1,"approve","review",risk())).json()
    eligible(True)
    assert send(client,boss,command(2,"pause")).is_success
    eligible(False)
    assert send(client,boss,command(3,"resume")).is_success
    eligible(True)
    closed=send(client,boss,command(4,"approve","review",dict(risk(),closed=True))).json()
    eligible(False)
    assert send(client,boss,command(0,"undo",changeId=closed["changeId"]),"ext-place").status_code==400
    assert send(client,boss,command(5,"undo",changeId=closed["changeId"])).is_success
    eligible(True)
    day=str(date.today()+timedelta(days=6))
    assert not client.get(ROOT+"/"+KEY+"?departure="+day,headers=staff).json()["current"]["plannerEligible"]
    assert not client.post("/api/plan",json={"routeId":KEY,"date":day}).json()["options"]
    assert send(client,boss,command(6,"undo",changeId=approved["changeId"])).is_success
    eligible(False)


def test_rollback_on_log_failure(client,actors):
    boss,staff,_=actors
    folder=client.app_settings.data_dir
    review.migrate(folder)
    with review.transaction(folder,True) as db:
        db.execute("CREATE TRIGGER stop_log BEFORE INSERT ON review_events BEGIN SELECT RAISE(ABORT,'test'); END")
    body=review.Decision.model_validate(command(0,"approve"))
    actor={"role":"admin","id":"fixture"}
    body.previewId=review.process(folder,KEY,body,actor,True)["previewId"]
    with pytest.raises(sqlite3.IntegrityError):
        review.process(folder,KEY,body,actor)
    detail=review.details(folder,KEY,"")
    assert detail["version"]==0 and not detail["changes"] and not detail["history"]


def test_geometry(client,actors):
    _,staff,_=actors
    def line(points):
        return dict(evidence(),format="geojson",content=json.dumps({"type":"LineString","coordinates":points}))
    assert send(client,staff,command(0,"approve","geometry",line([[110,30],[120,32]]))).status_code==400
    assert send(client,staff,command(0,"approve","geometry",line([[110,30],[110,30.01]]))).is_success
    item=client.get("/api/catalog/"+KEY).json()["item"]
    assert item["trackKind"]=="gpsRecorded" and not item["plannerEligible"]
