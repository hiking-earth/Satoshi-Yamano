"""DeepSeek Harness Python SDK 官方源码适配副本（__init__.py）

来源：https://github.com/deepseek-ai/deepseek-harness（python/sdk，提交 9e7a0955，MIT License）。
适配说明：随山野智途后端 vendoring，避免依赖未发布到 PyPI 的运行时 wheel；
由后端通过 dsh_bin 指向自带 dsh CLI 运行（见 services/dsh_runtime.py）。
本地修改：client.start() 仅向 DSH 子进程传递最小安全环境变量，避免泄露 SMTP/JWT 等后端密钥；
其余协议与 API 保持与官方实现一致。
"""
from .api import DeepSeekHarness, DeepSeekHarnessConfig, RunResult, Session
from .client import HarnessClient, HarnessConfig, UserQuestionHandler
from .errors import SdkProtocolError
from .models import (
    ApprovalRequestParams, ApprovalRequestResult, IncomingRequest, InitializeResponse,
    JsonObject, Notification, ResumeSessionOptions, ServerInfo, UserQuestionAnswer, UserQuestionAnswerItem, UserQuestionRequest,
)

__all__ = [
    "DeepSeekHarness",
    "DeepSeekHarnessConfig",
    "Session",
    "RunResult",
    "ResumeSessionOptions",
    "HarnessClient",
    "HarnessConfig",
    "UserQuestionHandler",
    "UserQuestionRequest",
    "UserQuestionAnswer",
    "UserQuestionAnswerItem",
    "SdkProtocolError",
    "ApprovalRequestParams",
    "ApprovalRequestResult",
    "IncomingRequest",
    "InitializeResponse",
    "JsonObject",
    "Notification",
    "ServerInfo",
]
