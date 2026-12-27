"""FastAPI 应用入口（main.py）

职责：组装安全响应头中间件、CORS、统一异常格式、全部 /api 路由与 uni-app H5 静态产物托管。
启动：uvicorn app.main:app --host 0.0.0.0 --port 3000（在 03-业务服务集群/backend 目录或 Docker 中）。
"""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import APP_NAME, Settings, get_settings
from .errors import ApiError
from .routers import route_review, catalog, account, agent, forum, gear, insole, routes, system, trips, weather
from .services.store import Store

logger = logging.getLogger("shanyezhitu")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title="山野智途 API",
        version=settings.version.lstrip("v"),
        description="AI 路线规划与装备匹配平台 MVP（FastAPI + Agent + 多端账号）",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.settings = settings
    app.state.store = Store(settings.data_dir)
    route_review.service.migrate(settings.data_dir)

    allow_origins = settings.cors_origins or ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials="*" not in allow_origins,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-Id"],
    )

    @app.middleware("http")
    async def security_and_request_id(request: Request, call_next):
        import uuid

        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
        response = await call_next(request)
        for key, value in SECURITY_HEADERS.items():
            response.headers.setdefault(key, value)
        if request.url.path.startswith(("/api/admin/","/api/catalog","/api/routes","/api/plan","/api/agent")):
            response.headers["Cache-Control"]="private, no-store"
        response.headers["X-Request-Id"] = request_id
        if request.url.scheme == "https":
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        csp = (
            "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; "
            "connect-src 'self' https://api.open-meteo.com; worker-src 'self' blob:; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        )
        response.headers.setdefault("Content-Security-Policy", csp)
        return response

    @app.exception_handler(ApiError)
    async def api_error_handler(_: Request, exc: ApiError):
        return JSONResponse(status_code=exc.status, content=exc.payload())

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError):
        first = (exc.errors() or [{}])[0]
        field = ".".join(str(part) for part in first.get("loc", [])[1:]) or "请求体"
        message = f"参数无效（{field}）：{first.get('msg', '格式错误')}"
        return JSONResponse(status_code=400, content={"error": {"code": "INVALID_REQUEST", "message": message}})

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(_: Request, exc: StarletteHTTPException):
        if exc.status_code == 404:
            return JSONResponse(status_code=404, content={"error": {"code": "NOT_FOUND", "message": "资源不存在"}})
        if exc.status_code == 405:
            return JSONResponse(status_code=405, content={"error": {"code": "METHOD_NOT_ALLOWED", "message": "接口方法不支持"}})
        return JSONResponse(status_code=exc.status_code, content={"error": {"code": "HTTP_ERROR", "message": str(exc.detail)}})

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_: Request, exc: Exception):
        logger.exception("未处理的异常：%s", type(exc).__name__)
        return JSONResponse(status_code=500, content={"error": {"code": "INTERNAL_ERROR", "message": "服务内部错误"}})

    for router in (route_review.router, catalog.router, system.router, routes.router, weather.router, gear.router, trips.router, insole.router, account.router, agent.router, forum.router):
        app.include_router(router)

    web_dist = Path(settings.web_dist)
    if (web_dist / "index.html").exists():
        app.mount("/", StaticFiles(directory=str(web_dist), html=True), name="uni-h5")
    else:
        @app.get("/", include_in_schema=False)
        def root_info():
            return {
                "name": APP_NAME,
                "version": settings.version,
                "message": "后端 FastAPI 已启动；前端 H5 尚未构建（npm run build:web），或使用 uni-app 开发服务器。",
                "docs": "/api/docs",
            }

    logger.info("%s %s (%s) 启动完成；数据目录=%s；静态目录=%s", APP_NAME, settings.version, settings.stage, settings.data_dir, settings.web_dist)
    return app


app = create_app()
