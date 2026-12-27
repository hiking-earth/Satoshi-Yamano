"""统一检索与视口点位。独立于原路线契约，不向客户端返回原始轨迹或原始采集表。"""
import math
from collections import Counter
from fastapi import Depends
from fastapi import APIRouter, Request, Query
from ..deps import get_settings
from ..errors import ApiError
from ..services import catalog as service

router=APIRouter(prefix="/api/catalog",tags=["catalog"])


def filters(q:str="", group:str="", kind:str="", capability:str="", sport:str="", source:str="",
            mapInfo:str="", status:str="", region:str="", difficulty:str="", hours:str="", distance:str="", entryType:str=""):
    values = locals().copy()
    for key, allowed in {
        "group": service.GROUPS, "kind": service.ROLES, "sport":service.SPORTS,
        "source":("demo","collected"), "capability":("track","point","pending","plan"),
        "mapInfo":("track","point","demo","mappedGeometry","gpsRecorded"),
        "status":("pending","plan"), "hours":("short","medium","long"),
        "distance":("short","medium","long"), "entryType":("shore","boat","both")
    }.items():
        if values[key] and values[key] not in allowed:
            raise ApiError(400, "INVALID_"+key.upper(), f"不支持的筛选参数 {key}，可用值为 {', '.join(allowed)}")
    return values


def in_range(number, band, lower, upper):
    # 缺少指标时不参与任何分段，避免把缺失值归入短途。
    if not band:
        return True
    return number is not None and band == ("short" if number<lower else "medium" if number<upper else "long")


def matches(row, f):
    if f["group"] and row["kind"] not in service.GROUPS[f["group"]]:
        return False
    if any(f[k] and row.get(k)!=f[k] for k in ("kind","difficulty","region")):
        return False
    # 岸潜和船潜分别包含双方式潜点；单独筛选 both 只显示兼有两种方式的记录。
    if f["entryType"] and (row["kind"]!="diveSite" or row.get("entryType") not in (f["entryType"],"both")):
        return False
    if f["source"] and row["sourceType"]!=f["source"]:
        return False
    track = row["trackKind"]
    flags = {"track":track!="none", "point":row["mapEligible"] and track=="none",
             "pending":row["status"]=="待核实", "plan":row["plannerEligible"]}
    if any(f[k] and not flags.get(f[k], track==f[k]) for k in ("capability","mapInfo","status")):
        return False
    return (in_range(row.get("durationHours"),f["hours"],3,6)
            and in_range(row.get("distanceKm"),f["distance"],10,30)
            and service.match(row,f["q"].strip()))


def select(request, f):
    all_rows = service.directory(get_settings(request).data_dir)
    candidates = [r for r in all_rows if matches(r,f)]
    selected = [r for r in candidates if not f["sport"] or r["sport"]==f["sport"]]
    return all_rows, candidates, selected


@router.get("")
def search(request:Request, f:dict=Depends(filters),
           page:int=Query(1,ge=1), limit:int=Query(20,ge=1,le=100)):
    all_rows, candidates, rows = select(request,f)
    # 对项目计数只排除项目本身。类型兼容性独立于搜索结果，空结果也能切换。
    counts = Counter(r["sport"] for r in candidates)
    sports = [{"sport":code,"label":label,"count":counts[code],
               "kinds":sorted({r["kind"] for r in all_rows if r["sport"]==code})}
              for code,label in service.SPORTS.items()]
    scope = [r for r in all_rows if (not f["sport"] or r["sport"]==f["sport"])
             and (not f["kind"] or r["kind"]==f["kind"])
             and (not f["source"] or r["sourceType"]==f["source"])]
    options = {k:sorted({r[k] for r in scope if r.get(k)}) for k in ("region","difficulty")}
    options.update(hours=any(r.get("durationHours") is not None for r in scope),
                   distance=any(r.get("distanceKm") is not None for r in scope))
    return {"total":len(rows),"page":page,"limit":limit,"sports":[s for s in sports if s["kinds"]],
            "mapTotal":sum(r["mapEligible"] for r in rows),"options":options,
            "items":[service.listing(r) for r in rows[(page-1)*limit:page*limit]]}


@router.get("/points")
def points(request:Request,west:float=Query(-180,ge=-180,le=180),east:float=Query(180,ge=-180,le=180),
           south:float=Query(-90,ge=-90,le=90),north:float=Query(90,ge=-90,le=90),
           zoom:int=Query(3,ge=0,le=20),f:dict=Depends(filters)):
    # 同格选择实际点作为锚，不为区分同坐标记录增加偏移。支持跨日界线视窗。
    buckets={}
    step=45/2**zoom
    _, _, rows = select(request,f)
    for item in rows:
        if not item["mapEligible"]:
            continue
        x,y=item["center"]["lon"],item["center"]["lat"]
        if not south<=y<=north or not (west<=x<=east if west<=east else x>=west or x<=east):
            continue
        key=(math.floor(x/step),math.floor(y/step))
        bucket=buckets.setdefault(key,dict(lon=x,lat=y,members=[]))
        bucket["members"].append({k:item[k] for k in ("id","name","region")})
    return {"matched":len(rows),"mapTotal":sum(r["mapEligible"] for r in rows),"items":list(buckets.values()),"total":sum(len(b["members"]) for b in buckets.values())}


@router.get("/{record_id}")
def detail(record_id:str,request:Request):
    for item in service.directory(get_settings(request).data_dir):
        if item["id"]==record_id:
            return {"item":item}
    raise ApiError(404,"CATALOG_NOT_FOUND","目录中无此记录")
