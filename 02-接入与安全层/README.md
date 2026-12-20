# 02 · 接入与安全层

## 现状

MVP 为单进程 Node 服务：接入层逻辑内嵌在 `03-业务服务集群/backend/src/server.mjs`，对外 API 前缀 `/api/*`，并由 Caddy 在最外层终止 TLS 与压缩。

| 能力 | 实现位置 | 说明 |
| --- | --- | --- |
| HTTPS / 证书 | 生产：`10-部署上架/Caddyfile`（Caddy 自动签发与续期） | 本地开发为 HTTP |
| 安全响应头 | `server.mjs` `SECURITY_HEADERS` | CSP（仅 self + 内联样式）、`X-Content-Type-Options`、`X-Frame-Options: DENY`、`Referrer-Policy`、`Permissions-Policy` 关闭摄像头/麦克风/定位 |
| 请求校验 | `server.mjs` `readJson` / 各业务校验函数 | JSON 对象校验、4 MiB 上限、字段长度与枚举回退、路径穿越防护 |
| 错误格式 | `sendError` | `{error:{code,message}}`；5xx 不泄露堆栈 |
| 静态资源 | `serveStatic` | SPA 回退、哈希资源长缓存、MIME 白名单、拒绝 `..` 与 NUL |
| 数据隔离 | `X-Client-Id` | 浏览器匿名标识，仅用于 MVP 个人数据隔离 |

## 契约

- [`contracts/openapi-v0.1.yaml`](contracts/openapi-v0.1.yaml)：OpenAPI 3.1 契约（全部 17 个接口）。
- 人类可读说明与字段示例见 `00-产品与架构设计/API-CONTRACTS-v0.1.md`。

## 未建设（后续）

开放平台/API Key、OAuth2/JWT 登录、租户与 RBAC、网关限流（令牌桶/滑动窗口）、灰度路由与 A/B、TraceID 透传与结构化访问日志、出入参脱敏。
