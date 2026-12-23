"""全局配置（config.py）

职责：集中读取版本号、数据目录、前端 H5 构建目录、JWT 密钥、SMTP 邮箱发信、
DSH（DeepSeek Harness）SDK 与 DashScope/OpenAI LLM 密钥以及 CORS 配置。
所有敏感配置仅来自环境变量或运行时数据目录中的密钥/配置，严禁提交到仓库。
"""
from __future__ import annotations

import os
import secrets
import shutil
from dataclasses import dataclass, field
from pathlib import Path

# 仓库根目录：03-业务服务集群/backend/app/config.py → 上溯三级
ROOT = Path(__file__).resolve().parents[3]
APP_NAME = "山野智途"


def _bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _version_stage(version: str) -> str:
    """按 v主.预发布.测试 规则判断阶段：主版本>0 为正式版，次版本>0 为预发布版，否则测试版。"""
    raw = version.lstrip("v").split(".")
    try:
        major = int(raw[0])
        minor = int(raw[1]) if len(raw) > 1 else 0
    except (ValueError, IndexError):
        return "test"
    if major >= 1:
        return "official"
    if minor >= 1:
        return "prerelease"
    return "test"


@dataclass
class Settings:
    version: str
    stage: str
    data_dir: Path
    web_dist: Path
    cors_origins: list[str] = field(default_factory=list)
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    token_ttl_hours: int = 168
    auth_dev_mode: bool = True
    code_ttl_seconds: int = 600
    code_resend_seconds: int = 60
    smtp_host: str = ""
    smtp_port: int = 465
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_starttls: bool = False
    dashscope_api_key: str = ""
    dashscope_model: str = "qwen-plus"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    deepseek_api_key: str = ""
    deepseek_base_url: str = ""
    dsh_enabled: bool = True
    dsh_bin: str = ""
    dsh_home: str = ""
    dsh_model: str = "deepseek-flash"
    dsh_reasoning_effort: str = "low"
    dsh_profile: str = "sdk-minimal"
    dsh_timeout_seconds: float = 45.0
    llm_allow_private_base_url: bool = False
    weather_offline: bool = False
    # 装备推荐联网搜索（可插拔）：未配置时 Agent 自动回退内置装备库
    web_search_provider: str = ""
    web_search_api_key: str = ""
    # v0.5 多模态（视觉识别装备 / 语音转写）：模型名必须由环境变量给出才启用，代码不写死型号
    vision_model: str = ""
    vision_api_key: str = ""
    vision_base_url: str = ""
    vision_timeout_seconds: float = 30.0
    asr_model: str = ""
    asr_api_key: str = ""
    asr_base_url: str = ""
    asr_timeout_seconds: float = 30.0
    asr_mode: str = "transcriptions"

    @classmethod
    def from_env(cls) -> "Settings":
        try:
            version = (ROOT / "VERSION").read_text(encoding="utf-8").strip() or "v0.0.0"
        except OSError:
            version = "v0.0.0"
        version = os.getenv("APP_VERSION", version).strip()
        data_dir = Path(os.getenv("DATA_DIR", str(ROOT / "06-存储层" / "runtime"))).resolve()
        data_dir.mkdir(parents=True, exist_ok=True)
        web_dist = Path(
            os.getenv("WEB_DIST", str(ROOT / "01-客户端多端" / "pc-web" / "dist" / "build" / "h5"))
        ).resolve()

        origins = os.getenv(
            "CORS_ORIGINS",
            ",".join(
                [
                    "http://localhost:5173",
                    "http://127.0.0.1:5173",
                    "http://localhost:8000",
                    "http://127.0.0.1:8000",
                    "http://localhost:3000",
                    "http://127.0.0.1:3000",
                    "https://shanyezhitu.nanyuai.top",
                    "tauri://localhost",
                    "http://tauri.localhost",
                ]
            ),
        )
        smtp_host = os.getenv("SMTP_HOST", "").strip()
        dev_default = "1" if not smtp_host else "0"
        return cls(
            version=version,
            stage=_version_stage(version),
            data_dir=data_dir,
            web_dist=web_dist,
            cors_origins=[item.strip() for item in origins.split(",") if item.strip()],
            jwt_secret=os.getenv("JWT_SECRET", "").strip(),
            token_ttl_hours=int(os.getenv("AUTH_TOKEN_TTL_HOURS", "168")),
            auth_dev_mode=_bool_env("AUTH_DEV_MODE", dev_default == "1"),
            smtp_host=smtp_host,
            smtp_port=int(os.getenv("SMTP_PORT", "465")),
            smtp_user=os.getenv("SMTP_USER", smtp_host),
            smtp_password=os.getenv("SMTP_PASSWORD", ""),
            smtp_from=os.getenv("SMTP_FROM", os.getenv("SMTP_USER", smtp_host)),
            smtp_starttls=_bool_env("SMTP_STARTTLS", False),
            dashscope_api_key=os.getenv("DASHSCOPE_API_KEY", "").strip(),
            dashscope_model=os.getenv("DASHSCOPE_MODEL", "qwen-plus"),
            llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
            llm_base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").strip(),
            llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
            deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", "").strip(),
            dsh_enabled=not _bool_env("DSH_DISABLED", False),
            dsh_bin=os.getenv("DSH_BIN", "").strip() or (shutil.which("dsh") or ""),
            dsh_home=os.getenv("DSH_HOME", "").strip(),
            dsh_model=os.getenv("DSH_MODEL", "deepseek-flash").strip() or "deepseek-flash",
            dsh_reasoning_effort=os.getenv("DSH_REASONING_EFFORT", "low").strip() or "low",
            dsh_profile=os.getenv("DSH_PROFILE", "sdk-minimal").strip() or "sdk-minimal",
            dsh_timeout_seconds=float(os.getenv("DSH_TIMEOUT_SECONDS", "45")),
            llm_allow_private_base_url=_bool_env("LLM_ALLOW_PRIVATE_BASE_URL", False),
            weather_offline=_bool_env("WEATHER_OFFLINE", False),
            web_search_provider=os.getenv("WEB_SEARCH_PROVIDER", "").strip(),
            web_search_api_key=os.getenv("WEB_SEARCH_API_KEY", "").strip(),
            vision_model=os.getenv("VISION_MODEL", "").strip(),
            vision_api_key=os.getenv("VISION_API_KEY", "").strip(),
            vision_base_url=os.getenv("VISION_BASE_URL", "").strip(),
            vision_timeout_seconds=float(os.getenv("VISION_TIMEOUT_SECONDS", "30")),
            asr_model=os.getenv("ASR_MODEL", "").strip(),
            asr_api_key=os.getenv("ASR_API_KEY", "").strip(),
            asr_base_url=os.getenv("ASR_BASE_URL", "").strip(),
            asr_timeout_seconds=float(os.getenv("ASR_TIMEOUT_SECONDS", "30")),
            asr_mode=(os.getenv("ASR_MODE", "transcriptions").strip() or "transcriptions"),
        )

    def ensure_jwt_secret(self) -> str:
        """未配置 JWT_SECRET 时在数据目录生成并持久化随机密钥（仅本机可见，不入库）。"""
        if self.jwt_secret:
            return self.jwt_secret
        secret_file = self.data_dir / ".jwt_secret"
        if secret_file.exists():
            self.jwt_secret = secret_file.read_text(encoding="utf-8").strip()
            if self.jwt_secret:
                return self.jwt_secret
        secret = secrets.token_urlsafe(48)
        secret_file.write_text(secret, encoding="utf-8")
        try:
            secret_file.chmod(0o600)
        except OSError:
            pass
        self.jwt_secret = secret
        return secret

    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_from)

    @property
    def resolved_dsh_home(self) -> Path:
        """DSH 运行时数据目录：显式 DSH_HOME 或 DATA_DIR/dsh-home（绝不隐式读取 ~/.dsh）。"""
        return Path(self.dsh_home).resolve() if self.dsh_home else (self.data_dir / "dsh-home").resolve()


def get_settings() -> Settings:
    settings = Settings.from_env()
    settings.ensure_jwt_secret()
    return settings
