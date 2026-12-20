# 06 · 存储层

## 当前存储

- **SQLite**：`DATA_DIR/shanyezhitu.db`（默认本地 `06-存储层/runtime`，容器 `/app/data/shanyezhitu.db`，挂载 `10-部署上架/data` 持久卷）。
- 表：`users`（邮箱/scrypt 密码哈希/昵称/验证状态）、`verification_codes`（HMAC 摘要/过期/尝试次数）、`sessions`（JWT `jti`/平台/客户端/UA/吊销）、`records`（kind=gear|trips|insole，owner 为 `user:<id>` 或 `anon:<clientId>`，payload 为 camelCase JSON）。
- 路线种子：`03-业务服务集群/backend/app/data/seed_routes.json`（随版本发布）；前端静态资源由 uni-app 构建产物提供。
- 备份：备份 `10-部署上架/data/shanyezhitu.db`（含 WAL 文件）即完成业务数据备份；密钥 `data/.jwt_secret` 自动持久化（未设 `JWT_SECRET` 时）。

## 未建设（后续）

PostgreSQL 迁移、对象存储（报告导出/GPX/离线地图）、向量库（RAG）、自动备份与恢复演练。
