"""统一业务异常（errors.py）

职责：定义 ApiError，供服务层抛出并由 FastAPI 异常处理器转换为
{ "error": { "code": "...", "message": "..." } } 结构的 JSON 响应。
"""
from __future__ import annotations


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, extra: dict | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.extra = extra or {}

    def payload(self) -> dict:
        body = {"error": {"code": self.code, "message": self.message}}
        if self.extra:
            body["error"].update(self.extra)
        return body
