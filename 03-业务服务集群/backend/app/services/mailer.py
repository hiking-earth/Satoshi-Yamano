"""邮箱验证码发送（mailer.py）

职责：使用 Python 标准库 smtplib 发送注册/登录/重置密码验证码邮件（SSL 或 STARTTLS）。
说明：SMTP 配置来自环境变量；未配置时由认证服务按开发模式返回 devCode 供本地/演示联调，
生产环境必须配置 SMTP_HOST/SMTP_FROM 并设置 AUTH_DEV_MODE=0。
"""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from ..config import Settings

logger = logging.getLogger("shanyezhitu.mail")

PURPOSE_TEXT = {"register": "注册账号", "login": "邮箱登录", "reset": "重置密码"}


def send_verification_email(settings: Settings, to_email: str, code: str, purpose: str) -> bool:
    if not settings.smtp_configured:
        logger.warning("SMTP 未配置，%s 验证码（%s）：%s", PURPOSE_TEXT.get(purpose, purpose), to_email, "******")
        return False
    purpose_text = PURPOSE_TEXT.get(purpose, purpose)
    message = EmailMessage()
    message["Subject"] = f"【山野智途】{purpose_text}验证码"
    message["From"] = settings.smtp_from
    message["To"] = to_email
    message.set_content(
        f"你好：\n\n你正在山野智途{purpose_text}，验证码为：{code}\n"
        f"验证码 {settings.code_ttl_seconds // 60} 分钟内有效，请勿转发给他人。\n\n"
        "如非本人操作，请忽略本邮件。\n—— 山野智途（AI 路线规划与装备匹配平台）"
    )
    try:
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=10) as server:
                if settings.smtp_user and settings.smtp_password:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(message)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
                if settings.smtp_starttls:
                    server.starttls()
                if settings.smtp_user and settings.smtp_password:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(message)
        return True
    except Exception as error:  # noqa: BLE001 SMTP 异常统一记录，不泄露账号密码
        logger.error("发送验证码邮件失败：%s", type(error).__name__)
        return False
