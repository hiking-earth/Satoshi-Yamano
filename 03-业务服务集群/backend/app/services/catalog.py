"""只读目录与独立审核流水。规划资格每次按证据计算，任何客户端标志都不能授权。"""
import json
import math
import re
import sqlite3
from contextlib import closing
from datetime import date
from functools import lru_cache
from pathlib import Path

from ..config import ROOT
from ..data import get_routes

BATCH = "20261226"
UPDATE = "20261227"
SOURCE = ROOT / "06-存储层" / "catalog" / BATCH / "route_catalog.sqlite"
ROLES = {"peak":"山峰", "crag":"岩场", "diveSite":"潜点", "route":"路线中心", "itinerary":"行程参考点"}
GROUPS = {"routes":{"route","itinerary"}, "land":{"peak","crag"}, "dive":{"diveSite"}}
FIELDS = {"distanceKm":"里程", "durationHours":"活动时长", "ascentM":"爬升", "difficulty":"难度",
          "bestSeasons":"季节", "riskLevel":"风险等级", "signal":"通信", "permit":"开放与限制",
          "supplies":"补给", "exits":"下撤", "rescue":"应急联系", "riskPoints":"风险点",
          "gearNeeds":"装备", "surface":"路况", "packStyle":"负重", "summary":"路线说明"}
TYPES = {"徒步":"徒步登山", "爬山":"徒步登山", "骑行":"骑行", "自驾":"自驾"}


def database(folder: Path):
    return folder / "catalog-review.sqlite"


@lru_cache(maxsize=1)
def snapshot(source):
    with closing(sqlite3.connect(source.as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
        return {key:json.loads(payload) for key,payload in db.execute("SELECT id,payload FROM app_catalog ORDER BY id")}


def approved_fields(fields, category):
    # 仅审核提交的字段可参与规则。来源估时、山峰海拔及活动天数均不能隐式转成核验值。
    bad = []
    for key, label in FIELDS.items():
        v = fields.get(key)
        valid = isinstance(v,str) and bool(v.strip())
        if key in ("distanceKm","durationHours","ascentM"):
            valid = type(v) in (float,int) and math.isfinite(v) and v>0
            if key=="ascentM":
                valid = (type(v) in (int,float) and 0<=v<100000)
        elif key in ("bestSeasons","supplies","exits","riskPoints","gearNeeds"):
            valid = isinstance(v,list) and bool(v) and all(isinstance(t,str) and t.strip() for t in v)
            if valid and key=="bestSeasons":
                valid = set(v)<=set("春夏秋冬")
        elif key=="rescue":
            valid = isinstance(v,dict) and all(isinstance(v.get(k),str) and v[k].strip() for k in ("name","phone"))
        elif key=="signal":
            valid = v in ("良好","一般","较差","弱","无信号","差")
        elif key=="riskLevel":
            valid = v in ("低","中","高")
        elif key=="difficulty":
            valid = v in ("新手","进阶","挑战")
        if not valid:
            bad.append(label)
    if "里程" not in bad and "活动时长" not in bad:
        speed=fields["distanceKm"]/fields["durationHours"]
        if speed > {"骑行":80,"自驾":140}.get(category,15) or speed < 0.1:
            bad.append("里程与时长不符")
    return bad


def evaluate(raw, patches, day):
    item = {k:v for k,v in raw.items() if k not in ("details","gearNeeds","riskPoints","track")}
    details=raw["details"]
    item["alias"]=details.get("originalName")
    # 仅投影当前批次有依据的摘要字段，不能从已下线的旧潜点读取同名信息。
    keys=("altitudeM","difficulty","depthMinM","depthMaxM","entryType","location")
    if raw["kind"]=="diveSite":
        keys+=("visibilityMinM","visibilityMaxM","waterTempMinC","waterTempMaxC","current","bestMonths","marineLife")
    for key in keys:
        if item.get(key) is None and details.get(key) not in (None,"","unknown","未知"):
            item[key]=details[key]
    item["coordinateRole"] = ROLES[raw["kind"]]
    item["coordinateStatus"] = "reference" if raw["mapEligible"] else "unavailable"
    item["center"] = raw["center"] if raw["mapEligible"] else None
    item.update(trackKind="none", riskStatus="unknown", reviewedAt=None, segments=[], evidence={})
    reasons=[]
    # 过期修订不能继续作为核验凭据。风险适用出发日，历史证据仍可在审查页查阅。
    today=max(date.today().isoformat(),day or "")
    patches=dict(patches)
    for part in ("basic","position","geometry"):
        if patches.get(part,{}).get("expiresAt","9999-12-31")<today:
            patches.pop(part)
            reasons.append({"basic":"基本资料","position":"位置","geometry":"轨迹"}[part]+"审核已过期")
    if "basic" in patches:
        patch=patches["basic"]
        item.update({k:patch[k] for k in ("name","alias","region") if k in patch})
        item["evidence"]["basic"]=patch
    if patches.get("hold",{}).get("paused"):
        reasons.append("已暂停规划，等待管理员复核")
    if "position" in patches:
        point = patches["position"]
        item.update(center=point["center"], coordinateStatus="verified", coordinateRole=point["role"])
        item["evidence"]["position"]=point
    if "geometry" in patches:
        line=patches["geometry"]
        item.update(trackKind=line["trackKind"], segments=line["segments"])
        item["evidence"]["geometry"]={k:v for k,v in line.items() if k not in ("segments","original")}
    item["mapEligible"]=item["center"] is not None
    if not item["mapEligible"]:
        reasons.append("原坐标半球冲突" if "checkHemisphere" in raw["flags"] else "缺少可靠坐标")
    if "zeroDuration" in raw["flags"] and "review" not in patches:
        reasons.append("来源时长为零，须复核")
    if raw["kind"] not in GROUPS["routes"]:
        reasons.append("仅作地点资料，暂无专项活动规划规则")
    else:
        review=patches.get("review",{})
        fields=review.get("fields",{})
        if item["coordinateStatus"]!="verified":
            reasons.append("位置尚未核验")
        if review:
            item["evidence"]["review"]={k:v for k,v in review.items() if k!="fields"}
            item["reviewedAt"]=review["checkedAt"]
            item["riskStatus"]=review["status"]
            if review["expiresAt"]<max(day,date.today().isoformat()):
                item["riskStatus"]="expired"
            if review["activity"]!=TYPES.get(raw["category"]) or review["activity"]!=raw["type"]:
                reasons.append("活动类型不一致")
            # 有禁行日期的资料必须先指定出行日；未知日期不进季节榜。
            restricted=review.get("closedDates",[])
            if restricted and (not day or day in restricted):
                reasons.append("存在日期限制，请核对禁行日并选择其他日期")
            if review.get("closed") is not False or review.get("conflict") is not False:
                reasons.append("存在禁行、限制或资料冲突")
            if review.get("center")!=item["center"]:
                reasons.append("位置已变更，需重新审核")
        if item["riskStatus"]!="reviewed":
            reasons.append("风险审核已过期" if item["riskStatus"]=="expired" else "风险未经审核")
        missing=approved_fields(fields,raw["category"])
        if missing:
            reasons.append("待核实："+"、".join(missing))
        if not reasons:
            item.update({k:fields[k] for k in FIELDS if k in fields})
            item.update(updatedAt=review["checkedAt"],durationEstimated=False,confidence=review.get("confidence","待确认"),
                        uncertainty=["出发前向官方复核天气、开放、预约与活动限制"],highlights=[],
                        source={"label":review["authority"],"url":review["url"],"checkedAt":review["checkedAt"]},
                        elevationProfile=[],track=item["segments"][0] if len(item["segments"])==1 else [])
    # 公共目录和 AI 只取得署名、日期与来源，永不返回经办人、内部意见、原始上传文件。
    for part,proof in item["evidence"].items():
        item["evidence"][part]={k:proof[k] for k in ("url","license","checkedAt","expiresAt","method","objectId","version","authority","originalCrs","role") if k in proof}
    item["reasons"]=reasons
    item["plannerEligible"]=not reasons
    item["status"]="已核验" if not reasons else "待核实" if raw["flags"] or not item["mapEligible"] else "已收录"
    return item


def active_rows(db, source=SOURCE):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='batches'").fetchone():
        return {}
    enabled={row[0] for row in db.execute("SELECT id FROM batches WHERE enabled=1")}
    if BATCH not in enabled:
        return {}
    if UPDATE in enabled:
        # 不依赖旧编号推断批次，复用 ID 的潜点只读取新快照。
        return {key:{**json.loads(payload),"batch":batch}
                for key,batch,payload in db.execute("SELECT id,batch,payload FROM active_catalog ORDER BY rowid")}
    return {key:{**row,"batch":BATCH} for key,row in snapshot(source).items()}


def records(folder, day="", source=SOURCE):
    path=database(folder)
    if not path.exists():
        return []
    updates={}
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("BEGIN")
        rows=active_rows(db,source)
        if not rows:
            return []
        for batch,key,kind,value in db.execute("SELECT batch,record,kind,payload FROM changes WHERE active=1 ORDER BY seq"):
            if key in rows and rows[key]["batch"]==batch:
                updates.setdefault(key,{})[kind]=json.loads(value)
    return [evaluate(row,updates.get(key,{}),day) for key,row in rows.items()]


SPORTS = {"hiking":"徒步", "mountaineering":"登山", "trailRunning":"越野跑", "cycling":"骑行",
          "driving":"自驾", "climbing":"攀岩", "skiing":"滑雪", "diving":"潜水", "surfing":"冲浪",
          "otherWater":"其他水上", "other":"其他"}
SPORT_NAMES = {**{v:k for k,v in SPORTS.items()}, "爬山":"mountaineering", "徒步登山":"hiking",
               "单车":"cycling", "自行车":"cycling", "驾车":"driving", "水上":"otherWater"}


def classify(row):
    # 水上仅是旧版大类，只有明确的项目或已核对的示例编号可以认作冲浪。
    meta = row.get("sport") or (row.get("details") or {}).get("sport")
    activity = row.get("category") or row.get("type") or row.get("activity")
    code = meta if meta in SPORTS else SPORT_NAMES.get(meta)
    if not code:
        if row.get("id") == "riyuewan-surf":
            code = "surfing"
        elif row.get("kind") == "diveSite":
            code = "diving"
        elif row.get("kind") == "crag":
            code = "climbing"
        elif row.get("kind") == "peak":
            code = "mountaineering"
        else:
            code = SPORT_NAMES.get(activity, "otherWater" if row.get("type")=="水上" else "other")
    return {"sport":code, "sportLabel":SPORTS[code]}


def project(row):
    row.update(classify(row))
    row["sourceType"] = "demo" if row.get("trackKind")=="demo" else "collected"
    return row


def directory(folder):
    rows = [*demos(), *records(folder)]
    from collections import Counter
    names = Counter(r["name"].casefold() for r in rows)
    for row in rows:
        project(row)
        row["duplicateName"] = names[row["name"].casefold()] > 1
    return rows


def demos():
    for r in get_routes():
        yield {**r,**classify(r),"kind":"route","category":r["type"],"status":"示例","mapEligible":True,
               "trackKind":"demo","plannerEligible":True,"riskStatus":"demo","reasons":[],
               "coordinateStatus":"demo","coordinateRole":"示例中心","sources":[r["source"]]}


def listing(row):
    keys="batch sport sportLabel sourceType altitudeM depthMinM depthMaxM entryType location ascentM difficulty duplicateName id name alias kind category type region center distanceKm durationHours durationEstimated durationDays trackKind plannerEligible mapEligible status riskStatus coordinateStatus coordinateRole reviewedAt reasons"
    return {**{k:row.get(k) for k in keys.split()},**classify(row)}


def match(row, q):
    if q in SPORT_NAMES and q!="水上":
        return row["sport"]==SPORT_NAMES[q]
    return any(q.casefold() in str(row.get(k) or "").casefold() for k in ("id","name","alias","region","category","sportLabel","location"))


def candidates(folder, raw):
    """显式目标按 ID 锁定；重名先选资料，不能回退示例。"""
    from .planner import normalize_brief
    day=normalize_brief(raw).get("date","")
    if day:
        try:
            day=date.fromisoformat(day).isoformat()
        except ValueError:
            return [],"请使用有效出行日期。",[]
    extra=records(folder,day)
    pool=list(get_routes())+extra
    text=raw.get("query","").strip()
    explicit=raw.get("routeId") or next(iter(re.findall(r"ext-[a-zA-Z0-9_-]+",text)),"")
    if explicit:
        hits=[r for r in pool if r["id"]==explicit]
    else:
        hits=[r for r in extra if any(name and len(name)>=2 and name.casefold() in text.casefold()
               for name in (r["name"],r.get("alias")))]
        if not hits and text and text not in ("徒步","登山","骑行","自驾","攀岩","爬山","水上","潜水","路线","徒步登山"):
            hits=[r for r in extra if text.casefold() in r["name"].casefold() or
                  any(word in text and word in r["name"] for word in ("虎跳峡","老偏岛","朱山","雨崩","库拉岗日"))]
    eligible=[r for r in pool if r.get("plannerEligible",True)]
    if not explicit and not hits:
        if any(w in text for w in ("潜水","潜点","岩场")):
            return [],"地点资料不提供潜水或岩场执行方案，请查询路线库。",[]
        if text and re.search(r"[「《].+?[」》]",text) and not any(r["name"] in text for r in get_routes()):
            return [],"未找到点名的路线，请核对名称或从路线库选择。",[]
        return eligible, "", []
    if not hits:
        return [], "未找到指定路线，请核对路线 ID。", []
    if len(hits)>1:
        return [], "匹配多条记录，请在路线库按地区或 ID 选择："+ "、".join(r["name"]+" "+r["id"] for r in hits[:5]), hits
    row=hits[0]
    if not row.get("plannerEligible",True):
        return [], row["name"]+"暂不可规划。"+"；".join(row["reasons"]),hits
    if raw.get("activity") not in (None,"","不限",row["type"]):
        return [],"指定路线与运动类型不一致，请调整运动类型。",hits
    return [row],"",hits


def make_plan(raw, selection):
    from .planner import build_plan
    pool,note,hits=selection
    args=dict(raw)
    if hits and pool:
        args.update(activity=pool[0]["type"],query=pool[0]["name"])
    plan=build_plan(args,pool)
    if note:
        plan["note"]=plan["summary"]["text"]=note
    if hits:
        plan["catalogMatches"]=[listing(r) for r in hits[:10]]
    return plan
