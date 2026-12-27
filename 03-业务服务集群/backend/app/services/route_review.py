"""路线审查事务和只读投影。授权由路由校验，任务与发布补丁独立，所有写入与审计共用连接。"""
from contextlib import closing, contextmanager
from collections import Counter
from datetime import datetime, date, timedelta, timezone
import hashlib
import json
import sqlite3
from typing import Literal
from urllib.parse import urlsplit
from xml.etree.ElementTree import ParseError

from pydantic import BaseModel, ConfigDict, Field, StrictBool
from ..errors import ApiError
from . import catalog as cat, catalog_admin as admin, catalog_geometry as geo

PARTS = ("basic","position","geometry","review")
ADMIN_ONLY = ("pause","resume","undo")
STATES = ("pending","working","returned","submitted","approved","rejected","paused","expired")
SCHEMA = """
CREATE TABLE IF NOT EXISTS review_tasks(
 batch TEXT,record TEXT,version INTEGER NOT NULL DEFAULT 0,state TEXT DEFAULT 'pending',
 assignee TEXT DEFAULT '',draft TEXT DEFAULT '{}',updated TEXT DEFAULT '',
 PRIMARY KEY(batch,record));
CREATE TABLE IF NOT EXISTS review_events(
 id INTEGER PRIMARY KEY,batch TEXT NOT NULL,record TEXT NOT NULL,version INTEGER NOT NULL,
 actor TEXT NOT NULL,action TEXT NOT NULL,part TEXT NOT NULL,reason TEXT NOT NULL,
 changed TEXT NOT NULL,seq INTEGER,created TEXT NOT NULL,request TEXT NOT NULL,
 fingerprint TEXT NOT NULL,result TEXT NOT NULL,UNIQUE(actor,request),UNIQUE(batch,record,version));
CREATE INDEX IF NOT EXISTS review_events_target ON review_events(batch,record,id);
"""


class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False,str_strip_whitespace=True)


class Proof(Strict):
    url:str=Field("",max_length=1500)
    checkedAt:str=""
    expiresAt:str=""
    method:str=""
    license:str=""
    authority:str=""
    scope:str=""
    name:str=Field("",max_length=180)
    alias:str=Field("",max_length=240)
    region:str=Field("",max_length=160)
    originalCrs:str=""
    role:str=""
    center:dict[Literal["lat","lon"],float]|None=None
    locationBasis:str=""
    trackKind:Literal["gpsRecorded","mappedGeometry"]="gpsRecorded"
    objectId:int|None=Field(None,gt=0)
    version:int|None=Field(None,gt=0)
    expectedKm:float|None=Field(None,gt=0)
    segmentDays:list[int]=Field(default_factory=list,max_length=300)
    format:Literal["gpx","geojson","json","kml"]="gpx"
    content:str=Field("",max_length=524288)
    fields:dict=Field(default_factory=dict)
    riskBasis:str=""
    activity:str=""
    closedDates:list[str]=Field(default_factory=list,max_length=366)
    closed:StrictBool|None=None
    conflict:StrictBool|None=None


class Decision(Strict):
    batch:str=Field(pattern=r"^[0-9]{8}$")
    expectedVersion:int=Field(ge=0)
    requestId:str=Field(min_length=8,max_length=100)
    action:Literal["claim","draft","return","submit","approve","reject","pause","resume","undo"]
    part:Literal["basic","position","geometry","review"]="basic"
    reason:str=Field("",max_length=800)
    missing:list[str]=Field(default_factory=list,max_length=30)
    proof:Proof=Field(default_factory=Proof)
    changeId:int|None=Field(None,gt=0)
    departure:str=""
    previewId:str=""


def dump(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(",",":"))


def digest(obj):
    return hashlib.sha256(dump(obj).encode()).hexdigest()


def migrate(folder):
    folder.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(cat.database(folder))) as db:
        db.executescript(SCHEMA)


@contextmanager
def transaction(folder,write=False):
    with closing(sqlite3.connect(cat.database(folder),timeout=8)) as db,db:
        db.row_factory=sqlite3.Row
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db


def source_rows(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='batches'").fetchone():
        return {}
    return cat.active_rows(db)


def task(db,row):
    found=db.execute("SELECT * FROM review_tasks WHERE batch=? AND record=?",(row["batch"],row["id"])).fetchone()
    return dict(found) if found else dict(version=0,state="pending",draft="{}",assignee="",updated="")


def changes(db,row):
    return [dict(x) for x in db.execute("SELECT seq,kind,payload,active FROM changes WHERE batch=? AND record=? ORDER BY seq",
        (row["batch"],row["id"]))]


def patches(history):
    return {x["kind"]:json.loads(x["payload"]) for x in history if x["active"]}


def state_of(t,parts):
    expiry=min((p["expiresAt"] for p in parts.values() if p.get("expiresAt")),default="")
    if parts.get("hold",{}).get("paused"):
        return "paused",expiry
    if expiry and expiry<date.today().isoformat():
        return "expired",expiry
    return t["state"],expiry


def public(row,parts,day=""):
    return cat.project(cat.evaluate(row,parts,day))


def day_of(value):
    if value and date.fromisoformat(value).isoformat()!=value:
        raise ValueError("日期请按 YYYY-MM-DD 填写")
    return value


def validate(row,parts,body,actor):
    p=body.proof.model_dump()
    kind=body.part
    if not all(p[k] for k in ("authority","scope","license","method","checkedAt","expiresAt","url")):
        raise ValueError("请补齐来源、核验日期、方法、许可、机构、范围和有效期")
    url=urlsplit(p["url"])
    if url.scheme!="https" or not url.hostname or url.username or url.password or any(c.isspace() for c in p["url"]):
        raise ValueError("来源须为不含凭据的 HTTPS 链接")
    if day_of(p["expiresAt"])<date.today().isoformat() or day_of(p["checkedAt"])>date.today().isoformat():
        raise ValueError("核验日期或有效期无效")
    value={k:p[k] for k in ("url","checkedAt","expiresAt","authority","scope","license","method")}
    value["reviewer"]=actor
    if kind=="basic":
        value.update({k:p[k] for k in ("name","alias","region")})
    elif kind=="position":
        if not p["locationBasis"] or not geo.valid(p["center"]):
            raise ValueError("须提供有效 WGS84 坐标及行政区、半球、偏移核对依据")
        if p["role"] not in ("路线中心","山顶","山峰参考点","山体参考点","岩场","潜点","入口","行程参考点"):
            raise ValueError("请选择位置角色")
        value.update(crs="WGS84",**{k:p[k] for k in ("center","role","originalCrs","locationBasis")})
    elif kind=="geometry":
        if row["kind"] not in cat.GROUPS["routes"]:
            raise ValueError("地点不可发布路线轨迹")
        if not p["content"] or len(p["content"].encode())>524288:
            raise ValueError("请提供不超过 512 KiB 的授权轨迹")
        try:
            lines=geo.parse_text(p["content"],"."+p["format"])
        except (ValueError,KeyError,TypeError,AttributeError,IndexError,ParseError,RecursionError) as exc:
            raise ValueError("无法解析轨迹，请检查格式和坐标") from exc
        if sum(map(len,lines))>5000 or len(lines)>300:
            raise ValueError("文件超过 5000 点或 300 段")
        value.update(original=lines,**{k:p[k] for k in ("trackKind","objectId","version","expectedKm","segmentDays")})
    else:
        if row["kind"] not in cat.GROUPS["routes"] or row["category"] not in cat.TYPES:
            raise ValueError("该资料暂不支持风险规划审核")
        if set(p["fields"])-cat.FIELDS.keys():
            raise ValueError("存在未授权的风险字段")
        contact=p["fields"].get("rescue")
        if contact is not None and (not isinstance(contact,dict) or set(contact)!={"name","phone"}):
            raise ValueError("应急联系仅允许名称和电话")
        if p["closed"] is None or p["conflict"] is None:
            raise ValueError("必须确认开放与来源冲突状态")
        if p["activity"]!=cat.TYPES[row["category"]] or p["activity"]!=row["type"]:
            raise ValueError("运动类型与来源不符")
        current=public(row,parts)
        if current["coordinateStatus"]!="verified" or current["center"]!=p["center"]:
            raise ValueError("请先核验坐标并使用当前已核验位置")
        value.update(status="reviewed",**{k:p[k] for k in ("fields","activity","center","closed","conflict","riskBasis","closedDates")})
    return admin.validate_patch(row,kind,value)


def private_patch(part,p):
    result={k:v for k,v in p.items() if k not in ("reviewer","original","segments","members","content")}
    if part=="geometry" and p.get("segments"):
        result["segments"]=[{"start":s[0],"end":s[-1],"points":len(s)} for s in p["segments"]]
    return result


def describe(row,parts,day):
    visible=public(row,parts,day)
    return {**cat.listing(visible),"segments":visible["segments"],"evidence":visible["evidence"],
            "blocked":visible["reasons"],"planning":{k:visible.get(k) for k in cat.FIELDS}}

def process(folder,key,body,user,preview=False):
    actor=user["id"]
    action=body.action
    part=body.part
    if (action in ADMIN_ONLY or (action=="approve" and part=="review")) and user["role"]!="admin":
        raise ApiError(403,"ADMIN_ONLY","该操作需要管理员权限")
    if len(body.model_dump_json().encode())>650000:
        raise ValueError("提交内容过长")
    fingerprint=digest([key,body.model_dump(exclude={"previewId","requestId"})])
    with transaction(folder,not preview) as db:
        if not preview:
            existing=db.execute("SELECT fingerprint,result FROM review_events WHERE actor=? AND request=?",
                                (actor,body.requestId)).fetchone()
            if existing:
                if existing["fingerprint"]!=fingerprint:
                    raise ApiError(409,"REQUEST_CONFLICT","提交编号已被其他操作使用")
                return json.loads(existing["result"])
        row=lookup(db,key)
        t=task(db,row)
        if row["batch"]!=body.batch or body.expectedVersion!=t["version"]:
            raise ApiError(409,"STALE_REVIEW","批次或版本已变化，请比对最新字段后重新提交",{"version":t["version"]})
        history=changes(db,row)
        old=patches(history)
        proposed=dict(old)
        paused=old.get("hold",{}).get("paused",False)
        drafts=json.loads(t["draft"])
        reason=body.reason
        if action in ("return","reject","pause","resume","undo") and not reason:
            raise ValueError("请填写审核理由")
        if action=="return" and not any(s.strip() for s in body.missing):
            raise ValueError("请选择待补项目")
        if row["kind"] not in cat.GROUPS["routes"] and part in ("geometry","review") and action not in ADMIN_ONLY:
            raise ValueError("地点只审查基本资料和坐标")
        assignee=t["assignee"]
        if action in ("claim","draft","submit","return") and assignee and assignee!=actor and user["role"]!="admin":
            raise ApiError(409,"ALREADY_CLAIMED","已由其他人领取")
        if action in ("claim","draft","submit"):
            assignee=actor
        if action in ("draft","submit","return"):
            drafts[part]=body.proof.model_dump()
        if action=="submit" and t["state"] not in ("working","returned","rejected","submitted","pending","approved"):
            raise ValueError("当前状态不可提交")
        seq=None
        patch=None
        if action in ("submit","approve"):
            patch=validate(row,old,body,actor)
            proposed[part]=patch
            if action=="approve":
                drafts.pop(part,None)
        elif action in ("pause","resume"):
            if paused==(action=="pause"):
                raise ValueError("当前暂停状态与操作不匹配")
            part="hold"
            patch={"paused":not paused}
            proposed[part]=patch
        elif action=="undo":
            entry=next((x for x in history if x["seq"]==body.changeId and x["active"]),None)
            if not entry:
                raise ValueError("只能撤销当前资料所属批次的有效变更")
            seq=entry["seq"]
            part=entry["kind"]
            entry["active"]=0
            proposed=patches(history)
        day=day_of(body.departure)
        after=describe(row,proposed,day)
        if action in ("draft","return","reject","claim"):
            before=private_patch(part,json.loads(t["draft"]).get(part,{}))
            new=private_patch(part,drafts.get(part,{}))
        else:
            before=private_patch(part,old.get(part,{}))
            new=private_patch(part,proposed.get(part,{}))
        diff={k:[before.get(k),new.get(k)] for k in sorted(before.keys()|new.keys()) if before.get(k)!=new.get(k)}
        if body.missing:
            diff["missing"]=[[],body.missing]
        stamp=digest([fingerprint,t["version"],after,seq])
        if preview:
            return {"previewId":stamp,"after":after,"diff":diff,"metrics":new}
        if action in ("approve","pause","resume","undo") and body.previewId!=stamp:
            raise ApiError(409,"PREVIEW_REQUIRED","请先预览本次变更并核对影响")
        if action in ("approve","pause","resume"):
            seq=admin.write_change(db,row["batch"],key,part,patch)
        elif action=="undo":
            admin.revoke_change(db,row["batch"],key,seq)
        version=t["version"]+1
        state={"claim":"working","draft":"working","return":"returned","submit":"submitted",
               "reject":"rejected","approve":"approved","undo":"pending"}.get(action,t["state"])
        now=datetime.now(timezone.utc).isoformat(timespec="seconds")
        db.execute("""INSERT INTO review_tasks(batch,record,version,state,assignee,draft,updated)
            VALUES(?,?,?,?,?,?,?) ON CONFLICT(batch,record) DO UPDATE SET version=excluded.version,
            state=excluded.state,assignee=excluded.assignee,draft=excluded.draft,updated=excluded.updated""",
            (body.batch,key,version,state,assignee,dump(drafts),now))
        result={"version":version,"changeId":seq,"state":state_of({"state":state},proposed if action!="submit" else old)[0]}
        db.execute("""INSERT INTO review_events(batch,record,version,actor,action,part,reason,changed,seq,created,request,fingerprint,result)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
           (body.batch,key,version,actor,action,part,reason,dump(diff),seq,now,body.requestId,fingerprint,dump(result)))
        return result


def lookup(db,key):
    row=source_rows(db).get(key)
    if not row:
        raise ApiError(404,"NOT_REVIEWABLE","示例只读或该资料已下线")
    return row


def history_rows(db,key="",batch="",page=1,limit=50):
    clause=" WHERE batch=? AND record=?" if key else (" WHERE batch=?" if batch else "")
    args=(batch,key) if key else ((batch,) if batch else ())
    count=db.execute("SELECT count(*) FROM review_events"+clause,args).fetchone()[0]
    rows=db.execute("SELECT id,batch,record,version,actor,action,part,reason,changed,seq,created FROM review_events"+
                    clause+" ORDER BY id DESC LIMIT ? OFFSET ?",(*args,limit,(page-1)*limit))
    result=[]
    for r in rows:
        item=dict(r)
        item["actor"]=item["actor"][-8:]
        item["diff"]=json.loads(item.pop("changed"))
        result.append(item)
    return {"total":count,"items":result}


def details(folder,key,departure):
    with transaction(folder) as db:
        row=lookup(db,key)
        t=task(db,row)
        log=changes(db,row)
        parts=patches(log)
        state,expiry=state_of(t,parts)
        current=describe(row,parts,day_of(departure))
        history=history_rows(db,key,row["batch"])
        return {"version":t["version"],"state":state,"workflow":t["state"],"expiresAt":expiry,
            "assignee":t["assignee"][-8:],"drafts":json.loads(t["draft"]),
            "original":describe(row,{},""),"current":current,"flags":row["flags"],
            "sources":row["sources"],"fields":cat.FIELDS,"activity":cat.TYPES.get(row["category"]),
            "effective":{k:private_patch(k,v) for k,v in parts.items()},
            "changes":[{k:x[k] for k in ("seq","kind","active")} for x in reversed(log)],
            "history":history["items"],"historyTotal":history["total"]}


def queue(folder,params,filters,match):
    with transaction(folder) as db:
        raws=source_rows(db)
        tasks={(r["batch"],r["record"]):dict(r) for r in db.execute("SELECT * FROM review_tasks")}
        revisions={}
        if raws:
            for r in db.execute("SELECT batch,record,kind,payload FROM changes WHERE active=1 ORDER BY seq"):
                revisions.setdefault((r["batch"],r["record"]),{})[r["kind"]]=json.loads(r["payload"])
    today=date.today()
    end=(today+timedelta(days=7)).isoformat()
    result=[]
    batches=sorted({r["batch"] for r in raws.values()})
    selected=params["batch"]
    stats=Counter(pending=0,returned=0,expiring=0,paused=0)
    rows=[]
    for key,raw in raws.items():
        if selected and raw["batch"]!=selected:
            continue
        route=raw["kind"] in cat.GROUPS["routes"]
        if (params["section"]=="routes")!=route:
            continue
        pair=raw["batch"],key
        parts=revisions.get(pair,{})
        row=public(raw,parts)
        if filters["sport"] and row["sport"]!=filters["sport"]:
            continue
        rows.append((row,tasks.get(pair,{}),parts))
    names=Counter(r["name"].casefold() for r,_,_ in rows)
    coords=Counter(dump(r["center"]) for r,_,_ in rows if r["center"])
    for row,t,parts in rows:
        state,expiry=state_of({"state":t.get("state","pending")},parts)
        soon=bool(expiry and today.isoformat()<=expiry<=end)
        pending=state in ("pending","submitted","expired")
        stats.update(pending=int(pending),returned=int(state=="returned"),paused=int(state=="paused"),expiring=int(soon))
        if not match(row,filters):
            continue
        if params["state"] and not ({"expiring":soon,"pending":pending}.get(params["state"],params["state"]==state)):
            continue
        if params["coordinate"] and row["coordinateStatus"]!=params["coordinate"]:
            continue
        if params["track"] and row["trackKind"]!=params["track"]:
            continue
        if params["planning"] and row["plannerEligible"]!=(params["planning"]=="yes"):
            continue
        if params["reviewer"] and params["reviewer"] not in t.get("assignee","")[-8:]:
            continue
        updated=t.get("updated","")
        if params["since"] and updated[:10]<params["since"]:
            continue
        warnings=list(row["flags"])
        if names[row["name"].casefold()]>1:
            warnings.append("同名疑似重复")
        if row["center"] and coords[dump(row["center"])]>1:
            warnings.append("重合点位")
        if parts.get("review",{}).get("conflict"):
            warnings.append("来源冲突")
        priority=0 if soon or state=="expired" or {"来源冲突","checkHemisphere"}.intersection(warnings) else (1 if warnings else 2)
        result.append({**cat.listing(row),"state":state,"expiresAt":expiry,"updated":updated,
            "assignee":t.get("assignee","")[-8:],"warnings":warnings,"priority":priority,
            "waiting":updated or row["sources"][0].get("collectedAt","")})
    result.sort(key=lambda r:(r["priority"],r["waiting"],r["id"]))
    start=(params["page"]-1)*params["limit"]
    return {"total":len(result),"scopeTotal":len(rows),"stats":stats,"batches":batches,
            "sports":cat.SPORTS,"examples":sum(1 for _ in cat.demos()),"items":result[start:start+params["limit"]]}
