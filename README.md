# 山野智途 · AI 路线规划与智能足垫感知平台（MVP）

> 版本：**v0.0.2**（测试版，`v主.预发布.测试` 规则）｜文档版本：v0.2
> 在线体验：<https://shanyezhitu.nanyuai.top>（阿里云香港 ECS + Docker Compose + Caddy 自动 HTTPS）
> 唯一仓库：<https://github.com/hiking-earth/Satoshi-Yamano>（唯一 `main` 分支）

山野智途面向徒步、越野跑、骑行、滑雪、自驾、攀岩与水上七类户外运动，把「去哪条线、带什么、什么时候该调整」变成可解释、可核对的决策。本版本按商业企划案完成 **v0.0.2 技术重构**：

- **3D 地球为核心（沿用徒步地球风格）**：复用旧版 `ExploreGlobe.vue` 与 NASA Blue Marble 纹理解算器，深空背景 + 可拖拽/缩放 3D 地球 + 路线锚点；H5 / App / 微信小程序同一套 Canvas 实现（小程序自动降采样）。
- **前端 uni-app 多端**：Vue 3 + TypeScript + Vite + `@dcloudio/uni-ui` 组件库；一份代码构建 H5、桌面端（Tauri 包裹 H5，规划中）、移动 App（app-plus）与微信小程序。
- **后端 FastAPI + Agent**：Python FastAPI + Pydantic v2 + SQLite；Agent 单一智能体按意图调度规则工具，并可选接入 **DashScope SDK / OpenAI SDK** 做自然语言摘要（失败自动回退规则结论）。
- **账号与邮箱验证码迁移到阿里云服务器**：Cloudflare / CloudBase 不再使用；FastAPI 提供邮箱验证码注册/登录、密码登录、重置密码、JWT 会话、多端设备管理、资料修改与注销（SMTP 可配置，未配置时演示模式返回 devCode）。
- **多端功能分类**：`/api/meta` 与「账号与多端」页展示 H5 / 桌面端 / App / 微信小程序 的功能矩阵；前后端记录 `X-Client-Platform`。
- **可解释规划**：稳妥 / 挑战 / 保底撤退三套方案（五维评分）、装备清单缺口与预算、出发检查单、应急卡、Open-Meteo 天气窗口降级、装备账本、足垫特征帧指标演示、行程复盘。

## 技术栈

| 层 | 选型 |
| --- | --- |
| 前端 | uni-app（3.0.0-5020620260917001）+ Vue 3.4 + TypeScript + Vite 5.2 + uni-ui；Canvas 2D 逆正交投影 3D 地球 |
| 后端 | FastAPI 0.115 + Pydantic 2 + SQLite（标准库 sqlite3）+ httpx + PyJWT + smtplib |
| Agent / SDK | 规则 Agent（离线可用）+ `dashscope` SDK（通义千问）+ `openai` SDK（OpenAI 兼容） |
| 数据源 | Open-Meteo 公开天气接口；11 条示例路线档案（须按官方公告复核） |
| 部署 | Docker 多阶段构建（Node 构建 H5 → Python 运行 FastAPI）+ Caddy 自动 HTTPS，香港 ECS `/opt/shanyezhitu` |

## 快速开始

环境：Node.js ≥ 22.13，Python ≥ 3.12（见 `.nvmrc`）。

```bash
# 后端（FastAPI）
python3 -m venv .venv && source .venv/bin/activate
pip install -r 03-业务服务集群/backend/requirements.txt
npm run dev:api            # http://127.0.0.1:8000 （/api/docs 可看 OpenAPI）

# 前端（uni-app H5 开发服务器，已代理 /api → :8000）
npm --prefix 01-客户端多端/pc-web install
npm run dev:web            # http://localhost:5173

# 构建与检查
npm run check              # vue-tsc 类型检查 + 后端 pytest（22 项）
npm run build:web          # H5 → 01-客户端多端/pc-web/dist/build/h5
npm run build:mp-weixin    # 微信小程序 → dist/build/mp-weixin
```

生产运行（同源托管 H5 + API）：

```bash
cd 03-业务服务集群/backend
WEB_DIST=../../01-客户端多端/pc-web/dist/build/h5 uvicorn app.main:app --host 0.0.0.0 --port 3000
```

## 目录结构（0–12 层，保留全部历史命名目录）

```text
00-产品与架构设计/       PRD、架构(v0.2)、边界、版本规范、接口契约、多端矩阵、交接文档、历史 docs/handover
01-客户端多端/pc-web/    uni-app 多端前端（Vue3/TS/Vite/uni-ui + 3D 地球）；其余旧目录保留（空目录 .gitkeep）
02-接入与安全层/         contracts/openapi-v0.3.yaml；安全头与接入由 FastAPI 中间件实现
03-业务服务集群/backend/ FastAPI 应用：routers / services / data / tests
04-AI能力层/             Agent 编排与 SDK 适配说明
05-中间件层/             无自建中间件（Caddy + 单进程 FastAPI）
06-存储层/               SQLite（DATA_DIR/shanyezhitu.db）与 Docker 数据卷
07-安全与合规/           隐私说明、邮箱/账号数据边界、安全声明
08-测试与质量/           pytest 22 项 + vue-tsc + H5/小程序双端构建
09-工程化与CI-CD/        CI 工作流说明与工程约定
10-部署上架/             Dockerfile（多阶段）、docker-compose.yml、Caddyfile、deploy.sh
11-可观测与运维/         /api/health、/api/docs、日志与运维手册
12-运营与迭代闭环/       CHANGELOG(v0.2)、后续迭代计划
```

## 邮箱验证与账号（环境变量）

未配置 SMTP 时默认演示模式（`AUTH_DEV_MODE=1`）：`POST /api/account/verification-code` 返回 `devCode` 供联调；生产请配置并设置 `AUTH_DEV_MODE=0`：

```bash
SMTP_HOST=smtpdm.aliyun.com SMTP_PORT=465 SMTP_USER=noreply@your-domain SMTP_PASSWORD=*** \
SMTP_FROM="山野智途 <noreply@your-domain>" AUTH_DEV_MODE=0 \
DASHSCOPE_API_KEY=***          # 可选：启用通义千问 SDK 摘要
# 或 LLM_API_KEY / LLM_BASE_URL / LLM_MODEL（OpenAI 兼容 SDK）
```

密钥只通过环境变量或本机注入，禁止写入仓库；详见 [`10-部署上架/README.md`](10-部署上架/README.md) 与 [`00-产品与架构设计/HANDOFF-v0.3.md`](00-产品与架构设计/HANDOFF-v0.3.md)。

## 复用与精简

- **复用（旧版徒步地球）**：`ExploreGlobe.vue`、`earth-texture-renderer.ts`、`globe-projection.ts`、`globe-input.ts`、`earth-texture.json`、`globe-control.ts`、`shared/design/palette.{json,css}`、历史文档与安全说明。
- **删除（未使用代码）**：旧 React/Vinext 网站、Cloudflare Worker、uni-app 旧多端业务页、Tauri 桌面实现、旧 `routes.ts`/gear.ts 等已由新版替代；**0–12 层及原命名子目录全部保留**，无内容目录留空并用 `.gitkeep` 占位。
- **存档**：旧版完整代码在仓库标签 `archive/pre-rebuild-20261220`。

## 边界声明

山野智途是出行规划与安全辅助工具，不是导航、专业向导或救援机构；智能足垫是运动辅助与安全提示硬件，**不是医疗器械**。路线开放状态、预约、天气与高风险信息必须由用户出发前向属地管理方、景区和气象部门复核；遇险请第一时间拨打当地救援电话并向同行者求助。详见 [`00-产品与架构设计/boundaries-v0.3.md`](00-产品与架构设计/boundaries-v0.3.md)。
