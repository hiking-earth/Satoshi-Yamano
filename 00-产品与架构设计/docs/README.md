# 项目文档与目录索引

项目使用一个 Git 仓库，按 0–12 层组织（见 [架构文档](../architecture.md)）。网站位于 `01-客户端多端/pc-web/`，客户端和桌面端位于 `01-客户端多端/`。

## 代码目录

| 路径 | 内容 |
| --- | --- |
| `00-产品与架构设计/` | 架构总览、PRD、验收、发布与回滚手册（本目录）、交接记录（`../handover/`） |
| `01-客户端多端/pc-web/` | PC Web 主站：`app/` 页面与 API、`components/` 界面组件、`public/` 静态资源、`tests/` 回归测试、`配置/` 与 `类型/` |
| `01-客户端多端/app/` | uni-app 客户端（H5 / 微信小程序 / App 构建源）、`cloudfunctions/` 云函数与客户端测试 |
| `01-客户端多端/desktop/` | Tauri 桌面应用及系统桥接 |
| `01-客户端多端/shared/` | 多端共享设计 Token、类型、数据、模型、目录与发布清单 |
| `01-客户端多端/scripts/` | 路线目录更新、离线地图/地形构建、客户端打包与发布检查脚本 |
| `02-接入与安全层/edge-gateway/` | Cloudflare Worker 入口（路由、静态资源、安全头、API 中继） |
| `02-接入与安全层/contracts/` | 可独立维护的跨端类型契约 |
| `03-业务服务集群/domain-data/` | 路线、来源、目录与行前决策领域数据 |
| `03-业务服务集群/database/schema/`、`database/migrations/` | Drizzle 数据库结构和迁移 |
| `03-业务服务集群/examples/d1/` | D1 数据库示例 |
| `09-工程化与CI-CD/scripts/` | 网站构建、客户端准备、资源校验与发布脚本 |
| `09-工程化与CI-CD/plugins/` | Sites 构建插件 |
| `09-工程化与CI-CD/config/` | ESLint 配置与 Drizzle 配置 |
| `10-部署上架/static-fallback/` | 静态备用站 |
| `.github/` | CI、手动候选构建工作流和安全报告流程 |
| `.openai/` | Sites 项目绑定 |
| `工作区/` | 本地个人工作资料，Git 忽略 |
| `本地私有/` | 本地私有资料、网站构建产物与 TypeScript 缓存，Git 忽略 |

仓库根目录保留 `package.json` 和 `package-lock.json`。网站使用 `01-客户端多端/pc-web/` 下的 `vite.config.ts`、`tsconfig.json` 和框架生成的 `next-env.d.ts`。npm 依赖安装在各包的 `node_modules/`。网站产物通过构建脚本归入 `本地私有/网站构建/dist/`。

## 文档入口

- [开发与启动](../../README.md)
- [贡献约定](../../CONTRIBUTING.md)
- [架构文档](../architecture.md)
- [客户端与桌面端](../../01-客户端多端/README.md)
- [客户端开发交接](../../01-客户端多端/docs/DEVELOPMENT_HANDOFF.md)
- [本地真机验收清单](真机本地验收清单.md)
- [发布与回滚手册](发布与回滚手册-v024.md)
- [数据许可核验](数据许可核验-v024.md)
- [历史客户端整合记录](history/client-integration.md)
- [历史 v027 版本说明](history/版本说明-v027.md)
- [迁移与审计资料](../handover/README.md)

带版本和日期的记录反映当时的状态。当前命令和目录以根目录 README 与实际配置为准。

> 目录已按 0–12 层重构；云端已部署的旧版本仍指向历史路径，重新部署前请先确认 `02-接入与安全层/edge-gateway` 与客户端云函数的 GitHub raw 数据路径已同步更新。
