#!/usr/bin/env bash
# 部署脚本（10-部署上架/deploy.sh）
# 职责：通过 SSH 将精简源码上传到香港 ECS，并在服务器用 Docker 多阶段构建（Node 构建 uni-app H5 + Python FastAPI）；
# 数据卷 10-部署上架/data 保留 SQLite 账号与业务数据。本地校验请先运行 `npm run check`。
# 用法：SERVER_HOST=root@47.238.214.62 REMOTE_DIR=/opt/shanyezhitu bash 10-部署上架/deploy.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SERVER_HOST="${SERVER_HOST:-root@47.238.214.62}"
REMOTE_DIR="${REMOTE_DIR:-/opt/shanyezhitu}"
SSH_OPTS=(-o ConnectTimeout=25 -o ServerAliveInterval=15 -o ServerAliveCountMax=4)

cd "$REPO_ROOT"
echo "[1/2] 打包并上传到 ${SERVER_HOST}:${REMOTE_DIR}（排除 node_modules/.git/.venv/data）…"
COPYFILE_DISABLE=1 tar -czf - \
  --exclude='./node_modules' --exclude='*/node_modules' \
  --exclude='./.git' --exclude='./.venv' --exclude='**/__pycache__' \
  --exclude='./10-部署上架/data' --exclude='.DS_Store' --exclude='*.log' \
  . | ssh "${SSH_OPTS[@]}" "$SERVER_HOST" "mkdir -p '$REMOTE_DIR' && tar -xzf - -C '$REMOTE_DIR'"

echo "[2/2] 服务器多阶段构建并重启（Caddy 继续提供 HTTPS）…"
ssh "${SSH_OPTS[@]}" "$SERVER_HOST" "cd '$REMOTE_DIR' && docker compose -f '10-部署上架/docker-compose.yml' up -d --build && docker compose -f '10-部署上架/docker-compose.yml' ps"

echo "部署完成：https://shanyezhitu.nanyuai.top/api/health"
