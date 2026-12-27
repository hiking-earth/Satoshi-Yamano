"""本机 20261227 批次校验及潜点替换。保留非潜水资料、原始只读来源和历史审核记录。"""
import hashlib
import json
import sqlite3
import zipfile
from collections import Counter
from contextlib import closing
from pathlib import Path

from .catalog import BATCH, UPDATE, SOURCE, database, snapshot
from .catalog_geometry import valid

DIGEST_27 = "066617bef70f708e9965a57f6efabaafece06441851f3c631967917c2baed95e"


def read_package(archive: Path):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST_27:
        raise ValueError("20261227 数据包指纹不符")
    with zipfile.ZipFile(archive) as z:
        manifest = json.loads(z.read("manifest.json"))
        if manifest["batch"] != UPDATE or manifest["baseline"] != BATCH or z.testzip():
            raise ValueError("批次或压缩包校验失败")
        for name, digest in manifest["sha256"].items():
            if hashlib.sha256(z.read(name)).hexdigest() != digest:
                raise ValueError("文件校验失败 "+name)
        stats = json.loads(z.read("review.json"))["stats"]
        incremental = {r["id"] for r in json.loads(z.read("incremental_new.json"))["routes"]}
        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(z.read("route_catalog.sqlite"))
            db.execute("PRAGMA query_only=ON")
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("目录库损坏")
            rows = {key:json.loads(raw) for key,raw in db.execute("SELECT id,payload FROM app_catalog")}
            links = set(db.execute("SELECT recordId,catalogId FROM source_records"))
    if (len(rows)!=1138 or len(links)!=1164 or len(incremental)!=964 or stats!=manifest["stats"]
            or Counter(r["kind"] for r in rows.values())!=stats["byKind"]
            or Counter(f for r in rows.values() for f in r["flags"])!=stats["flagsApp"]
            or sum(r["mapEligible"] for r in rows.values())!=897):
        raise ValueError("资料数量或质量标记不符")
    for key,row in rows.items():
        if (key!=row["id"] or not key.startswith("ext-") or row["plannerEligible"] or row["track"]
                or (row["mapEligible"] and not valid(row["center"]))
                or not row["sources"] or any((s["recordId"],key) not in links for s in row["sources"])):
            raise ValueError("资料来源、位置或能力异常 "+key)
    return rows, incremental, stats


def replace_diving(folder: Path, archive: Path):
    incoming, incremental, stats = read_package(archive)
    original = snapshot(SOURCE)
    if incoming.keys()-original.keys()!=incremental or len(original)!=811:
        raise ValueError("增量与原始批次不匹配")
    old_sites = {k for k,r in original.items() if r["kind"]=="diveSite"}
    sites = {k for k,r in incoming.items() if r["kind"]=="diveSite"}
    # 26 个复用 ID 必须取新整行，不能将旧坐标、审核、来源拼接到新版。
    retained = original.keys()-old_sites
    if len(old_sites)!=663 or len(sites)!=127 or len(sites & old_sites)!=26 or sites & retained:
        raise ValueError("潜点集合异常")
    added = incremental | sites
    if not database(folder).exists():
        raise ValueError("请先导入 20261226 基础库")
    with closing(sqlite3.connect(database(folder))) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM batches WHERE id=? AND enabled=1",(BATCH,)).fetchone():
            raise ValueError("基础批次未启用")
        db.execute("""CREATE TABLE IF NOT EXISTS active_catalog(
            id TEXT PRIMARY KEY, batch TEXT NOT NULL, payload TEXT NOT NULL)""")
        # 在同一事务中重建工作目录，删除失效记录。只读历史快照不作为新目录的查询兜底。
        db.execute("DELETE FROM active_catalog")
        for batch, ids, source in [(BATCH,retained,original),(UPDATE,added,incoming)]:
            db.executemany("INSERT INTO active_catalog VALUES(?,?,?)",
                           ((k,batch,json.dumps(source[k],ensure_ascii=False,allow_nan=False)) for k in sorted(ids)))
        if db.execute("SELECT COUNT(*) FROM active_catalog").fetchone()[0]!=1138:
            raise ValueError("批次合并异常")
        db.execute("""INSERT INTO batches(id,digest,stats,enabled) VALUES(?,?,?,1)
                      ON CONFLICT(id) DO UPDATE SET enabled=1,digest=excluded.digest,stats=excluded.stats""",
                   (UPDATE,DIGEST_27,json.dumps(stats,ensure_ascii=False)))
    return dict(retained=len(retained),addedNonDive=len(incremental-sites),
                retired=len(old_sites-sites),replaced=len(old_sites & sites),addedDive=len(sites-old_sites),
                diveSites=len(sites),records=len(retained)+len(added))
