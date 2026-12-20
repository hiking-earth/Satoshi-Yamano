# 06 · 存储层

## 当前存储

| 类型 | 位置 | 说明 |
| --- | --- | --- |
| 运行时业务数据 | `06-存储层/runtime/store.json`（本地）；容器内 `/app/data/store.json`（Docker 卷 `10-部署上架/data`） | 单文件 JSON：`{version:1, gear:[], trips:[], insole:[]}`，每条记录带 `owner`（X-Client-Id）与时间戳 |
| 路线种子数据 | `03-业务服务集群/backend/src/seed-routes.mjs` | 11 条示例路线（代码内静态数据，随版本发布） |
| 前端静态资源 | `01-客户端多端/pc-web/dist`（构建生成，不入库）；镜像内 `/app/web-dist` | 由 `server.mjs` 托管 |
| 备份 | 服务器 `/opt/shanyezhitu/10-部署上架/data` 目录 + GitHub 仓库 | 建议后续增加定时快照 |

## 写入与一致性

- `JsonStore` 每次写入先写 `store.json.<pid>.tmp` 再原子重命名，避免半写文件。
- 单进程同步写，适合 MVP 低并发；不支持多实例共享（后续迁移 SQLite/PostgreSQL，接口 `list/get/create/update/remove` 保持不变）。
- 数据隔离：所有读写按 `X-Client-Id` 过滤；删除记录为硬删除，用户可自主清理。

## 数据分类与保留

- 用户主动提交：装备账本、行程计划/反馈、模拟足垫会话。
- 不存储：真实位置轨迹、原始压力波形、账号密码、支付信息。
- 备份与恢复：备份 `store.json` 即完成全部业务数据备份；恢复时停容器覆盖文件后重启即可。

## 未建设（后续）

SQLite/PostgreSQL 迁移、对象存储（路线 GPX/离线地图包/报告导出）、向量库（路线/装备知识 RAG）、自动备份与恢复演练。
