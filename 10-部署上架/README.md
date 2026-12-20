# 10 · 部署上架

## 线上环境

| 项 | 值 |
| --- | --- |
| 服务器 | 阿里云香港 ECS `i-j6c4tjbs3135xvk28jmt`（Ubuntu 22.04，2C2G，公网 IP `47.238.214.62`） |
| 部署目录 | `/opt/shanyezhitu` |
| 域名 | `https://shanyezhitu.nanyuai.top`（阿里云云解析 A 记录 → `47.238.214.62`，TTL 600） |
| 运行时 | Docker Compose：`app`（Node 22 Alpine，无第三方依赖）+ `caddy:2-alpine`（自动 HTTPS） |
| 安全组 | 入方向 TCP 80 / 443 对 `0.0.0.0/0` 放行（22 仅运维使用） |
| 数据卷 | `10-部署上架/data` → 容器 `/app/data`（`store.json`） |

## 部署步骤（本地一键）

前置：本机可 SSH 登录 `root@47.238.214.62`（公钥已通过云助手写入服务器 `authorized_keys`），服务器已安装 Docker 与 Compose 插件。

```bash
bash 10-部署上架/deploy.sh
```

脚本流程：安装前端依赖 → 构建前端（`tsc --noEmit && vite build`）→ 运行后端测试与类型检查 → tar 打包源码（含 `dist`，排除 `node_modules/.git/data`）经 SSH 上传 → 在服务器执行 `docker compose -f 10-部署上架/docker-compose.yml up -d --build`。

## 手动/回滚

```bash
# 查看状态与日志
ssh root@47.238.214.62 "cd /opt/shanyezhitu && docker compose -f 10-部署上架/docker-compose.yml ps"
ssh root@47.238.214.62 "cd /opt/shanyezhitu && docker compose -f 10-部署上架/docker-compose.yml logs --tail=100 app"

# 回滚：在仓库切回上一个已验证提交（须所有者确认，禁止擅自建分支）后重新执行 deploy.sh
# 仅重启：
ssh root@47.238.214.62 "cd /opt/shanyezhitu && docker compose -f 10-部署上架/docker-compose.yml restart"
```

## 上线验证

```bash
curl -fsS https://shanyezhitu.nanyuai.top/api/health
curl -fsS https://shanyezhitu.nanyuai.top/api/meta | head -c 300
curl -fsS -X POST https://shanyezhitu.nanyuai.top/api/plan -H 'Content-Type: application/json' \
  -d '{"activity":"徒步登山","hours":8,"fitness":"进阶","date":"2026-12-21","party":"朋友"}'
```

证书由 Caddy 首次启动时通过 HTTP-01 自动申请（需 80/443 放行且 DNS 已生效），续期自动完成。

## 环境变量（可选）

在 `10-部署上架/docker-compose.yml` 的 `app.environment` 中注入（禁止提交到仓库）：`LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL`。

## 未建设

CDN/对象存储、蓝绿/金丝雀发布、多副本、自动备份快照、小程序/App 商店上架（后续版本）。
