# 变更日志（CHANGELOG）· 文档 v0.3

## v0.0.3（2026-12-21，测试版）

### 新增与变更
- **DSH SDK Agent**：后端摘要层改为 DeepSeek Harness Python SDK（官方源码适配副本 `app/vendor/deepseek_harness` 固定提交 `9e7a0955` + npm `@deepseek-ai/dsh@0.3.0-rc.4`）；`dsh_runtime.py` 以 `sdk-minimal` + `dsh_patch.yml` 禁用 shell/文件/子进程/终端/MCP 等全部工具，只做规则结论摘要；子进程仅继承最小安全环境变量；并发上限 2、超时 40 秒，失败回退规则 Agent。
- **用户自定义 LLM**：新增账号级 OpenAI 兼容接口配置（`GET/PUT/PATCH/DELETE /api/account/llm`、`POST /api/account/llm/test`），Fernet 加密密钥、掩码返回、SSRF/HTTPS 校验；Agent 对话与规划摘要优先使用自定义模型；前端「账号与多端」页新增配置卡片。
- **真实邮箱发信**：线上启用阿里云邮件推送 DirectMail，新建主发信域名 `shanyezhitu.nanyuai.top`（已验证 MX/SPF/DKIM/DMARC）与发信地址 `verify@shanyezhitu.nanyuai.top`，`smtpdm.aliyun.com:465` SSL，设置 `AUTH_DEV_MODE=0`，真实验证码发信；`mail.yipu.nanyuai.top` 与 `noreply@mail.yipu.nanyuai.top` 恢复原状（重新配置 DNS 与 SMTP 密码），`mail.nanyuai.top` 保留。
- **Tauri 2 桌面端**：新增 `01-客户端多端/desktop/`（Cargo/Tauri 配置/自动图标/能力清单），加载 uni-app H5 构建产物，Tauri 源自动指向线上 API；本机构建 `山野智途.app`（4.7MB）与 `山野智途_0.0.3_aarch64.dmg`（2.5MB，hdiutil 校验通过）。
- **微信小程序 AppID**：`manifest.json` 填入沿用徒步地球的正式 AppID `wx73248e013d48b534`，重新构建 `mp-weixin` 产物。
- **部署**：Dockerfile 改为三阶段（Node 构建 H5 → Node 安装 DSH CLI → Python 3.12 运行时）；compose 支持 `.env` 注入 SMTP 与 DeepSeek 密钥，保留 `data/` 与 `.env`；服务器增加 2GB swap。
- **测试**：pytest 由 22 项增至 25 项（新增自定义 LLM 加密/掩码/测试连接/Agent 生效/SSRF 校验/注销清理）；vue-tsc 0 错误；H5、微信小程序、Tauri 构建通过。
- **文档**：全部升级为 v0.3 / v0.0.3，补充架构、边界、隐私、契约（Markdown + OpenAPI v0.3）、多端矩阵与 HANDOFF 线上证据。

## v0.0.3 · v4 前端界面升级补完（2026-12-21，测试版）

### 前端（不发版，版本号保持 v0.0.3）
- 引入白名单组件库 `wot-design-uni@1.14.0`（MIT），`pages.json` 合并 easycom 规则，深色主题映射集中 `theme/wot-theme.ts`；新增 `components/ui/` 薄封装（PageShell/PageHeader/AppCard/AppButton/AppTag/AppNotice/AppChip/AppModal/AppSkeleton/AppEmpty/AppError/DataTable/ProgressBar 等）。
- 8 页按 v4「深空徒步 · 野外仪表盘」重写：首页 3D 地球舞台 + 悬浮 HUD/Dock、规划三方案/检查单/应急卡/Agent、路线库筛选与详情、装备账本、足垫数据、行程复盘；补完账号与多端页（居中玻璃卡登录/注册/重置、验证码 60s 本地持久倒计时、`devCode` 仅 devMode 显示、设备管理与下线确认、多端矩阵、AI 模型配置掩码/测试/恢复默认、危险区折叠注销）。
- 交互与健壮性：请求单飞与过期响应丢弃、条件修改提示、401 全局单次提示、剪贴板失败降级、模态焦点管理与 Esc/脏检查、页面状态单例保留；修复 trips 模板乱码、gear/trips 类型错误、AppTag `info` 映射导致的控制台报错，以及移动端导航/路线胶囊 flex 收缩导致文字竖排的问题。
- 验证（本地无头 Chromium，8 页 × 4 视口 1440/1024/390/360）：零横向溢出、零 pageerror、零自身接口 4xx/5xx；账号注册→设备→LLM `http://` 拒绝→合法保存仅显示 `sk-…末4`→恢复默认→退出全流程通过；`vue-tsc` 0 错误、`pytest` 25 passed、H5 1.38MB / mp-weixin 1.22MB 构建完成（主包 <2MB）。

## v0.0.3 · 地球双影修复与徒步地球图标统一（2026-12-21，测试版）

### 修复与图标
- **Safari 双地球修复**：根因是 `ExploreGlobe.vue` 在拖拽/缩放预览时动态切换纹理 canvas 像素尺寸（1024↔224），`uni-canvas` 内层 canvas 在 Safari 下未同步恢复，旧图层残留形成左上角小地球或拉伸矩形。现 H5 纹理画布固定为 1024px，预览帧改由离屏 canvas 放大绘制，不再改动 canvas 宽高；小程序/App 保留原 uni Canvas 路径。
- **恢复旧版徒步地球图标**：从旧版徒步地球仓库取回山峦+轨迹品牌图标，用于 H5 favicon / PWA 图标（`/static/favicon.svg`、`/static/icon-192.png`、`/static/icon-512.png`）、网页导航栏品牌图标（`AppNav.vue`）以及桌面端应用图标（`desktop/src-tauri/icons` 全量重生成）。
- **全站图标补全**：`PageHeader` 增加页头图标、`SectionTitle` 增加区块图标、`MetricTile` 增加指标图标、`AppButton` 增加本地 `uni-icons` 图标槽；导航、首页快捷入口/缩放按钮、各页主次按钮、Agent 输入与操作按钮、错误态/弹层关闭按钮统一使用随包本地图标字体，不再依赖 `wd-icon` 外链字体。
- **验证**：`vue-tsc` 0 错误；WebKit 拖拽/缩放/复位后纹理 canvas 恒为 1024×1024 且无残影、无 pageerror；Chromium 8 页 × 4 视口无横向溢出、无自身接口错误；H5 与 mp-weixin 构建通过。

## v0.0.2（2026-12-21，测试版）

### 技术栈重构
- 前端由 React/Vite 迁移为 **uni-app + Vue 3 + TypeScript + Vite + uni-ui**，一套代码支撑 H5 / 桌面端（规划）/ App / 微信小程序；H5 与微信小程序构建均通过。
- 复用旧版徒步地球 3D 地球实现（ExploreGlobe + 地球纹理解算器 + 投影/输入/缩放控制 + palette），深空 3D 地球成为首页核心；H5 锚点改用原生 Canvas2D 并修复层级。
- 后端由 Node 迁移为 **FastAPI + Pydantic v2 + SQLite**；接口保持 camelCase 契约并新增统一安全头、异常格式、CORS、`X-Request-Id`；同时兼容 PUT/PATCH。
- Cloudflare / CloudBase 业务移除并迁移至阿里云香港 ECS；部署改为多阶段 Docker（Node 构建 H5 → Python 运行 FastAPI）+ Caddy。
- 账号体系迁移到自有后端：邮箱验证码注册/登录/重置、密码登录、scrypt 哈希、JWT 会话、多端设备管理与注销；SMTP 环境变量配置，演示模式 devCode。
- 后端 Agent：规则工具编排 + DashScope SDK / OpenAI SDK 可选摘要，超时/失败自动回退规则 Agent；`/api/agent/chat` 返回工具 trace。
- 新增多端功能矩阵（`/api/meta.platforms` + 账号页展示）与前后端平台标识。
- 文档升级 v0.2：架构、接口契约（Markdown + OpenAPI v0.2）、多端矩阵、交接、隐私说明。
- 验证：FastAPI pytest 22 项通过；vue-tsc 0 错误；H5 构建与小程序构建成功；无头 Chromium 截图确认 3D 地球与锚点渲染；线上部署验证见 HANDOFF。

## v0.0.1（2026-12-20，测试版）

### 新增
- 依据商业企划案重建山野智途最小 MVP：React 19 + TypeScript + Vite 前端，Node 22 零依赖后端。
- 可解释规划引擎：自然语言/表单需求建模 → 追问补全 → 五维评分 → 稳妥/挑战/保底三套方案（依据、风险、不确定项、来源、更新时间）。
- 装备匹配规则：必备/建议/可选清单、已有装备复用、缺口优先级、预算区间、租赁替代。
- 出发前检查单（10 项，可勾选）与应急卡片（可复制）。
- 天气窗口：Open-Meteo 7 天预报 + 阈值风险提示 + 失败降级。
- 装备账本：成本指标（次均/每公里）与健康/更换阈值提示。
- 足垫数据页：`insole-feature-frame-v1` 特征帧协议、确定性模拟、BI/压力分区/触地/冲击/趋势提示（非医疗器械声明）。
- 行程与复盘：保存方案、补充实际数据与反馈、生成对比报告。
- 文档体系（v0.1）：PRD、架构、边界、版本规范、接口契约（Markdown + OpenAPI 3.1）、交接文档、隐私说明、各层 README。
- 部署：Docker Compose + Caddy 自动 HTTPS，上线 `https://shanyezhitu.nanyuai.top`（香港 ECS）。

### 变更 / 精简
- 旧版「徒步地球」完整应用从当前 `main` 移除（保留于远端标签 `archive/pre-rebuild-20261220`）；仅复用其深色户外色板与保守装备规则思路。
- 仓库由 6,059 个文件精简为约 60 个文件。

### 验证
- 后端 `node --test`：23 项通过（规划/装备/足垫/账本/接口）。
- 前端 `tsc --noEmit` 与 Vite 生产构建通过。
- 线上 `https://shanyezhitu.nanyuai.top` 实测：`/api/health` 返回 `v0.0.1`、首页 200、`POST /api/plan` 返回 3 套方案且 Open-Meteo 天气可用、HTTPS 证书有效（详见 HANDOFF）。
