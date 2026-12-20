# 交接文档（HANDOFF）· v0.2

> 软件版本：`v0.0.2`（测试版）｜文档版本：`v0.2`｜日期：2026-12-21

## 1. 本次交付（技术栈重构）

- **前端**：`01-客户端多端/pc-web/` 迁移到 **uni-app + Vue 3 + TypeScript + Vite + uni-ui**；一套代码面向 H5 / 桌面端 / App / 微信小程序；构建验证：H5 与微信小程序均通过，vue-tsc 0 错误。
- **3D 地球**：复用旧版徒步地球 `ExploreGlobe.vue` + `earth-texture-renderer.ts` + `globe-projection.ts` + `globe-input.ts` + `earth-texture.json` + 色板；深空 + NASA Blue Marble 球体 + 路线锚点；H5 锚点用原生 Canvas2D（nextTick 后绘制）并修复层级显示。
- **后端**：`03-业务服务集群/backend/` 迁移到 **FastAPI + Pydantic v2 + SQLite**；Cloudflare Workers / CloudBase 业务全部移除并迁移到阿里云香港服务器；接口 camelCase 兼容、Pydantic 校验、统一错误格式、安全头中间件、CORS。
- **账号与邮箱验证**：验证码（注册/登录/重置）、scrypt 密码、JWT（PyJWT）、多端设备管理、退出、重置密码、资料修改、注销；SMTP 通过环境变量配置，未配置时 `AUTH_DEV_MODE=1` 返回 `devCode` 供演示；生产配置 SMTP 后设 `AUTH_DEV_MODE=0`。
- **Agent + SDK**：规则工具编排（意图路由 → 工具 → 确定性草稿），可选 `dashscope` SDK / `openai` SDK 摘要；SDK 失败自动回退；`/api/agent/chat` 返回 `trace`。
- **多端功能分类**：`/api/meta.platforms` 与「账号与多端」页展示四端功能矩阵；`X-Client-Platform` 写入会话。
- **文档 v0.2**：PRD、架构、边界、版本规范、接口契约（Markdown + OpenAPI v0.2）、多端矩阵、隐私、CHANGELOG、HANDOFF；旧目录框架与历史 docs/handover 全部保留。
- **版本**：统一 `v0.0.2`（`VERSION`、根/前端 package.json、manifest.json、`/api/health`、`/api/meta`、页面顶栏）。

## 2. 环境与访问（不含任何密钥）

| 项 | 值 |
| --- | --- |
| 仓库 | `https://github.com/hiking-earth/Satoshi-Yamano`（仅 `main`） |
| 服务器 | 阿里云香港 ECS `i-j6c4tjbs3135xvk28jmt`，Ubuntu 22.04，`47.238.214.62` |
| 部署目录 | `/opt/shanyezhitu`（`git clone` 或 `deploy.sh` 上传；数据卷 `10-部署上架/data` 保留 SQLite） |
| 域名 | `https://shanyezhitu.nanyuai.top`（云解析 A 记录 `shanyezhitu` → 47.238.214.62） |
| 运行时 | Docker Compose：`app`（多阶段：Node 构建 H5 + Python FastAPI 运行）+ `caddy`（自动 HTTPS） |
| 数据库 | `/opt/shanyezhitu/10-部署上架/data/shanyezhitu.db`（SQLite WAL）；JWT 密钥未显式配置时持久化在同目录 `.jwt_secret` |
| 环境变量 | `SMTP_HOST/SMTP_PORT/SMTP_USER/SMTP_PASSWORD/SMTP_FROM/AUTH_DEV_MODE`、`DASHSCOPE_API_KEY/DASHSCOPE_MODEL`、`LLM_API_KEY/LLM_BASE_URL/LLM_MODEL`、`JWT_SECRET`（均在 compose 中注释，密钥不入库） |

## 3. 部署 / 更新

```bash
# 方式 A：本地脚本（SSH 可达服务器）
bash 10-部署上架/deploy.sh

# 方式 B：云助手 / 服务器本机（从 GitHub main 拉取并多阶段重建）
cd /opt && rm -rf shanyezhitu.new && git clone --depth 1 https://github.com/hiking-earth/Satoshi-Yamano.git shanyezhitu.new \
  && (test -d shanyezhitu/10-部署上架/data && rm -rf /opt/syz-data-backup && cp -a shanyezhitu/10-部署上架/data /opt/syz-data-backup || true) \
  && (test -d shanyezhitu && mv shanyezhitu "shanyezhitu.old.$(date +%s)" || true) \
  && mv shanyezhitu.new shanyezhitu \
  && (test -d /opt/syz-data-backup && mkdir -p shanyezhitu/10-部署上架 && cp -a /opt/syz-data-backup shanyezhitu/10-部署上架/data || true) \
  && cd shanyezhitu && docker compose -f 10-部署上架/docker-compose.yml up -d --build
```

## 4. 验证证据

### 本地（2026-12-21）
- [x] 后端 `pytest`：22 passed（规划/装备/足垫/账本/账号验证码/多端设备/注销/接口/Agent）
- [x] 前端 `vue-tsc --noEmit`：0 错误
- [x] `uni build`（H5）成功，产物 `01-客户端多端/pc-web/dist/build/h5`（1.1MB）；`uni build -p mp-weixin` 成功（996KB）
- [x] 无头 Chromium 截图验证：深空背景 + NASA Blue Marble 3D 地球 + 绿/黄/红路线锚点 + 品牌导航 + 底部路线面板；uni-ui 图标显示正常
- [x] 本地 FastAPI 集成：`/api/health` 返回 `v0.0.2`；`/api/meta` 显示 `uni-app + Vue 3 + TypeScript + Vite` 与 `FastAPI + Pydantic + SQLite`、四端矩阵；注册（邮箱验证码）→ 登录 → 创建装备 → 设备列表（h5）→ Agent 规划/足垫工具链全部成功

### 线上（2026-12-21 实测）
- [x] `GET https://shanyezhitu.nanyuai.top/api/health` → `{"status":"ok","name":"山野智途","version":"v0.0.2","stage":"test",...}`
- [x] 首页 `https://shanyezhitu.nanyuai.top/` 返回 200，`<title>山野智途 · 3D 地球路线规划</title>`，JS 资源 `/assets/index-*.js` 返回 200
- [x] `/api/meta` → technology `uni-app + Vue 3 + TypeScript + Vite` / `FastAPI + Pydantic + SQLite`；platforms `h5/desktop/app/mp-weixin`；auth `emailVerification=true, smtpConfigured=false, devMode=true`；agent `dashscopeConfigured=false, openaiConfigured=false, sdk=[dashscope-sdk,openai-sdk]`
- [x] 线上账号链路（演示模式 devCode）：`verification-code` 200 → `register` 201（返回 token/user）→ 创建装备 201（健康等级「建议更换」）→ `/api/account/devices` 200（h5 当前设备）
- [x] 线上 Agent：`POST /api/agent/chat`（嵩山/新手/朋友）→ `mode=rule-agent`，trace 含 parse_brief/search_routes/build_plan/fetch_weather/gear_advice/build_checklist/llm_summarize
- [x] 线上规划：`POST /api/plan`（徒步登山/8h/进阶/朋友）→ 3 套方案（稳妥香山 100、挑战麦理浩径 94、保底莫干山 91），Open-Meteo 实时天气 `available=true`

> 说明：SMTP 尚未配置，账号邮箱验证走演示模式 `devCode`；配置 `SMTP_HOST/...` 并设 `AUTH_DEV_MODE=0` 后即真实发信。LLM 密钥未配置，Agent 使用规则模式；配置 `DASHSCOPE_API_KEY` 或 `LLM_API_KEY` 即启用官方 SDK 摘要。首次 HTTPS 访问若遇短时代理/TLS 报错，重试即可（Caddy 证书与校园网络代理抖动）。

## 5. 已知限制与待办

- 未提供 SMTP 凭据：线上当前为演示模式（`devCode` 返回验证码）；请所有者配置阿里云邮件推送（或企业邮箱 SMTP）后切换 `AUTH_DEV_MODE=0`。
- 未提供 LLM 密钥：Agent 默认规则模式；配置 `DASHSCOPE_API_KEY`（优先）或 `LLM_API_KEY` 即启用官方 SDK 摘要。
- 路线库仍为 11 条示例档案；真实开放状态、天气阈值与来源需逐条官方复核。
- 真实智能足垫 BLE/原始波形/标定硬件尚未接入，当前为特征帧协议 + 确定性模拟。
- 微信小程序需在开发者工具导入 `dist/build/mp-weixin` 并填写正式 AppID；App 端打包需 HBuilderX/云打包环境；桌面端 Tauri 壳待后续接入。
- 软件登录后不会自动合并登录前的匿名数据（匿名数据按 `X-Client-Id` 独立保存）。
- SQLite 单文件适合 MVP 单实例；多实例/高并发前迁移 PostgreSQL，并增加监控告警、自动备份。

## 6. 关键文件索引

- 版本：`VERSION`（`v0.0.2`）、`01-客户端多端/pc-web/src/manifest.json`
- 前端入口：`01-客户端多端/pc-web/src/main.ts`、`App.vue`、`pages.json`；3D 地球：`src/components/globe/ExploreGlobe.vue`
- 后端入口：`03-业务服务集群/backend/app/main.py`；路由：`app/routers/*`；服务：`app/services/*`；测试：`tests/`
- 契约：`02-接入与安全层/contracts/openapi-v0.2.yaml`、`00-产品与架构设计/API-CONTRACTS-v0.2.md`
- 多端矩阵：`00-产品与架构设计/multi-end-v0.2.md`
- 部署：`10-部署上架/{Dockerfile,docker-compose.yml,Caddyfile,deploy.sh}`
