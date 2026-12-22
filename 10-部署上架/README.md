# 10 · 部署上架

## 界面更新流程（2026-12-22）

在现有部署目录核对 main、工作区及待发布提交。保留 .env、数据卷、旧镜像 ID 和私有数据副本，确认拉取的提交与已验收版本相同后仅快进。用原 Compose 配置构建 app，成功后以 up -d --no-deps --no-build app 切换，不重建 Caddy。先核验容器内健康状态，再核对公网 /api/health、/api/meta、首页及新资源。切换失败时将原镜像恢复至 app 镜像名并重新创建 app 容器，保留现有数据卷。

## 线上环境

| 项 | 值 |
| --- | --- |
| 服务器 | 阿里云香港 ECS `i-j6c4tjbs3135xvk28jmt`，Ubuntu 22.04，2C2G + 2GB swap，`47.238.214.62` |
| 部署目录 | `/opt/shanyezhitu`；数据卷 `10-部署上架/data`（SQLite、`.jwt_secret`、`dsh-home`） |
| 密钥配置 | `/opt/shanyezhitu/10-部署上架/.env`（chmod 600，不入库；部署时保留） |
| 域名 | `https://shanyezhitu.nanyuai.top`（Caddy 自动 Let's Encrypt HTTPS） |
| 运行时 | Docker Compose：`app`（三阶段：Node 构建 H5 → Node 安装 DSH CLI → Python 3.12 运行 FastAPI + `/opt/dsh` + H5 托管）+ `caddy:2-alpine` |
| 邮件 | 阿里云邮件推送 DirectMail：新主发信域名 `shanyezhitu.nanyuai.top`（已验证 MX/SPF/DKIM/DMARC）、发信地址 `verify@shanyezhitu.nanyuai.top`、`smtpdm.aliyun.com:465` SSL、`AUTH_DEV_MODE=0` |
| Agent | `DEEPSEEK_API_KEY`（`.env`）、`DSH_BIN=/opt/dsh/dsh`、`DSH_HOME=/app/data/dsh-home`、`DSH_MODEL=deepseek-flash`、`DSH_REASONING_EFFORT=low`、`DSH_PROFILE=sdk-minimal`、`DSH_TIMEOUT_SECONDS=45` |
| 安全组 | 入方向 TCP 80 / 443 / 22、ICMP 放行 |
| 邮件其他域名 | `mail.yipu.nanyuai.top` 与发信地址 `noreply@mail.yipu.nanyuai.top` 已恢复（DNS MX/SPF/DKIM/DMARC 重新配置，SMTP 密码已重置并写入私有记录）；`mail.nanyuai.top` 与 `verify@mail.nanyuai.top` 保留未动 |

## 更新部署

1. 将 `10-部署上架/.env.example` 复制为服务器 `/opt/syz-env-new` 并填入真实值（或沿用服务器现有 `.env`）。
2. 云助手/服务器执行部署脚本：备份 `10-部署上架/data` → 从 GitHub `main` 拉取新代码 → 移入新目录 → 恢复 `data` 与 `.env` → `docker compose -f 10-部署上架/docker-compose.yml up -d --build`。
3. 验证：

```bash
curl -fsS https://shanyezhitu.nanyuai.top/api/health
curl -fsS https://shanyezhitu.nanyuai.top/api/meta | head -c 500
```

首次构建 DSH 运行时（`npm install @deepseek-ai/dsh@0.3.0-rc.4`，约 930MB）耗时较长，需保留 2GB swap；后续修改仅需常规重建。

## 本地脚本（SSH 可达时）

`bash 10-部署上架/deploy.sh`（上传源码并重建；不包含 `.env`，需服务器已有 `.env`）。
