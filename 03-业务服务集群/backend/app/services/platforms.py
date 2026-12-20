"""多端功能矩阵（platforms.py）

职责：定义 H5 / 桌面端 / 移动 App / 微信小程序的功能分类与能力差异，
供 /api/meta、账号设备页与文档共享；服务端会话记录客户端平台用于设备管理。
"""
from __future__ import annotations

from typing import Any

PLATFORMS: dict[str, dict[str, Any]] = {
    "h5": {
        "key": "h5",
        "label": "H5 / PC Web",
        "globe": "3d-canvas-hd",
        "status": "ready",
        "features": ["globe3d", "planner", "routes", "gear", "insole", "trips", "account", "emailAuth", "agent"],
        "notes": "主入口：3D 地球、完整规划与账号体系；桌面端与移动端共用同一套代码。",
    },
    "desktop": {
        "key": "desktop",
        "label": "桌面端（Tauri 壳 / H5）",
        "globe": "3d-canvas-hd",
        "status": "planned",
        "features": ["globe3d", "planner", "routes", "gear", "insole", "trips", "account", "emailAuth", "agent"],
        "notes": "后续使用 Tauri 包裹 uni-app H5 产物；预留离线缓存与本地文件导出。",
    },
    "app": {
        "key": "app",
        "label": "移动 App（Android / iOS）",
        "globe": "3d-canvas-hd",
        "status": "planned",
        "features": ["globe3d", "planner", "routes", "gear", "insole", "trips", "account", "emailAuth", "agent", "bleInsole"],
        "notes": "uni-app App 端构建；后续接入鞋垫 BLE 特征帧/事件帧与本地缓存。",
    },
    "mp-weixin": {
        "key": "mp-weixin",
        "label": "微信小程序",
        "globe": "3d-canvas-lite",
        "status": "planned",
        "features": ["globe3d", "planner", "routes", "gear", "insole", "trips", "account", "emailAuth", "agent"],
        "notes": "3D 地球使用 256px 自适应画布；账号支持邮箱验证码登录，BLE 硬件接入待后续版本。",
    },
}


def get_platform_matrix() -> dict[str, dict[str, Any]]:
    return PLATFORMS
