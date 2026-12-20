# 03 · 业务服务集群（FastAPI 单体）

目录：[`backend/`](backend/)，**FastAPI + Pydantic v2 + SQLite**。

## 结构

| 路径 | 职责 |
| --- | --- |
| `app/main.py` | 安全头/CORS/异常格式/路由注册/H5 静态托管（`/api/docs`） |
| `app/config.py` | 环境变量：版本、DATA_DIR、WEB_DIST、JWT、SMTP、DeepSeek/DSH、DashScope/OpenAI、CORS、天气离线 |
| `app/schemas.py` | Pydantic 请求模型（camelCase 别名），含 `LLMConfigInput` |
| `app/routers/` | `system`（health/meta/platforms）、`routes`（列表/解析/规划）、`weather`、`gear`、`trips`、`insole`、`account`（含 `/llm` 配置）、`agent` |
| `app/services/` | `planner`、`gear`、`insole`、`ledger`、`weather`、`auth`、`mailer`、`agent`、`dsh_runtime`（DSH SDK 适配）、`llm_config`（用户模型加密/校验）、`store`、`platforms` |
| `app/vendor/deepseek_harness/` | DeepSeek Harness Python SDK 官方源码适配副本（固定提交 `9e7a0955`，MIT；子进程最小环境变量） |
| `app/dsh_patch.yml` | DSH 运行时禁用工具安全补丁 |
| `app/data/seed_routes.json` | 11 条示例路线（七类运动） |
| `dsh-package.json` | DSH CLI npm 依赖锁定 `@deepseek-ai/dsh@0.3.0-rc.4`（Docker 构建用） |
| `tests/` | pytest 25 项：规划、指标、账号验证码/Cookie 会话、接口与 Agent、用户自定义 LLM 加密/SSRF/测试连接/生效 |

## 运行与测试

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r 03-业务服务集群/backend/requirements.txt
npm run dev:api     # uvicorn :8000
npm run test        # pytest -q（25 passed）
```

关键环境变量：`DATA_DIR`、`WEB_DIST`、`PORT`、`JWT_SECRET`、`AUTH_DEV_MODE`、`SMTP_*`、`DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`DSH_BIN`、`DSH_HOME`、`DSH_MODEL`、`DSH_PROFILE`、`DSH_TIMEOUT_SECONDS`、`DSH_DISABLED`、`LLM_ALLOW_PRIVATE_BASE_URL`、`DASHSCOPE_*`、`LLM_*`、`WEATHER_OFFLINE=1`（测试）、`CORS_ORIGINS`。
