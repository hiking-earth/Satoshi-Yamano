"""仅向 Overpass 提交公开路线名和运动类别，按组缓存，保留对象版本供离线审核。"""
import json
import time
import hashlib
import httpx




def fetch(names, kind, folder):
    # 名称只是候选条件，不自动授予审核资格或拼接成员。
    query = '[out:json][timeout:40];relation["route"~"^('+kind+')$"]["name"~"^('+'|'.join(names)+')$"](27,101,42,123);out meta geom;'
    path = folder / (hashlib.sha256(query.encode()).hexdigest()+'.json')
    if path.exists():
        return json.loads(path.read_text(encoding='utf8'))
    for attempt in range(2):
        time.sleep(4)
        try:
            response = httpx.get("https://overpass-api.de/api/interpreter", params={"data":query},
                                 headers={"User-Agent":"ShanyeRouteReview/0.1"}, timeout=55)
            response.raise_for_status()
            data=response.json()
            if data.get("remark"):
                raise ValueError(data["remark"])
            path.write_text(response.text, encoding="utf8")
            return data
        except (httpx.HTTPError, ValueError) as exc:
            print(type(exc).__name__,str(exc)[:120],flush=True)
            if isinstance(exc,httpx.HTTPStatusError) and response.status_code in (403,429):
                break
    return None
