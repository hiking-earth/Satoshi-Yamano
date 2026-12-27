"""本地导入、审核和回滚。仅 CLI 可写，不暴露网络写入口。"""
import argparse
import hashlib
import json
import sqlite3
import zipfile
from collections import Counter
from contextlib import closing
from datetime import date
from pathlib import Path

from ..config import Settings
from .catalog import SOURCE,BATCH,UPDATE,active_rows,database,snapshot,records,ROLES,approved_fields
from .catalog_geometry import km,valid,parse,inspect_lines

DIGEST="eece59c60ac13bed2a9f2403f189475bfe01aed1ab078c78e54dcb3059e83e99"


def install(folder, archive, source=SOURCE):
    # 固定快照哈希，拒绝其他批次覆写；只提取视图所在库和核验清单。
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError("批次校验失败")
    with zipfile.ZipFile(archive) as z:
        report=json.loads(z.read("review.json"))
        blob=z.read("route_catalog.sqlite")
    with closing(sqlite3.connect(":memory:")) as db:
        db.deserialize(blob)
        counts=[db.execute("SELECT COUNT(*) FROM "+t).fetchone()[0] for t in ("source_records","catalog","app_catalog","map_points")]
        if counts!=[830,829,811,401] or db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
            raise ValueError(counts)
        rows=[json.loads(p) for p, in db.execute("SELECT payload FROM app_catalog")]
        flags=Counter(f for row in rows for f in row["flags"])
        expected=report["stats"]["flags"].copy()
        expected["missingCoordinates"]-=18
        unique={r["id"] for r in rows if r["id"].startswith("ext-")}
        if flags!=expected or len(unique)!=811 or Counter(r["kind"] for r in rows)!=dict(route=45,itinerary=12,peak=52,crag=39,diveSite=663):
            raise ValueError("复核统计不一致")
        links=set(db.execute("SELECT recordId,catalogId FROM source_records"))
        if not all((s["recordId"],r["id"]) in links for r in rows for s in r["sources"]):
            raise ValueError("来源对应异常")
    source.parent.mkdir(parents=True,exist_ok=True)
    if not source.exists():
        with source.open("xb") as f:
            f.write(blob)
    if source.read_bytes()!=blob:
        raise ValueError("已存在其他来源库")
    folder.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(database(folder))) as db,db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS batches(id TEXT PRIMARY KEY,digest TEXT,stats TEXT,enabled INTEGER);
        CREATE TABLE IF NOT EXISTS changes(seq INTEGER PRIMARY KEY,batch TEXT,record TEXT,kind TEXT,payload TEXT,active INTEGER DEFAULT 1,created TEXT DEFAULT CURRENT_TIMESTAMP);
        """)
        db.execute("INSERT INTO batches VALUES(?,?,?,1) ON CONFLICT(id) DO UPDATE SET enabled=1",
                   (BATCH,DIGEST,json.dumps(report["stats"])))
    return dict(source=830,uniqueRows=829,records=len(rows),uniqueIds=len(unique),points=401,references=18)


def validate_patch(raw,kind,value):
    if kind=="hold":
        return {"paused":value["paused"]}
    if not all(isinstance(value.get(k),str) and value[k].strip() for k in ("url","checkedAt","method","reviewer","license")) or not value["url"].startswith("https://"):
        raise ValueError("缺少核验链接、方法、日期、审核人或许可")
    if date.fromisoformat(value["checkedAt"])>date.today():
        raise ValueError("审核日期在未来")
    if kind=="basic":
        if not value.get("name","").strip():
            raise ValueError("名称不能为空")
    elif kind=="position":
        if not valid(value.get("center")) or value.get("crs")!="WGS84" or not value.get("role") or not value.get("originalCrs"):
            raise ValueError("坐标证据不足")
    elif kind=="review":
        if value.get("status") not in ("unknown","pending","reviewed","expired") or not value.get("authority") or not value.get("activity") or not value.get("scope"):
            raise ValueError("审核依据不完整")
        date.fromisoformat(value["expiresAt"])
        for day in value.get("closedDates",[]):
            if date.fromisoformat(day).isoformat()!=day:
                raise ValueError("禁行日格式应为 YYYY-MM-DD")
        if value["status"]=="reviewed":
            bad=approved_fields(value["fields"],raw["category"])
            if bad or not valid(value.get("center")) or not value.get("riskBasis"):
                raise ValueError("风险依据或字段不足 "+str(bad))
    elif kind=="geometry":
        if value.get("trackKind") not in ("gpsRecorded","mappedGeometry"):
            raise ValueError("线形类型错误")
        if value["trackKind"]=="mappedGeometry" and not (value.get("objectId") and value.get("version")):
            raise ValueError("缺少地图对象和版本")
        if raw["kind"]=="itinerary" and (len(value.get("segmentDays",[]))!=len(value["original"]) or not all(1<=n<=raw["durationDays"] for n in value["segmentDays"])):
            raise ValueError("需要每个分段的行程天数")
        value=inspect_lines(value["original"],raw,value)
    else:
        raise ValueError(kind)
    return value


def write_change(db,batch,key,kind,value,auto=False):
    """调用方持有写锁，决策与日志必须一并提交。"""
    payload=json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False)
    last=db.execute("SELECT seq,payload,active FROM changes WHERE batch=? AND record=? AND kind=? ORDER BY seq DESC",(batch,key,kind)).fetchone()
    if last and auto:
        return last[0]
    return db.execute("INSERT INTO changes(batch,record,kind,payload) VALUES(?,?,?,?)",(batch,key,kind,payload)).lastrowid


def apply(folder,key,kind,value,auto=False,source=SOURCE):
    with closing(sqlite3.connect(database(folder))) as db:
        raw=active_rows(db,source)[key]
    batch=raw["batch"]
    value=validate_patch(raw,kind,value)
    with closing(sqlite3.connect(database(folder))) as db,db:
        db.execute("BEGIN IMMEDIATE")
        if active_rows(db,source).get(key,{}).get("batch")!=batch:
            raise ValueError("审核期间目录已变化，请重新核验")
        seq=write_change(db,batch,key,kind,value,auto)
        touch_task(db,batch,key)
        return seq


def touch_task(db,batch,key):
    # CLI 若并发修改了生效版本，网页上的旧表单必须重新读取。
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='review_tasks'").fetchone():
        db.execute("INSERT INTO review_tasks(batch,record,version) VALUES(?,?,1) ON CONFLICT(batch,record) DO UPDATE SET version=version+1",(batch,key))


def revoke_change(db,batch,key,seq):
    if db.execute("UPDATE changes SET active=0 WHERE batch=? AND record=? AND seq=? AND active=1",
                  (batch,key,seq)).rowcount!=1:
        raise ValueError("变更不属于该记录或已被撤销")


def rollback(folder,target):
    with closing(sqlite3.connect(database(folder))) as db,db:
        if target in (BATCH,UPDATE):
            db.execute("UPDATE batches SET enabled=0 WHERE id=?",(target,))
        else:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT batch,record FROM changes WHERE seq=?",(int(target),)).fetchone()
            if not row:
                raise ValueError("无此变更")
            revoke_change(db,*row,int(target))
            touch_task(db,*row)


def enrich(folder):
    # 逐个核对山名、山峰类别、所在国家资料。山体参考点不声称是入口或测量山顶。
    for suffix,name,q,lat,lon,role,why in [
        ("0001","列宁峰","Q838587",39+20/60+37/3600,72+52/60+40/3600,"山峰参考点","原文吉尔吉斯斯坦与塔吉克斯坦边界，山名与边境山峰相符"),
        ("0040","乞力马扎罗山","Q7296",-(3+4/60),37+21/60+33/3600,"山体参考点","坦桑尼亚乞力马扎罗山，原文南半球与原纬度矛盾，采用独立山体坐标")]:
        key="ext-ztw-mount-"+suffix
        if snapshot(SOURCE)[key]["name"]!=name:
            raise ValueError(key)
        apply(folder,key,"position",dict(center=dict(lat=lat,lon=lon),role=role,crs="WGS84",originalCrs="WGS84",
            reviewer="公开资料交叉核对",method=why,url="https://www.wikidata.org/wiki/"+q,license="CC0",
            checkedAt=date.today().isoformat()),True)
    elements={}
    for path in [*SOURCE.parent.glob("osm-*.json"),*(folder/"catalog-cache").glob("*.json")]:
        for obj in json.loads(path.read_text(encoding="utf8"))["elements"]:
            elements[obj["id"]]=obj
    errors={}
    for row in snapshot(SOURCE).values():
        if row["kind"]!="route":
            continue
        matches=[]
        for x in elements.values():
            tags=x.get("tags",{})
            if x["type"]!="relation" or tags.get("name")!=row["name"] or tags.get("route") not in {"徒步":["hiking"],"骑行":["bicycle","cycling","mtb"],"自驾":["road"]}[row["category"]]:
                continue
            b=x["bounds"]
            center={k:(b["min"+k]+b["max"+k])/2 for k in ("lat","lon")}
            if km(center,row["center"])<.1:
                matches.append(x)
        if len(matches)!=1:
            errors[row["id"]]="批量 URL 无对象 ID，缺少匹配的授权对象缓存" if not matches else "同名同区域多候选"
            continue
        x=matches[0]
        try:
            if any(m["type"]!="way" or not m.get("geometry") for m in x["members"]):
                raise ValueError("成员不全")
            evidence=dict(checkedAt=date.today().isoformat(),method="原名、运动、边界中心100米内、段内长度核对，未实测",
                reviewer="OSM 关系比对",url="https://www.openstreetmap.org/relation/"+str(x["id"]),
                license="© OpenStreetMap contributors · ODbL 1.0",objectId=x["id"],version=x["version"],
                trackKind="mappedGeometry",members=[[m["ref"],m["role"]] for m in x["members"]],
                original=[m["geometry"] for m in x["members"]])
            apply(folder,row["id"],"geometry",evidence,True)
        except ValueError as exc:
            errors[row["id"]]=str(exc)
    return errors


def report(folder,errors):
    rows=records(folder)
    queue=[]
    for row in rows:
        why=list(row["reasons"])
        if row["kind"]=="route" and row["trackKind"]=="none":
            why.append(errors.get(row["id"],"批量查询来源，需要唯一 OSM 对象与版本或授权 GPS"))
        if row["kind"]=="itinerary" and row["trackKind"]=="none":
            why.append("需按天标明的原始 GPX、GeoJSON 或 KML 与许可")
        if not row["mapEligible"]:
            why.append({"diveSite":"未取得批量补点许可，需原站授权潜点 WGS84 坐标，排除异地同名",
                        "route":"需提供授权坐标及路线位置依据","crag":"需核验岩场位置",
                        "peak":"无唯一山峰位置证据，需山名、地区及权威坐标",
                        "itinerary":"发布页仅有行程摘要，缺逐日授权轨迹及可核验入口"}[row["kind"]])
        if "sharedCoordinates" in row["flags"]:
            why.append("共点保留独立 ID，需核实位置角色")
        if "reviewSource" in row["flags"]:
            why.append("来源估计或未核实，需独立证据")
        queue.append({**{k:row[k] for k in ("id","batch","name","kind","region","flags","trackKind","coordinateStatus","sources")},"issues":why})
    stats=dict(records=len(rows),uniqueIds=len({r["id"] for r in rows}),points=sum(r["mapEligible"] for r in rows),
               verified=sum(r["coordinateStatus"]=="verified" for r in rows),risk=sum(r["riskStatus"]=="reviewed" for r in rows),
               planner=sum(r["plannerEligible"] for r in rows),tracks=Counter(r["trackKind"] for r in rows))
    with closing(sqlite3.connect(database(folder))) as db:
        history=db.execute("SELECT seq,record,kind,active FROM changes ORDER BY seq").fetchall()
    (folder/"catalog-revisions.json").write_text(json.dumps(history),encoding="utf8")
    (folder/"catalog-review.json").write_text(json.dumps(dict(stats=stats,items=queue),ensure_ascii=False,indent=2),encoding="utf8")
    return stats


def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["import","replace-diving","enrich","apply","rollback","report"])
    p.add_argument("arg",nargs="?")
    folder=Settings.from_env().data_dir
    args=p.parse_args()
    if args.action=="import":
        print(install(folder,Path(args.arg)))
        return
    if args.action=="replace-diving":
        from .catalog_update import replace_diving
        print(replace_diving(folder,Path(args.arg)))
    errors={}
    if args.action=="enrich":
        errors=enrich(folder)
        print(Counter(errors.values()))
    if args.action=="rollback":
        rollback(folder,args.arg)
    if args.action=="apply":
        path=Path(args.arg)
        data=json.loads(path.read_text(encoding="utf-8-sig"))
        if data["kind"]=="geometry":
            data["value"]["original"]=parse(path.parent/data["file"])
        print("seq",apply(folder,data["id"],data["kind"],data["value"]))
    print(report(folder,errors))


if __name__=="__main__":
    main()
