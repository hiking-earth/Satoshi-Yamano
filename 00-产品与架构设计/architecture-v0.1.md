# 山野智途 MVP 总体架构 · v0.1

> 对应软件版本：v0.0.1。架构按 0–12 层组织，每层职责与目录一一对应；当前实现保持“零第三方后端依赖 + 轻量 React 前端”。

## 1. 总体架构图

```text
用户浏览器（PC / 移动端响应式）
        │ HTTPS（Caddy 自动证书）
        ▼
┌──────────────────────── 10-部署上架（香港 ECS 47.238.214.62）───────────────────────┐
│  Caddy 反向代理（shanyezhitu.nanyuai.top → app:3000，安全响应头，gzip）              │
│  Docker Compose：caddy + app（Node 22，零依赖） + 数据卷 ./data                       │
└───────────────────────────────────────┬──────────────────────────────────────────────┘
                                        ▼
02 接入与安全层（进程内 HTTP 接入：安全头、JSON 校验、4MB 限制、SPA 回退、统一错误格式）
                                        ▼
03 业务服务集群（backend）
  ├─ planner.mjs   需求解析 → 条件规范化 → 五维评分 → 稳妥/挑战/保底 → 检查单/应急卡
  ├─ gear.mjs      场景—能力—装备规则 → 清单/缺口/优先级/预算
  ├─ weather.mjs   Open-Meteo 代理（4.5s 超时，10min 缓存，失败降级）
  ├─ insole.mjs    特征帧校验 → BI/压力/触地/冲击/趋势提示 + 确定性模拟
  ├─ ledger.mjs    装备账本成本/健康提示 + 行程复盘报告
  ├─ ai.mjs        可选 LLM 摘要（环境变量，失败回退规则引擎）
  └─ store.mjs     JSON 文件存储（按 X-Client-Id 隔离，原子写入）
                                        ▼
06 存储层（06-存储层/runtime/store.json；生产挂载 /app/data 数据卷）
```

## 2. 0–12 层映射

| 层 | 目录 | 本 MVP 实物 | 状态 |
| --- | --- | --- | --- |
| 0 产品与架构设计 | `00-产品与架构设计/` | PRD、架构、边界、版本、接口契约、交接文档（均 v0.1） | 完整 |
| 1 客户端多端 | `01-客户端多端/pc-web/` | React 19 + TypeScript + Vite SPA：规划/路线库/装备账本/足垫数据/行程报告五视图 | 完整（仅 Web，移动端响应式） |
| 2 接入与安全层 | `02-接入与安全层/` | `contracts/openapi-v0.1.yaml`；实际接入逻辑在 `backend/src/server.mjs`（安全头、校验、错误格式） | 契约 + 内嵌接入 |
| 3 业务服务集群 | `03-业务服务集群/backend/` | 规划、装备、天气、足垫、账本、存储模块与 23 项测试 | 完整（单体） |
| 4 AI 能力层 | `04-AI能力层/README.md` + `backend/src/planner.mjs`/`ai.mjs` | 可解释规则引擎（默认）；可选 LLM 摘要适配（不绕过规则） | 规则引擎 + 可选 LLM |
| 5 中间件层 | `05-中间件层/README.md` | 无自建中间件；MVP 单进程 + JSON 存储 | 无 |
| 6 存储层 | `06-存储层/README.md` | `store.json`（gear/trips/insole），Docker 数据卷 | 文件存储 |
| 7 安全与合规 | `07-安全与合规/` | 隐私与安全边界文档、非医疗器械声明、数据最小化 | 文档 + 代码约束 |
| 8 测试与质量 | `08-测试与质量/README.md` | 后端 `node:test` 23 项；前端 `tsc --noEmit`；CI 工作流 | 单测 + 接口冒烟 + 类型/构建 |
| 9 工程化与 CI/CD | `09-工程化与CI-CD/README.md`、根 `.github/workflows/ci.yml` | 版本/脚本/CI：安装→类型检查→构建→后端测试 | 完整 |
| 10 部署上架 | `10-部署上架/` | Dockerfile、docker-compose.yml、Caddyfile、deploy.sh | 已上线香港 ECS |
| 11 可观测与运维 | `11-可观测与运维/README.md` | `/api/health`、结构化错误日志、Docker 日志、手工验证脚本 | 基础 |
| 12 运营与迭代闭环 | `12-运营与迭代闭环/` | CHANGELOG、后续迭代清单、版本节奏约定 | 文档 |

## 3. 技术选型

| 组件 | 选型 | 理由 |
| --- | --- | --- |
| 前端 | React 19 + TypeScript + Vite 7（无 UI 框架） | 构建快、依赖少、类型契约清晰；自定义 CSS 复用旧版户外色板 |
| 后端 | Node.js 22 原生 `http` + ESM（零第三方依赖） | 无供应链风险、无构建步骤、服务器镜像小、易审计 |
| 规则引擎 | 纯函数模块（planner/gear/insole/ledger） | 可单测、可复现、可解释；安全结论不交给黑盒 |
| AI 增强 | 可选 OpenAI 兼容接口（环境变量） | 默认离线可用；LLM 仅做摘要，失败自动回退 |
| 天气 | Open-Meteo（公开接口） | 免密钥、有明确数据模型；超时与失败显式降级 |
| 存储 | JSON 文件（原子重命名） | MVP 零运维、易迁移；接口抽象便于后续换 SQLite/PG |
| 部署 | Docker Compose + Caddy 2（自动 HTTPS） | HK ECS 已装 Docker；Caddy 自动申请 Let's Encrypt 证书 |
| 域名/DNS | 阿里云云解析 `shanyezhitu.nanyuai.top` A → 47.238.214.62 | 所有者授权账号与密钥配置 |

## 4. 关键数据流

1. **规划**：前端表单/自然语言 → `POST /api/plan` → `normalizeBrief`（解析/校验/追问） → `recommendRoutes`（筛选 + 五维评分 + 角色分配） → `attachOptionDetail`（装备/检查单/应急卡） → `fetchWeatherWindow`（首选方案坐标） → `enrichPlanWithAI`（可选） → JSON 返回。
2. **装备账本**：`GET/POST/PATCH/DELETE /api/gear` → `sanitizeGearInput` → `store` → `enrichGear`（成本/健康阈值）。
3. **行程复盘**：规划页保存 → `POST /api/trips` → 补充实际数据 `PATCH` → `buildTripReport`。
4. **足垫演示**：`POST /api/insole/simulate` → 确定性帧生成 → `computeInsoleMetrics` → `store`；真实设备未来走 `POST /api/insole/sessions`（帧协议不变）。
5. **存储**：所有写操作先写 `<store>.tmp` 再原子重命名；数据按 `X-Client-Id` 隔离。

## 5. 旧版代码复用与删除

| 处理 | 内容 |
| --- | --- |
| **复用** | 深色户外色板（`#01030a` 背景、`#050c12` 面板、`#b8f36b` 强调绿、`#ffd166` 警示等）；保守装备规则思路（季节/高海拔/风险叠加、租赁替代）；路线来源/核验日期/不确定项展示模式；README 与免责边界写法 |
| **删除（仅未使用代码）** | 3D 地球/MapLibre/Vinext/Cloudflare Workers、uni-app 多端、Tauri 桌面、CloudBase 云函数、6,000+ 路线快照等未使用代码；**保留 0–12 层及全部原命名子目录骨架**，无内容的目录留空并以 `.gitkeep` 占位（涉及 `app`、`desktop`、`shared`、`scripts`、`docs`、`domain-data`、`database`、`edge-gateway`、`static-fallback` 等） |
| **保留资料** | `00-产品与架构设计/docs`、`handover`、`01-客户端多端/docs` 历史文档；`01-客户端多端/shared/design/palette.json` 设计 Token；`.github/SECURITY.md` 安全说明 |
| **保留存档** | 旧版完整代码在远端标签 `archive/pre-rebuild-20261220`（重构前 0–12 结构提交 `f03e04e` 在重写 main 前亦可从 reflog/历史找回） |

## 6. 演进路径

1. **接入层**：拆出独立 BFF/网关进程（限流、请求 ID、结构化访问日志）或继续在 Node 内按模块组织。
2. **存储**：`JsonStore` 接口不变，替换为 SQLite（单文件持久化，适合 2C2G 服务器）→ 后续 PostgreSQL。
3. **AI 层**：接入真实 LLM 时保留规则校验前置；增加 RAG 知识库（路线/装备/官方公告）并做引用来源与回归评测。
4. **客户端**：在 Web MVP 稳定后评估微信小程序（复用同一套 API 契约与规则引擎）。
5. **硬件接入**：实现鞋垫 BLE 特征帧/事件帧/原始波形协议与手机端 SDK；当前 `insole.mjs` 的特征帧结构即接口雏形。
