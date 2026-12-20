#!/usr/bin/env bash
# 部署脚本（10-部署上架/deploy.sh）
# 职责：本地构建前端 → 通过 SSH 将精简源码（含 dist、不含 node_modules/.git）打包上传到香港 ECS →
# 在服务器执行 docker compose 构建并重启服务；随后由 Caddy 自动完成 HTTPS 证书签发。
# 用法：SERVER_HOST=root@47.238.214.62 REMOTE_DIR=/opt/shanyezhitu bash 10-部署上架/deploy.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SERVER_HOST="${SERVER_HOST:-root@47.238.214.62}"
REMOTE_DIR="${REMOTE_DIR:-/opt/shanyezhitu}"
SSH_OPTS=(-o ConnectTimeout=25 -o ServerAliveInterval=15 -o ServerAliveCountMax=4)

cd "$REPO_ROOT"
echo "[1/4] 安装前端依赖并构建…"
npm --prefix "01-客户端多端/pc-web" install --no-audit --no-fund
npm --prefix "01-客户端多端/pc-web" run build

echo "[2/4] 运行后端测试与类型检查…"
npm run check

echo "[3/4] 打包并上传到 ${SERVER_HOST}:${REMOTE_DIR} …"
COPYFILE_DISABLE=1 tar -czf - \
  --exclude='./node_modules' --exclude='*/node_modules' \
  --exclude='./.git' --exclude='./10-部署上架/data' \
  --exclude='.DS_Store' --exclude='*.log' \
  . | ssh "${SSH_OPTS[@]}" "$SERVER_HOST" "mkdir -p '$REMOTE_DIR' && tar -xzf - -C '$REMOTE_DIR'"

echo "[4/4] 服务器重建并启动容器…"
ssh "${SSH_OPTS[@]}" "$SERVER_HOST" "cd '$REMOTE_DIR' && docker compose -f '10-部署上架/docker-compose.yml' up -d --build && docker compose -f '10-部署上架/docker-compose.yml' ps"

echo "部署完成：https://shanyezhitu.nanyuai.top/api/health"
