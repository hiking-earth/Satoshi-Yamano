# 11 · 可观测与运维

| 能力 | 位置 | 说明 |
| --- | --- | --- |
| 健康检查 | `GET /api/health` | `{status,name,version,stage,time}`（当前 `v0.0.2 / test`） |
| 接口文档 | `/api/docs`、`/api/openapi.json` | FastAPI 自动生成的实时 OpenAPI |
| 请求追踪 | 响应头 `X-Request-Id` | 中间件生成/透传，便于日志关联 |
| 运行日志 | `docker compose logs app` | `console`/uvicorn 访问日志与未处理异常栈（服务端本地） |
| 数据备份 | `/opt/shanyezhitu/10-部署上架/data` | 复制 `shanyezhitu.db*` 与 `.jwt_secret` |
| 手工巡检 | `10-部署上架/README.md` | 健康检查、首页、账号登录、Agent 对话 |

未建设：Prometheus/Grafana、集中日志、OTel 链路追踪、告警通知、自动备份与故障复盘模板。
