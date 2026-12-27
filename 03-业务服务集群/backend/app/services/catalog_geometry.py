"""本地授权线路导入与几何校验。只统计段内距离，保留成员方向和时间戳。"""
import json
import math
from datetime import datetime
from xml.etree import ElementTree as ET


def valid(p):
    return isinstance(p,dict) and all(type(p.get(k)) in (float,int) and abs(p[k])<=m
        for k,m in (("lon",180),("lat",90))) and (p["lat"],p["lon"])!=(0,0)


def km(a,b):
    u,v=map(math.radians,(a["lat"],b["lat"]))
    h=math.sin((u-v)/2)**2+math.cos(u)*math.cos(v)*math.sin(math.radians(a["lon"]-b["lon"])/2)**2
    return 12742*math.asin(min(1,math.sqrt(h)))


def parse(path):
    data=path.read_text(encoding="utf-8-sig")
    return parse_text(data,path.suffix.lower())


def parse_text(data,suffix):
    """网页只传入文本和格式，不接受本机路径。"""
    if suffix in (".json",".geojson"):
        doc=json.loads(data)
        features=doc.get("features",[doc])
        segments=[]
        for feature in features:
            geom=feature.get("geometry",feature)
            if geom["type"] not in ("LineString","MultiLineString"):
                raise ValueError("仅接受线几何")
            coords=geom["coordinates"]
            for line in ([coords] if geom["type"]=="LineString" else coords):
                segments.append([dict(lon=p[0],lat=p[1]) for p in line])
        return segments
    if "<!DOCTYPE" in data.upper():
        raise ValueError("不接受外部实体")
    root=ET.fromstring(data)
    if root.tag.endswith("gpx"):
        return [[dict(lat=float(p.get("lat")),lon=float(p.get("lon")),time=p.findtext("{*}time"))
                 for p in seg if p.tag.endswith(("trkpt","rtept"))]
                for seg in root.iter() if seg.tag.endswith(("trkseg","rte"))]
    return [[dict(lon=float(p.split(",")[0]),lat=float(p.split(",")[1])) for p in node.text.split()]
            for node in root.findall(".//{*}LineString/{*}coordinates")]


def simplify(points):
    # 迭代 Douglas–Peucker，约五米容差；保留每段首尾，不连接不同成员。
    keep={0,len(points)-1}
    stack=[(0,len(points)-1)]
    while stack:
        i,j=stack.pop()
        a,b=points[i],points[j]
        dx,dy=b["lon"]-a["lon"],b["lat"]-a["lat"]
        best,idx=0.00004,None
        for k in range(i+1,j):
            x,y=points[k]["lon"]-a["lon"],points[k]["lat"]-a["lat"]
            t=max(0,min(1,(x*dx+y*dy)/(dx*dx+dy*dy or 1)))
            dist=math.hypot(x-t*dx,y-t*dy)
            if dist>best:
                best,idx=dist,k
        if idx is not None:
            keep.add(idx)
            stack.extend([(i,idx),(idx,j)])
    return [{k:points[i][k] for k in ("lat","lon")} for i in sorted(keep)]


def inspect_lines(lines,row,meta):
    if not lines or row["kind"] not in ("route","itinerary"):
        raise ValueError("非路线或无几何")
    total=0
    gaps=[]
    for i,seg in enumerate(lines):
        if len(seg)<2 or not all(map(valid,seg)):
            raise ValueError("坐标缺失、越界或残段")
        if i:
            gaps.append(round(km(lines[i-1][-1],seg[0]),3))
        for a,b in zip(seg,seg[1:]):
            dist=km(a,b)
            if dist==0 or dist>({"徒步":2,"爬山":2,"骑行":5,"自驾":15,"攀岩":2}[row["category"]]):
                raise ValueError("相邻点重复或段内异常跳跃")
            if a.get("time") and b.get("time"):
                secs=(datetime.fromisoformat(b["time"].replace("Z","+00:00"))-datetime.fromisoformat(a["time"].replace("Z","+00:00"))).total_seconds()
                if secs<=0 or dist*3600/secs>{"徒步":25,"爬山":25,"骑行":100,"自驾":180,"攀岩":25}[row["category"]]:
                    raise ValueError("时间倒序或异常速度")
            total+=dist
    # 偏差阈值只决定是否转人工，不作为安全评级。
    length=row.get("distanceKm") or meta.get("expectedKm")
    if not length or abs(total-length)>max(.05,length*.1):
        raise ValueError(f"长度待核实：段内 {total:.2f} km，来源 {length}")
    for k,point in [("start",lines[0][0]),("end",lines[-1][-1])]:
        if k in meta and (not valid(meta[k]) or km(meta[k],point)>.3):
            raise ValueError("首尾位置偏差超过 300 米")
    return {**meta,"original":lines,"segments":[simplify(s) for s in lines],"distanceMeasured":round(total,3),
            "gapKm":gaps,"endpointsChecked":"start" in meta and "end" in meta}
