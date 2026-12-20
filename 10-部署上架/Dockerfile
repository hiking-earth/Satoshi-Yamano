# Docker 多阶段构建（10-部署上架/Dockerfile）
# 职责：阶段一用 Node 22 构建 uni-app H5 产物；阶段二用 Python 3.12 安装 FastAPI 依赖并运行后端（同时托管 H5）。
# 说明：服务器只需 Docker，无需预装 Node/Python；依赖版本由 package-lock.json 与 requirements.txt 锁定。
FROM node:22-alpine AS web-build
WORKDIR /build
COPY 01-客户端多端/pc-web/package.json 01-客户端多端/pc-web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY 01-客户端多端/pc-web/ ./
RUN npm run build:h5

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY VERSION /app/VERSION
COPY 03-业务服务集群/backend/requirements.txt /app/backend-requirements.txt
RUN pip install --no-cache-dir -r /app/backend-requirements.txt
COPY 03-业务服务集群/backend /app/03-业务服务集群/backend
COPY --from=web-build /build/dist/build/h5 /app/web-dist
ENV PORT=3000 WEB_DIST=/app/web-dist DATA_DIR=/app/data
WORKDIR /app/03-业务服务集群/backend
EXPOSE 3000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]
