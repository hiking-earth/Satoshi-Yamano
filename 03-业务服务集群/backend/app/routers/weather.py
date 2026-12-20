"""天气接口（weather.py）：代理 Open-Meteo 并返回统一降级结构。"""
from __future__ import annotations

from fastapi import APIRouter, Request

from ..deps import get_settings
from ..errors import ApiError
from ..services.weather import fetch_weather_window

router = APIRouter(prefix="/api", tags=["weather"])


@router.get("/weather")
async def weather(lat: str | None = None, lon: str | None = None, date: str = "", request: Request = None):  # type: ignore[assignment]
    settings = get_settings(request)
    if not lat or not lon:
        raise ApiError(400, "INVALID_COORDS", "需要 lat 与 lon 参数")
    return await fetch_weather_window(lat, lon, date, offline=settings.weather_offline)
