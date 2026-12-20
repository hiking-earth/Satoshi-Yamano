"""DeepSeek Harness（DSH）Python SDK 适配层（dsh_runtime.py）

职责：把官方 DSH Python SDK（app/vendor/deepseek_harness）适配为山野智途的 LLM 摘要层：
- 以独立 DSH_HOME 与临时空工作区启动 `dsh --profile sdk-minimal`，附加 dsh_patch.yml 禁用全部工具，
  只允许模型基于我们规则工具的结果做中文摘要，不执行命令、不读写服务器文件；
- 通过环境变量注入 DEEPSEEK_API_KEY / DEEPSEEK_BASE_URL，不泄露后端其他密钥；
- 异步调用放在线程池中执行并设置超时与并发上限，失败由 agent.py 回退规则 Agent。
"""
from __future__ import annotations

import asyncio
import logging
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

from ..config import Settings

logger = logging.getLogger("shanyezhitu.dsh")

_VENDOR = Path(__file__).resolve().parents[1] / "vendor"
if str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

try:  # 官方 SDK 副本；缺失时优雅降级为规则 Agent
    from deepseek_harness import DeepSeekHarness  # type: ignore
except Exception:  # noqa: BLE001
    DeepSeekHarness = None  # type: ignore[assignment]

DSH_PATCH = Path(__file__).resolve().parents[1] / "dsh_patch.yml"
DSH_SDK_VERSION = "0.3.0-rc.4"
_MAX_CONCURRENCY = threading.BoundedSemaphore(2)
_SESSION_MAX_AGE_SECONDS = 24 * 3600


def resolve_dsh_bin(settings: Settings) -> str | None:
    """解析 dsh 可执行文件（DSH_BIN 优先，其次 PATH）。不可执行时返回 None。"""
    candidate = (settings.dsh_bin or "").strip()
    if candidate:
        path = Path(candidate).expanduser()
        if path.is_file() and os.access(path, os.X_OK):
            return str(path.resolve())
        found = shutil.which(candidate)
        return found
    return shutil.which("dsh")


def is_available(settings: Settings) -> bool:
    """DSH SDK 是否可用：启用开关、可执行文件、SDK 模块三者同时满足。"""
    return bool(settings.dsh_enabled and DeepSeekHarness is not None and resolve_dsh_bin(settings))


def status(settings: Settings) -> dict[str, Any]:
    """供 /api/meta 与账号页展示的 DSH 运行状态（不含任何密钥）。"""
    available = is_available(settings)
    return {
        "engine": "DeepSeek Harness Python SDK",
        "sdkVersion": DSH_SDK_VERSION,
        "enabled": bool(settings.dsh_enabled),
        "available": available,
        "model": settings.dsh_model,
        "reasoningEffort": settings.dsh_reasoning_effort,
        "profile": settings.dsh_profile,
        "deepseekConfigured": bool(settings.deepseek_api_key),
    }


def _prune_runtime_dirs(settings: Settings) -> None:
    """清理过期临时工作区与 DSH 会话目录，避免长期运行占满磁盘。"""
    now = time.time()
    ws_root = settings.data_dir / "dsh-workspaces"
    if ws_root.exists():
        for item in ws_root.iterdir():
            try:
                if item.is_dir() and now - item.stat().st_mtime > 3600:
                    shutil.rmtree(item, ignore_errors=True)
            except OSError:
                continue
    home = settings.resolved_dsh_home
    for sub in ("sessions", "storages/session"):
        folder = home / sub
        if not folder.exists():
            continue
        for item in folder.iterdir():
            try:
                if now - item.stat().st_mtime > _SESSION_MAX_AGE_SECONDS:
                    if item.is_dir():
                        shutil.rmtree(item, ignore_errors=True)
                    else:
                        item.unlink(missing_ok=True)
            except OSError:
                continue


def _run_sync(settings: Settings, prompt: str) -> str:
    """同步启动一次 DSH 会话并返回最终助手文本（在线程中调用）。"""
    if not is_available(settings):
        raise RuntimeError("DSH SDK 不可用")
    dsh_bin = resolve_dsh_bin(settings)
    assert dsh_bin and DeepSeekHarness is not None
    if not _MAX_CONCURRENCY.acquire(timeout=5):
        raise RuntimeError("DSH 并发已满，请稍后重试")
    workspace: str | None = None
    try:
        _prune_runtime_dirs(settings)
        home = settings.resolved_dsh_home
        home.mkdir(parents=True, exist_ok=True)
        ws_root = settings.data_dir / "dsh-workspaces"
        ws_root.mkdir(parents=True, exist_ok=True)
        workspace = tempfile.mkdtemp(prefix="ws-", dir=str(ws_root))
        env = {
            "DEEPSEEK_API_KEY": settings.deepseek_api_key,
            "DSH_HOME": str(home),
            "TZ": "Asia/Shanghai",
        }
        if settings.deepseek_base_url:
            env["DEEPSEEK_BASE_URL"] = settings.deepseek_base_url
        options: dict[str, Any] = {
            "dsh_bin": dsh_bin,
            "dsh_home": str(home),
            "cwd": workspace,
            "runtime_cwd": workspace,
            "profile": settings.dsh_profile,
            "patches": (str(DSH_PATCH),) if DSH_PATCH.exists() else (),
            "provider": "deepseek-official",
            "model": settings.dsh_model,
            # DeepSeek V4 系列默认高推理强度，摘要任务用 low 可显著降延迟，并预留足够输出预算避免 max-tokens
            "reasoning_effort": settings.dsh_reasoning_effort,
            "max_tokens": 1536,
            "env": env,
            "initialize_timeout_seconds": min(40.0, settings.dsh_timeout_seconds + 10),
            "request_timeout_seconds": settings.dsh_timeout_seconds,
            "shutdown_timeout_seconds": 1.0,
        }
        with DeepSeekHarness(**options) as harness:
            result = harness.run(prompt)
        if result.finish_reason not in (None, "completed"):
            raise RuntimeError(f"DSH 会话结束原因：{result.finish_reason}")
        text = (result.final_response or "").strip()
        if not text:
            raise RuntimeError("DSH 返回空文本")
        return text
    finally:
        if workspace:
            shutil.rmtree(workspace, ignore_errors=True)
        _MAX_CONCURRENCY.release()


async def summarize(settings: Settings, system_prompt: str, prompt: str, timeout: float | None = None) -> str:
    """异步调用 DSH SDK 生成摘要；超时或异常向上抛出，由 Agent 回退规则结论。"""
    combined = f"{system_prompt}\n\n{prompt}"
    limit = timeout or settings.dsh_timeout_seconds
    return await asyncio.wait_for(asyncio.to_thread(_run_sync, settings, combined), timeout=limit)
