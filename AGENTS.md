# 开发约定与 AI 行为边界（AGENTS.md）

## 仓库与分支（硬约束）

- **唯一仓库**：`hiking-earth/Satoshi-Yamano`；**唯一分支**：`main`。
- **禁止 AI 未经所有者明确确认创建任何新仓库、新的远程仓库、新的分支、tag、fork 或第二份 clone/worktree。**
- 禁止擅自修改远程地址、重写已发布历史、删除远端标签或开启新的部署目标。
- 例外：所有者在本轮对话中已明确要求的推送/部署目标，按明确范围执行。

## 目录结构保护

- **禁止删除已有目录骨架**（0–12 层及原命名子目录）；只删除不用的代码/接口/类型/组件/重复实现。
- 无内容的目录保留空白并用 0 字节 `.gitkeep` 占位，不得擅自重命名或移除文件夹。
- 新文件必须归入对应层：前端在 `01-客户端多端/pc-web/src/`，后端在 `03-业务服务集群/backend/app/`，契约在 `02-接入与安全层/contracts/`，部署在 `10-部署上架/`，文档在 `00-产品与架构设计/`。

## 技术栈约定（v0.0.3 起）

- **前端**：uni-app + Vue 3 + TypeScript + Vite + `@dcloudio/uni-ui`；面向 H5 / 桌面端（Tauri 壳）/ 移动 App / 微信小程序同一套代码构建；禁止改回单一端框架。
- **3D 地球**：保持以 3D 地球为核心入口，沿用旧版徒步地球视觉风格（深空背景 / `#b8f36b` 强调绿 / 玻璃面板 / NASA Blue Marble 纹理）；复用 `components/globe/ExploreGlobe.vue`，H5 锚点绘制与小程序 Canvas 兼容需同时验证。
- **后端**：FastAPI + Pydantic v2 + SQLite；业务逻辑放在 `app/services/`，路由放在 `app/routers/`；接口字段统一 camelCase（Pydantic alias）。
- **Agent / DSH SDK**：后端 Agent 摘要层默认使用 **DeepSeek Harness Python SDK**（`app/vendor/deepseek_harness` 官方源码适配副本 + npm `@deepseek-ai/dsh` 运行时，固定版本见 `dsh-package.json`）；必须保持 `dsh_patch.yml` 禁用 shell/文件/子进程工具，DSH 只做规则结果摘要，不得赋予其执行命令或访问服务器文件的能力。
- **自定义 LLM**：用户自定义 OpenAI 兼容接口由 `openai` SDK 调用；API Key 必须用 Fernet 加密落库并仅掩码返回；`baseUrl` 必须经过 HTTPS 与内网/SSRF 校验；默认禁止 `LLM_ALLOW_PRIVATE_BASE_URL=1` 进入生产。
- **SDK 优先**：其余 LLM 兜底使用官方 SDK（`dashscope`、`openai`），HTTP 使用 `httpx`，JWT 使用 `PyJWT`，邮件使用标准库 `smtplib`；不要手写已有成熟 SDK 的协议实现。
- **桌面端**：`01-客户端多端/desktop/` 使用 Tauri 2 包裹 uni-app H5，不重复实现业务页面；Tauri 源下统一走线上 API（可用 `VITE_API_BASE` 覆盖），capabilities 仅保留 `core:default`。
- **跨端兼容**：微信小程序 `wx.request` 不支持 PATCH，写接口统一使用 `PUT`（后端同时兼容 PATCH/PUT）；避免依赖 DOM 的代码，H5 专属代码用条件编译节点包裹。
- **账号**：邮箱验证码 + 密码登录 + JWT 会话（多端设备管理）；生产必须通过服务器 `.env` 配置 SMTP 并关闭 `AUTH_DEV_MODE`；`.env` 与密钥禁止入库。
- **小程序**：正式 AppID 沿用徒步地球 `wx73248e013d48b534`（`manifest.json`），不得改成其他未确认 AppID。

## 代码规范

- 所有代码文件（`.ts`、`.vue`、`.py`、`.css`、`.mjs` 等）开头必须包含一段**中文概述注释**，说明文件职责与边界。
- 重要逻辑（评分规则、安全阈值、数据解算公式、邮箱验证码/令牌逻辑、部署步骤）必须写中文注释说明“为什么”和边界条件。
- 删除或重构后清理不再使用的接口、类型、样式与文档，保持仓库精简。

## 版本号（统一）

- 软件版本格式 `v主.预发布.测试`；第一位正式版、第二位预发布版、第三位测试版；当前所有版本为测试版 `v0.0.x`。
- 版本号唯一来源为根目录 `VERSION`，同步更新根/前端/后端 `package.json` 的 `version`、`manifest.json` 的 `versionName`，并确保 `/api/health`、`/api/meta` 与页面顶栏一致。
- 文档版本从 v0 开始（当前 v0.3）；重要变更同步更新 `00-产品与架构设计/` 下架构、契约、交接文档与 `12-运营与迭代闭环/CHANGELOG-v0.3.md`。

## 安全与产品边界

- 足垫指标（步态、左右平衡、疲劳趋势、冲击等）**不是医疗器械**，不得使用诊断、治疗、预防、保命等表述。
- 平台不是导航、专业向导或救援机构；推荐与提示必须展示数据来源、更新时间、不确定项与适用边界。
- 装备必需项、安全提示与天气阈值由规则引擎兜底，LLM 只能做摘要，不得绕过规则或新增未校验结论。
- 路线开放状态、预约与天气须提示向官方复核；演示路线不等于实时官方数据。
- 账号与邮箱数据按最小必要收集；密码使用 scrypt 哈希，验证码只存 HMAC 摘要；保护用户会话与设备列表。

## 交付检查

- 修改后至少执行：`npm run check`（vue-tsc + FastAPI pytest 25 项）与 `npm run build:web`、`npm run build:mp-weixin`（涉及桌面端时 `npm run build:desktop`）；涉及部署时按 `10-部署上架/README.md` 更新并验证线上 `/api/health` 与 `/api/meta`。
- 每次重要交付更新 `00-产品与架构设计/HANDOFF-v0.3.md`，记录已完成、未完成与验证证据。
