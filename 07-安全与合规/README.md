# 07 · 安全与合规

## 措施清单

| 领域 | 措施 | 位置 |
| --- | --- | --- |
| 传输安全 | Caddy 自动 HTTPS + HSTS；启用 gzip/zstd | `10-部署上架/Caddyfile` |
| 应用安全头 | CSP（`default-src 'self'`、禁止对象/框架嵌入）、`X-Content-Type-Options`、`X-Frame-Options: DENY`、`Referrer-Policy`、`Permissions-Policy` 关闭摄像头/麦克风/定位 | `backend/src/server.mjs` |
| 输入校验 | JSON 对象校验、4 MiB 请求体上限、字段长度/枚举白名单、数值范围、路径穿越与 NUL 拒绝 | `server.mjs`、各业务模块 |
| 密钥管理 | 所有密钥仅通过环境变量注入；仓库 `.gitignore` 排除 `.env*` / `*.pem` / `*.key`；当前仓库无任何密钥 | `.gitignore`、`AGENTS.md` |
| 隐私最小化 | 仅匿名 `X-Client-Id`；不采集位置、指纹、通讯录；仅保存用户主动提交内容 | `06-存储层/README.md`、[`privacy-v0.1.md`](privacy-v0.1.md) |
| 产品边界 | 页面与接口持续展示“非导航/非医疗/须官方复核”声明；规则引擎兜底 | `planner.mjs` `BOUNDARY_NOTES`、`insole.mjs` `INSOLE_DISCLAIMER` |
| AI 安全 | LLM 只做摘要不改判定；失败回退；无密钥不到外部调用；不把用户个人数据发给 LLM | `backend/src/ai.mjs` |
| 依赖安全 | 后端零第三方依赖；前端依赖仅 React/Vite/TypeScript，CI 使用 `npm ci` 锁定版本 | `package-lock.json` |

## 合规与待办

- 当前为测试版 `v0.0.1`，未开放注册登录与支付；上线正式版前需完成隐私政策定稿、ICP 备案（如面向中国大陆）、算法与生成内容标识评估。
- 后续增加访问日志留存与操作审计、备份加密、依赖漏洞扫描（`npm audit`）、容器镜像扫描。
- 漏洞与安全问题请私下联系项目所有者，不要在公开 Issue 暴露细节。

详细隐私说明见 [`privacy-v0.1.md`](privacy-v0.1.md)。
