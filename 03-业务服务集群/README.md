# 03 · 业务服务集群（FastAPI 单体）

目录：[`backend/`](backend/)，**FastAPI + Pydantic v2 + SQLite**。

## 结构

| 路径 | 职责 |
| --- | --- |
| `app/main.py` | 应用装配：安全头/CORS/异常格式/路由注册/H5 静态托管（`/api/docs`） |
| `app/config.py` | 环境变量配置：版本、DATA_DIR、WEB_DIST、JWT、SMTP、DashScope/OpenAI、CORS、天气离线 |
| `app/schemas.py` | Pydantic 请求模型（camelCase 别名） |
| `app/routers/` | `system`（health/meta/platforms）、`routes`（路线/解析/规划）、`weather`、`gear`、`trips`、`insole`、`account`、`agent` |
| `app/services/` | `planner` 五维评分、`gear` 清单缺口、`insole` 特征帧与 BI、`ledger` 账本/复盘、`weather` Open-Meteo、`auth` 验证码/JWT/设备、`mailer` SMTP、`agent` 工具编排+SDK、`store` SQLite、`platforms` 多端矩阵 |
| `app/data/seed_routes.json` | 11 条示例路线（七类运动） |
| `tests/` | pytest 22 项：规划、指标、账号邮箱验证、接口与 Agent |

## 运行与测试

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r 03-业务服务集群/backend/requirements.txt
npm run dev:api     # uvicorn :8000
npm run test        # pytest -q
```

环境变量：`DATA_DIR`（默认 `06-存储层/runtime`，SQLite `shanyezhitu.db`）、`WEB_DIST`、`PORT`、`APP_VERSION`、`JWT_SECRET`、`AUTH_DEV_MODE`、`SMTP_*`、`DASHSCOPE_API_KEY`、`LLM_API_KEY/LLM_BASE_URL/LLM_MODEL`、`WEATHER_OFFLINE=1`（测试）、`CORS_ORIGINS`。
