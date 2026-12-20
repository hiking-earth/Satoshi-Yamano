# 11 · 可观测与运维

## 现有能力

| 能力 | 位置 | 说明 |
| --- | --- | --- |
| 健康检查 | `GET /api/health` | 返回 `status/name/version/stage/time`，用于部署后与外部拨测 |
| 运行日志 | `docker compose logs app` | 启动监听信息、5xx 错误（`console.error`）；Caddy 访问日志默认输出到容器 stdout |
| 容器自愈 | `restart: unless-stopped` | 进程异常退出自动重启 |
| 数据备份 | `/opt/shanyezhitu/10-部署上架/data/store.json` | 复制该文件即备份；恢复时停容器覆盖后重启 |
| 手工巡检 | `10-部署上架/README.md` 验证命令 | 健康检查、首页、规划接口、HTTPS 证书 |
| 线上验证记录 | `00-产品与架构设计/HANDOFF-v0.1.md` | 记录部署后的验证证据 |

## 建议的日常检查

```bash
curl -fsS https://shanyezhitu.nanyuai.top/api/health
ssh root@47.238.214.62 "docker ps --format '{{.Names}} {{.Status}}'; df -h / | tail -1; free -m | head -2"
```

## 未建设（后续）

Prometheus/Grafana 指标与告警、集中日志检索、链路追踪（OpenTelemetry）、证书到期提醒、自动备份与恢复演练、SLA 与故障复盘模板、成本监控。
