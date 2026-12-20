# 02 · 接入与安全层

- **接入与安全中间件**（`03-业务服务集群/backend/app/main.py`）：安全响应头（CSP、X-Content-Type-Options、X-Frame-Options、Referrer-Policy、Permissions-Policy）、CORS 白名单（含 `https://shanyezhitu.nanyuai.top`、`tauri://localhost`、`http://tauri.localhost`）、`X-Request-Id`、统一错误结构、Pydantic 请求校验。
- **TLS/反代**：Caddy 自动 HTTPS（`10-部署上架/Caddyfile`）。
- **鉴权**：`Authorization: Bearer <JWT>`（PyJWT HS256 + `sessions` 表校验/吊销）；匿名端 `X-Client-Id`；`X-Client-Platform` 写入会话。
- **LLM 安全**：自定义 Base URL 仅公网 HTTPS + SSRF 校验；API Key Fernet 加密落库；DSH 运行时禁用全部工具且最小环境变量。
- **静态托管**：FastAPI 挂载 uni-app H5 构建目录，运行时 OpenAPI `/api/docs`。
- 契约：[`contracts/openapi-v0.3.yaml`](contracts/openapi-v0.3.yaml)；说明见 `00-产品与架构设计/API-CONTRACTS-v0.3.md`。

未建设：API Key/开放平台、OAuth2 第三方登录、租户 RBAC、网关限流、灰度路由、出入参脱敏。
