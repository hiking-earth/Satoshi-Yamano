# Docker 多阶段构建（10-部署上架/Dockerfile）
# 职责：
#   阶段一 web-build：Node 22 安装前端依赖并构建 uni-app H5（dist/build/h5）；
#   阶段二 dsh-deps：Node 22 安装 DeepSeek Harness（DSH）CLI 运行时（@deepseek-ai/dsh）；
#   阶段三 runtime：Python 3.12 安装 FastAPI 依赖，合并 H5 静态产物、Node 二进制与 /opt/dsh 运行时。
# 说明：服务器只需 Docker；依赖版本由 package-lock.json、requirements.txt 与 dsh-package.json 锁定。
FROM node:22-bookworm-slim AS web-build
WORKDIR /build
COPY 01-客户端多端/pc-web/package.json 01-客户端多端/pc-web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY 01-客户端多端/pc-web/ ./
RUN npm run build:h5

FROM node:22-bookworm-slim AS dsh-deps
WORKDIR /dsh
COPY 03-业务服务集群/backend/dsh-package.json ./package.json
RUN npm install --omit=dev --no-audit --no-fund

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends libstdc++6 ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY VERSION /app/VERSION
COPY 03-业务服务集群/backend/requirements.txt /app/backend-requirements.txt
RUN pip install --no-cache-dir -r /app/backend-requirements.txt
# DSH 运行时：Node 可执行文件 + @deepseek-ai/dsh，包一层 /opt/dsh/dsh 供 Python SDK 调用
COPY --from=dsh-deps /usr/local/bin/node /usr/local/bin/node
COPY --from=dsh-deps /dsh /opt/dsh
RUN printf '#!/bin/sh\nexec /usr/local/bin/node /opt/dsh/node_modules/@deepseek-ai/dsh/lib/bin.js "$@"\n' > /opt/dsh/dsh \
    && chmod +x /opt/dsh/dsh
COPY 03-业务服务集群/backend /app/03-业务服务集群/backend
COPY --from=web-build /build/dist/build/h5 /app/web-dist
ENV PORT=3000 WEB_DIST=/app/web-dist DATA_DIR=/app/data \
    DSH_BIN=/opt/dsh/dsh DSH_HOME=/app/data/dsh-home DSH_PROFILE=sdk-minimal \
    AUTH_DEV_MODE=0 LLM_ALLOW_PRIVATE_BASE_URL=0
WORKDIR /app/03-业务服务集群/backend
EXPOSE 3000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]
