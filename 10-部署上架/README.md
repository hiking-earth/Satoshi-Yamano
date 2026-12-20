# 10 · 部署上架

## 线上环境

| 项 | 值 |
| --- | --- |
| 服务器 | 阿里云香港 ECS `i-j6c4tjbs3135xvk28jmt`，Ubuntu 22.04，2C2G，`47.238.214.62` |
| 部署目录 | `/opt/shanyezhitu`；数据卷 `10-部署上架/data`（SQLite + .jwt_secret） |
| 域名 | `https://shanyezhitu.nanyuai.top`（Caddy 自动 Let's Encrypt HTTPS） |
| 运行时 | Docker Compose：`app`（多阶段：Node 22 构建 uni-app H5 → Python 3.12 运行 FastAPI + 托管 H5）+ `caddy:2-alpine` |
| 安全组 | 入方向 TCP 80 / 443 / 22、ICMP 放行 |

## 更新部署

```bash
# 方式 A（本地脚本）
bash 10-部署上架/deploy.sh
# 方式 B（云助手/服务器本机，从 GitHub main 拉取并重建；保留 data）
cd /opt && rm -rf shanyezhitu.new && git clone --depth 1 https://github.com/hiking-earth/Satoshi-Yamano.git shanyezhitu.new   && (test -d shanyezhitu/10-部署上架/data && cp -a shanyezhitu/10-部署上架/data /opt/syz-data-backup && rm -rf /opt/syz-data-backup.tmp || true)   && (test -d shanyezhitu && mv shanyezhitu "shanyezhitu.old.$(date +%s)" || true)   && mv shanyezhitu.new shanyezhitu   && (test -d /opt/syz-data-backup && mkdir -p shanyezhitu/10-部署上架 && cp -a /opt/syz-data-backup shanyezhitu/10-部署上架/data; rm -rf /opt/syz-data-backup || true)   && cd shanyezhitu && docker compose -f 10-部署上架/docker-compose.yml up -d --build
```

环境变量在 `10-部署上架/docker-compose.yml` 的 `app.environment` 中注入（SMTP、`AUTH_DEV_MODE=0`、`DASHSCOPE_API_KEY`/`LLM_API_KEY`、`JWT_SECRET`），禁止提交真实密钥。

## 验证

```bash
curl -fsS https://shanyezhitu.nanyuai.top/api/health
curl -fsS https://shanyezhitu.nanyuai.top/api/meta | head -c 400
```
