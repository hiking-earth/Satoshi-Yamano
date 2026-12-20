# 11 · 可观测与运维

| 能力 | 位置 | 说明 |
| --- | --- | --- |
| 健康检查 | `GET /api/health` | `{status,name,version,stage,time}`（当前 `v0.0.3 / test`） |
| 平台元信息 | `GET /api/meta` | 版本、技术栈、多端矩阵、auth（smtpConfigured/devMode）、agent（DSH 可用性/模型/SDK/自定义模型） |
| 接口文档 | `/api/docs`、`/api/openapi.json` | FastAPI 实时 OpenAPI |
| 请求追踪 | `X-Request-Id` | 中间件生成/透传 |
| 运行日志 | `docker compose logs app` | uvicorn 访问日志、DSH 回退告警（只记异常类型）、未处理异常栈 |
| 数据备份 | `/opt/shanyezhitu/10-部署上架/data` | 复制 `shanyezhitu.db*`、`.jwt_secret`、`dsh-home`；`.env` 单独安全备份 |
| 手工巡检 | 本文件/部署 README | health、meta、首页、注册发信、登录、Agent（DSH/自定义模型）、规划 |

未建设：Prometheus/Grafana、集中日志、OTel 链路追踪、告警通知、自动备份与故障复盘模板。
