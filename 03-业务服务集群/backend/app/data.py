"""种子路线数据加载（data.py）

职责：读取 app/data/seed_routes.json（11 条示例路线，覆盖七类户外运动）并提供运动类型枚举。
说明：示例档案仅用于 MVP 演示与规则回归，真实出行前须以官方公告复核。
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent / "data" / "seed_routes.json"


@lru_cache(maxsize=1)
def load_seed() -> dict:
    with DATA_FILE.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data.get("routes"), list) or not data["routes"]:
        raise RuntimeError("seed_routes.json 缺少路线数据")
    return data


def get_routes() -> list[dict]:
    return load_seed()["routes"]


def get_activities() -> list[str]:
    return list(load_seed().get("activities", []))


def get_route(route_id: str) -> dict | None:
    return next((route for route in get_routes() if route.get("id") == route_id), None)
