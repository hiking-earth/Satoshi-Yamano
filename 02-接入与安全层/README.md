# 02 · 接入与安全层

## 现状

- 接入层由 **FastAPI 中间件**实现（`03-业务服务集群/backend/app/main.py`）：安全响应头（CSP、X-Content-Type-Options、X-Frame-Options、Referrer-Policy、Permissions-Policy）、CORS 白名单、`X-Request-Id` 透传、统一错误结构、Pydantic 请求校验。
- 生产 TLS/压缩/反代由 **Caddy** 终止（`10-部署上架/Caddyfile`，自动 HTTPS）。
- 鉴权：`Authorization: Bearer <JWT>`（PyJWT HS256，会话表校验/吊销），匿名端使用 `X-Client-Id`；`X-Client-Platform` 记录多端来源。
- 静态托管：FastAPI 挂载 uni-app H5 构建目录，支持 `/api/docs` 在线 OpenAPI。
- 契约：[`contracts/openapi-v0.3.yaml`](contracts/openapi-v0.3.yaml)；说明见 `00-产品与架构设计/API-CONTRACTS-v0.3.md`。

## 未建设（后续）

API Key/开放平台、OAuth2 第三方登录、租户 RBAC、网关限流（令牌桶）、灰度路由与 A/B、出入参脱敏。
