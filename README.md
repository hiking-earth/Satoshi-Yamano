# 山野智途 · AI 路线规划与智能足垫感知平台（MVP）

> 版本：**v0.0.3**（测试版，`v主.预发布.测试` 规则）｜文档版本：v0.3
> 在线体验：<https://shanyezhitu.nanyuai.top>（阿里云香港 ECS + Docker Compose + Caddy 自动 HTTPS）
> 唯一仓库：<https://github.com/hiking-earth/Satoshi-Yamano>（唯一 `main` 分支）

山野智途面向徒步、越野跑、骑行、滑雪、自驾、攀岩与水上七类户外运动，把「去哪条线、带什么、什么时候该调整」变成可解释、可核对的决策。当前 **v0.0.3** 在 v0.0.2 多端重构基础上完成：

- **3D 地球为核心（沿用徒步地球风格）**：复用旧版 `ExploreGlobe.vue` 与 NASA Blue Marble 纹理解算器，深空背景 + 可拖拽/缩放 3D 地球 + 路线锚点；H5 / App / 微信小程序同一套 Canvas 实现（小程序自动降采样）。
- **uni-app 多端 + Tauri 2 桌面端**：Vue 3 + TypeScript + Vite + `@dcloudio/uni-ui` 一套代码；H5 已上线、微信小程序已构建（AppID `wx73248e013d48b534`，沿用徒步地球正式小程序 ID）、桌面端 `01-客户端多端/desktop/` 以 Tauri 2 包裹 H5（本机已产出 `山野智途.app` 与 dmg）。
- **后端 FastAPI + DSH SDK Agent**：Python FastAPI + Pydantic v2 + SQLite；Agent 先由规则工具编排得到确定性结论，摘要层默认走 **DeepSeek Harness Python SDK（DSH）**（服务端禁用全部工具，只做摘要），失败自动回退规则 Agent。
- **用户自定义 OpenAI 兼容模型**：登录后在「账号与多端」页可填写自己的 Base URL / API Key / 模型名；API Key 由 JWT 密钥派生的 Fernet 密钥加密落库、仅返回末 4 位掩码，接口地址做 HTTPS 与 SSRF 校验，支持保存与测试连接；自定义模型优先于平台默认。
- **账号与真实邮箱验证码**：Cloudflare / CloudBase 已移除；FastAPI 提供邮箱验证码注册/登录、密码登录、重置密码、JWT 会话、多端设备管理、注销。线上已配置阿里云邮件推送（发信域名 `shanyezhitu.nanyuai.top`，发信地址 `verify@shanyezhitu.nanyuai.top`，`AUTH_DEV_MODE=0`），真实验证码发信。
- **多端功能分类**：`/api/meta` 与「账号与多端」页展示 H5 / 桌面端 / App / 微信小程序 功能矩阵；前后端记录 `X-Client-Platform`。
- **可解释规划**：稳妥 / 挑战 / 保底撤退三套方案（五维评分）、装备清单缺口与预算、出发检查单、应急卡、Open-Meteo 天气窗口降级、装备账本、足垫特征帧指标演示、行程复盘。

## 技术栈

| 层 | 选型 |
| --- | --- |
| 前端 | uni-app（3.0.0-5020620260917001）+ Vue 3.4 + TypeScript + Vite 5.2 + uni-ui；Canvas 2D 逆正交投影 3D 地球 |
| 桌面端 | Tauri 2（Rust 壳 + 系统 WebView）加载 uni-app H5 构建产物；capabilities 仅 `core:default` |
| 后端 | FastAPI 0.115 + Pydantic 2 + SQLite（标准库 sqlite3）+ httpx + PyJWT + `cryptography` + smtplib |
| Agent / SDK | **DeepSeek Harness（DSH）Python SDK**（vendored 官方源码适配副本 `app/vendor/deepseek_harness`，运行时 `@deepseek-ai/dsh@0.3.0-rc.4`，`sdk-minimal` + 禁用工具补丁）+ 用户自定义 OpenAI 兼容接口（`openai` SDK）+ DashScope/OpenAI 环境变量兜底 + 规则 Agent |
| 数据源 | Open-Meteo 公开天气接口；11 条示例路线档案（须按官方公告复核） |
| 部署 | Docker 多阶段（Node 构建 H5 → Node 安装 DSH CLI → Python 3.12 运行 FastAPI + 托管 H5）+ Caddy 自动 HTTPS，香港 ECS `/opt/shanyezhitu` |

## 快速开始

环境：Node.js ≥ 22.13，Python ≥ 3.12，Rust ≥ 1.77（仅桌面端构建）。详见 `.nvmrc`。

```bash
# 后端（FastAPI）
python3 -m venv .venv && source .venv/bin/activate
pip install -r 03-业务服务集群/backend/requirements.txt
npm run dev:api            # http://127.0.0.1:8000 （/api/docs 可看 OpenAPI）

# 前端（uni-app H5 开发服务器，已代理 /api → :8000）
npm --prefix 01-客户端多端/pc-web install
npm run dev:web            # http://localhost:5173

# 检查与构建
npm run check              # vue-tsc 类型检查 + 后端 pytest（25 项）
npm run build:web          # H5 → 01-客户端多端/pc-web/dist/build/h5
npm run build:mp-weixin    # 微信小程序 → dist/build/mp-weixin（AppID wx73248e013d48b534）
npm run build:desktop      # Tauri 2：构建 H5 → 编译 .app / .dmg（macOS）
```

本地启用 DSH SDK（可选；不配置时 Agent 走规则结论）：

```bash
export DEEPSEEK_API_KEY=sk-xxx        # DeepSeek 官方 key
export DSH_BIN=/path/to/dsh           # 可选：dsh 可执行文件；项目内 npm install @deepseek-ai/dsh 后包装脚本
export DSH_MODEL=deepseek-flash       # 默认 deepseek-flash（reasoning_effort=low，max_tokens=1536）
```

生产运行（同源托管 H5 + API）：见 [`10-部署上架/README.md`](10-部署上架/README.md)，敏感值写入服务器 `10-部署上架/.env`（不入库）。

## 目录结构（0–12 层，保留全部历史命名目录）

```text
00-产品与架构设计/       PRD、架构、边界、版本规范、接口契约、多端矩阵、交接文档、历史 docs/handover
01-客户端多端/pc-web/    uni-app 多端前端（Vue3/TS/Vite/uni-ui + 3D 地球）
01-客户端多端/desktop/   Tauri 2 桌面端（src-tauri Rust 壳 + 图标，复用 ../pc-web H5 产物）
02-接入与安全层/         contracts/openapi-v0.3.yaml；安全头与接入由 FastAPI 中间件实现
03-业务服务集群/backend/ FastAPI 应用：routers / services / data / tests / vendor(DSH SDK) / dsh_patch.yml
04-AI能力层/             Agent 编排、DSH SDK 适配、自定义 OpenAI 模型说明
05-中间件层/             无自建中间件（Caddy + 单进程 FastAPI）
06-存储层/               SQLite（DATA_DIR/shanyezhitu.db，含 user_llm_configs 加密表）与 Docker 数据卷
07-安全与合规/           隐私说明、LLM 密钥加密、邮箱/账号数据边界、安全声明
08-测试与质量/           pytest 25 项 + vue-tsc + H5/小程序双端构建 + Tauri 构建
09-工程化与CI-CD/        CI 工作流说明与工程约定
10-部署上架/             Dockerfile（三阶段含 DSH）、docker-compose.yml、.env.example、Caddyfile、deploy.sh
11-可观测与运维/         /api/health、/api/meta、/api/docs、日志与运维手册
12-运营与迭代闭环/       CHANGELOG(v0.3)、后续迭代计划
```

## 环境变量（不入库）

- **账号发信**：`SMTP_HOST=smtpdm.aliyun.com`、`SMTP_PORT=465`、`SMTP_USER=verify@shanyezhitu.nanyuai.top`、`SMTP_PASSWORD=***`、`SMTP_FROM="山野智途 <verify@shanyezhitu.nanyuai.top>"`、`AUTH_DEV_MODE=0`。
- **Agent 默认模型**：`DEEPSEEK_API_KEY=***`、`DEEPSEEK_BASE_URL=`（默认官方 Anthropic 兼容入口）、`DSH_BIN=/opt/dsh/dsh`、`DSH_HOME=/app/data/dsh-home`、`DSH_MODEL=deepseek-flash`、`DSH_REASONING_EFFORT=low`、`DSH_PROFILE=sdk-minimal`、`DSH_TIMEOUT_SECONDS=45`。
- **可选兜底**：`DASHSCOPE_API_KEY`（通义千问）或 `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL`（OpenAI 兼容）。
- **用户自定义模型**：不落环境变量，登录用户在账号页配置并加密存入 SQLite；`LLM_ALLOW_PRIVATE_BASE_URL=0` 禁止内网/本机地址。

## 复用与精简

- **复用（旧版徒步地球）**：`ExploreGlobe.vue`、`earth-texture-renderer.ts`、`globe-projection.ts`、`globe-input.ts`、`earth-texture.json`、`globe-control.ts`、`shared/design/palette.{json,css}`、历史文档与安全说明。
- **删除（未使用代码）**：旧 React/Vinext 网站、Cloudflare Worker、uni-app 旧多端业务页、旧 `routes.ts`/gear.ts 等；**0–12 层及原命名子目录全部保留**，无内容目录留空并用 `.gitkeep` 占位。
- **存档**：旧版完整代码在仓库标签 `archive/pre-rebuild-20261220`。

## 边界声明

山野智途是出行规划与安全辅助工具，不是导航、专业向导或救援机构；智能足垫是运动辅助与安全提示硬件，**不是医疗器械**。路线开放状态、预约、天气与高风险信息必须由用户出发前向属地管理方、景区和气象部门复核；遇险请第一时间拨打当地救援电话并向同行者求助。详见 [`00-产品与架构设计/boundaries-v0.3.md`](00-产品与架构设计/boundaries-v0.3.md)。
