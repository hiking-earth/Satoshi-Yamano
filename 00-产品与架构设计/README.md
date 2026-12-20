# 00 · 产品与架构设计

本目录是山野智途 MVP 的设计源头（文档版本 v0.3，对应软件 v0.0.3）。

| 文档 | 内容 |
| --- | --- |
| [`PRD-v0.3.md`](PRD-v0.3.md) | 产品需求、MVP 范围、验收标准与 v0.2/v0.3 技术修订 |
| [`architecture-v0.3.md`](architecture-v0.3.md) | 总体架构：uni-app 多端 + Tauri 桌面 + 3D 地球 + FastAPI + DSH SDK Agent + SQLite |
| [`multi-end-v0.3.md`](multi-end-v0.3.md) | H5 / 桌面端 / App / 微信小程序功能分类矩阵 |
| [`boundaries-v0.3.md`](boundaries-v0.3.md) | 产品/安全/AI/账号数据边界与禁止擅自建仓库/分支约定 |
| [`versioning-v0.3.md`](versioning-v0.3.md) | 软件 `v主.预发布.测试` 与文档 v0.x 规则 |
| [`API-CONTRACTS-v0.3.md`](API-CONTRACTS-v0.3.md) | 前后端接口契约（账号/邮箱验证码/LLM 配置/Agent/规划/装备/足垫） |
| [`HANDOFF-v0.3.md`](HANDOFF-v0.3.md) | 交接：当前状态、环境、验证证据、待办 |
| `docs/`、`handover/` | 恢复保留的旧版历史文档与仓库迁移记录 |

机器可读契约：[`../02-接入与安全层/contracts/openapi-v0.3.yaml`](../02-接入与安全层/contracts/openapi-v0.3.yaml)；运行时 OpenAPI：`/api/docs`。
