"""天气窗口服务（weather.py）

职责：通过 httpx 异步客户端请求 Open-Meteo 公开预报接口，返回未来 7 天窗口、
目标日预报与阈值风险提示；带 10 分钟内存缓存；失败/超时明确降级为 unavailable。
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

import httpx

CACHE_TTL = 600
_cache: dict[str, tuple[float, dict[str, Any]]] = {}

WEATHER_TEXT = {
    0: "晴", 1: "少云", 2: "多云", 3: "阴", 45: "雾", 48: "雾凇",
    51: "小毛毛雨", 53: "毛毛雨", 55: "强毛毛雨", 61: "小雨", 63: "中雨", 65: "大雨",
    71: "小雪", 73: "中雪", 75: "大雪", 80: "阵雨", 81: "中等阵雨", 82: "强阵雨",
    95: "雷暴", 96: "雷暴伴冰雹", 99: "强雷暴伴冰雹",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def evaluate_day_risk(day: dict[str, Any]) -> list[str]:
    warnings: list[str] = []
    if day["weatherCode"] >= 95:
        warnings.append("雷暴天气：避免山脊、裸露高地与水上活动")
    if day["precipitationMm"] >= 20:
        warnings.append("强降水：注意山洪、落石与湿滑，必要时改线或取消")
    if day["windMaxKmh"] >= 38:
        warnings.append("大风：山脊与高处风险高，注意保暖与行进稳定")
    if day["tempMaxC"] >= 35:
        warnings.append("高温：减少正午活动，备足饮水与防暑")
    if day["tempMinC"] <= -5:
        warnings.append("严寒：注意分层保暖与防冻伤")
    return warnings


def _select_target_day(data: dict[str, Any], date: str) -> dict[str, Any]:
    days = data["days"]
    target = next((day for day in days if day["date"] == date), None) if date else None
    window = days[:3]
    if target:
        warnings = list(target["risks"])
    else:
        warnings = []
        for day in window:
            warnings.extend(f"{day['date']}：{risk}" for risk in day["risks"])
    return {
        **data,
        "targetDate": date or None,
        "target": target,
        "window": window,
        "warnings": list(dict.fromkeys(warnings))[:6],
        "note": (f"出发日期 {date} 不在未来 7 天预报窗口内，临近出发时请重新查看天气。" if date and not target else "天气为模型预报，存在不确定性；出行前请复核官方预警。"),
    }


async def fetch_weather_window(lat: Any, lon: Any, date: str = "", offline: bool = False) -> dict[str, Any]:
    if offline:
        return {"available": False, "source": "Open-Meteo", "reason": "离线测试模式", "fetchedAt": _now_iso(), "uncertainty": "测试环境未请求天气接口。"}
    try:
        lat_f, lon_f = float(lat), float(lon)
    except (TypeError, ValueError):
        return {"available": False, "source": "Open-Meteo", "reason": "缺少有效坐标", "uncertainty": "无法获取天气，请以当地气象部门信息为准"}
    if not (-90 <= lat_f <= 90 and -180 <= lon_f <= 180):
        return {"available": False, "source": "Open-Meteo", "reason": "坐标超出范围", "uncertainty": "无法获取天气，请以当地气象部门信息为准"}
    key = f"{lat_f:.2f},{lon_f:.2f}"
    now = time.time()
    cached = _cache.get(key)
    if cached and now - cached[0] < CACHE_TTL:
        return _select_target_day(cached[1], date)

    params = {
        "latitude": lat_f,
        "longitude": lon_f,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
        "timezone": "auto",
        "forecast_days": 7,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(4.5), headers={"User-Agent": "Shanyezhitu/0.2"}) as client:
            response = await client.get("https://api.open-meteo.com/v1/forecast", params=params)
        if response.status_code != 200:
            raise httpx.HTTPStatusError(f"HTTP {response.status_code}", request=response.request, response=response)
        payload = response.json()
        daily = payload.get("daily") or {}
        times = daily.get("time") or []
        days = []
        for index, day in enumerate(times):
            code = int((daily.get("weather_code") or [0] * len(times))[index] or 0)
            item = {
                "date": day,
                "weatherCode": code,
                "weather": WEATHER_TEXT.get(code, "未知天气"),
                "tempMaxC": round(float((daily.get("temperature_2m_max") or [0] * len(times))[index] or 0), 1),
                "tempMinC": round(float((daily.get("temperature_2m_min") or [0] * len(times))[index] or 0), 1),
                "precipitationMm": round(float((daily.get("precipitation_sum") or [0] * len(times))[index] or 0), 1),
                "windMaxKmh": round(float((daily.get("wind_speed_10m_max") or [0] * len(times))[index] or 0), 1),
            }
            item["risks"] = evaluate_day_risk(item)
            days.append(item)
        if not days:
            raise ValueError("empty daily forecast")
        data = {"available": True, "source": "Open-Meteo", "fetchedAt": _now_iso(), "days": days}
        _cache[key] = (now, data)
        return _select_target_day(data, date)
    except Exception as error:  # noqa: BLE001 网络/解析失败统一降级
        reason = "天气接口超时" if isinstance(error, (httpx.TimeoutException, TimeoutError)) else str(error)[:120]
        return {
            "available": False,
            "source": "Open-Meteo",
            "reason": reason,
            "fetchedAt": _now_iso(),
            "uncertainty": "天气数据暂不可用或已过期；请以当地气象部门与现场信息为准。",
        }
