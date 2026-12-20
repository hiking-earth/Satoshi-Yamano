# Docker 构建文件（10-部署上架/Dockerfile）
# 职责：多阶段构建——阶段一用 Node 22 安装前端依赖并构建 dist；阶段二仅打包零依赖后端与静态产物，镜像精简。
# 说明：服务器只需 Docker 与源码（git clone），无需预装 Node/npm；所有依赖版本由 package-lock.json 锁定。
FROM node:22-alpine AS web-build
WORKDIR /build
COPY 01-客户端多端/pc-web/package.json 01-客户端多端/pc-web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY 01-客户端多端/pc-web/ ./
RUN npm run build

FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY VERSION /app/VERSION
COPY 03-业务服务集群/backend /app/03-业务服务集群/backend
COPY --from=web-build /build/dist /app/web-dist
ENV PORT=3000 WEB_DIST=/app/web-dist DATA_DIR=/app/data
WORKDIR /app/03-业务服务集群/backend
EXPOSE 3000
CMD ["node", "src/server.mjs"]
