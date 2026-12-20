# 06 · 存储层

- **SQLite**：`DATA_DIR/shanyezhitu.db`（默认 `06-存储层/runtime`，线上容器 `/app/data/shanyezhitu.db`，挂载 `10-部署上架/data` 持久卷）。
- 表：`users`、`verification_codes`（HMAC 摘要/过期/尝试）、`sessions`（JWT `jti`/平台/客户端/UA/吊销）、`user_llm_configs`（自定义 LLM：mode/base_url/model/Fernet 密文 api_key_enc/末 4 位）、`records`（gear/trips/insole，owner=`user:<id>` 或 `anon:<clientId>`）。
- **DSH 运行时数据**：`DATA_DIR/dsh-home`（DSH_HOME 持久化 profile 与会话；启动时清理 24h 前会话与过期临时工作区 `dsh-workspaces/`）。
- 路线种子：`backend/app/data/seed_routes.json`；前端静态资源由 uni-app 构建产物提供。
- 备份：复制 `10-部署上架/data` 目录（含 SQLite WAL、`.jwt_secret`、`dsh-home`）即完成业务数据备份；`.env` 单独备份（chmod 600，不入库）。

未建设：PostgreSQL 迁移、对象存储（报告/GPX/离线地图）、向量库（RAG）、自动备份与恢复演练。
