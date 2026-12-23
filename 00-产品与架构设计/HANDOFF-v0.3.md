# 交接文档（HANDOFF）· v0.3

> 软件版本：`v0.0.3`（测试版）｜文档版本：`v0.3`｜日期：2026-12-21

## 2026-12-22 全端界面升级与发布验收

本轮合并下方本地修订，发布目标为现有 main 与香港 ECS 的 app 服务，保持 v0.0.3。保留山野汽水主题及现有接口，新增跨页动效、路线局部轨迹与海拔联动、模拟足底四区对比。规划入口、导航、筛选、装备、行程和账号共享响应式布局与交互反馈。交付时核对 GitHub 提交、服务器工作目录、线上首页及两个健康接口。

验收记录如下。

- npm run check 通过，含 4 项前端与 26 项后端测试。使用本机 DATA_DIR 隔离测试库。
- npm run build:web、npm run build:mp-weixin 通过。微信编译产物在模拟 Canvas 验证尺寸、纹理绘制与锚点命中。桌面复用相同 H5，npm run build:desktop 以本地 CARGO_TARGET_DIR 构建 app，临时签名后回写既有产物路径并通过 codesign 严格校验。
- Chromium 回归 42 项通过。390 与 1440 像素验证实际锚点命中、海拔起点和方向键。八页分别在 320、375、390、430、768、1024、1280、1440、1920 像素检查，页面未横向溢出。另以本地临时账号验证登录、刷新与昵称，模拟足垫记录验证分区联动。
- 尚需微信真机、原生桌面交互、弱设备帧率及真实邮件链路验收。未发布小程序、桌面安装包，未使用伪造 GPS 回放或实测压力。

### 前一阶段记录

下文“线上未变更”仅指最初的本地修订阶段。

## 2026-12-22 本地界面修订

保留山野汽水主题，首页显示路线档案和来源，删除固定评分、天气与出发结论。首页提交文字会新建本次规划，清除上一份未保存的规划条件。路线详情的「带入规划」仅预填。解析时优先使用明确时长，例如「周末半天」为 4 小时。

手机导航七项同屏，详情操作区位于导航上方。已调整地球占比、窄屏布局与标签对比度，账号入口随会话状态更新。线上未变更。

本机共享盘无法直接启用 SQLite WAL，验证时将 DATA_DIR 指向本机临时目录。npm run check 通过，含 4 项前端单测与 26 项后端测试。H5 和微信小程序构建通过，正式 AppID 不变。Chromium 本地回归 36 项通过，包含横竖布局切换、320px 七个导航入口、详情按钮命中、首页一次提交与刷新防重发。已验证 1440px 鼠标和 390px 模拟触摸选点，以及本地账号登录和刷新后的导航状态。小程序编译产物在模拟 Canvas 上通过投影、绘制和触摸点选检查，还需真机验收。天气使用离线测试模式。

桌面端复用本轮 H5 产物，Rust release 编译完成。共享盘直接封装时写 Info.plist 报错，在本机临时目录以 tauri bundle --bundles app 完成封装并做本机临时签名，回写原有构建位置后逐文件比对并通过 codesign --verify --deep --strict。未安装、未公证，未更新 DMG。

## 1. 本次交付（v0.0.3）

- **答辩演示文稿**：`00-产品与架构设计/山野智途_答辩演示/山野智途_答辩演示.pptx`（18 页 · 16:9 · 12–15 分钟答辩，严格按《答辩PPT生成提示词包》页序，覆盖 01 政策背景 / 02 行业概况 / 03 商业逻辑 / 04 核心技术 / 05 竞品分析 + 06 进展与规划；审核后按反馈将主视觉由荧光绿改为「午夜蓝 · 香槟金 · 冰蓝」并重做 4 张主题配图；政策原文检索自 gov.cn / sport.gov.cn，行业数据引自国家体育总局体育经济司公开报告，无法核实项均保留【需核实】标注）；v3 已对照工作区代码与线上 `/api/meta` 修订 P11/P12/P13（uni-app 3 + FastAPI + Pydantic v2 + SQLite + DSH SDK + Tauri 2、足垫四区与服务端解算、差异化功能按实现状态标注），并同步 P8/P16/P6；同目录新增《演示项目档案_山野智途答辩.md》《风格档案_山野智途.md》。
- **DSH SDK Agent**：`03-业务服务集群/backend/app/services/dsh_runtime.py` 把 DeepSeek Harness Python SDK 官方源码适配副本（`app/vendor/deepseek_harness`，提交 `9e7a0955`，MIT）接入 Agent 摘要层；运行时为 `@deepseek-ai/dsh@0.3.0-rc.4`（Node 22，`--profile sdk-minimal --patch app/dsh_patch.yml`）。
  - `dsh_patch.yml` 禁用 `persistent-bash / persistent-pwsh / tool-fs / terminal-bash / terminal-pwsh / subprocess / pty / jobs / mcp-resources`，DSH 无任何工具调用能力。
  - vendored `client.py` 子进程仅继承最小安全环境变量（PATH/HOME/TMPDIR/代理等），再注入 `DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`DSH_HOME`，不泄露 SMTP/JWT 等后端密钥。
  - 参数：`model=deepseek-flash`、`reasoning_effort=low`、`max_tokens=1536`、`DSH_TIMEOUT_SECONDS=45`、线程信号量并发 2；失败/超时回退规则 Agent 并在 `trace.llm_summarize` 说明原因。
- **用户自定义 OpenAI 兼容 LLM**：账号级配置（`GET/PUT/PATCH/DELETE /api/account/llm`、`POST /api/account/llm/test`）；Fernet 加密（密钥由 JWT secret 派生）存 `user_llm_configs`，仅返回 `sk-…末4位`；`validate_base_url` 强制 HTTPS 公网并阻止 localhost/内网/元数据地址（`LLM_ALLOW_PRIVATE_BASE_URL=0`）；`openai` SDK 调用（`max_tokens=1024`、超时 30s）；自定义配置优先于平台默认，失败直接回退规则 Agent 不改用平台密钥。前端「账号与多端」页新增配置卡片（保存 / 测试连接 / 恢复默认）。
- **真实邮箱验证码**：阿里云邮件推送 DirectMail，新建主发信域名 `shanyezhitu.nanyuai.top`（已验证 DomainStatus=0，MX/SPF/DKIM/DMARC 全通过）与发信地址 `verify@shanyezhitu.nanyuai.top`（MailAddressId 551688），SMTP `smtpdm.aliyun.com:465` SSL；`SMTP_PASSWORD` 通过 `ModifyMailAddress` 设置并写入服务器 `.env`（chmod 600）；线上 `AUTH_DEV_MODE=0`、`smtpConfigured=true`、`devMode=false`，真实验证码发信。
- **恢复 yipu 与主发信域名替换**：因误删已完整恢复 `mail.yipu.nanyuai.top`（DomainId 595886）与发信地址 `noreply@mail.yipu.nanyuai.top`（MailAddressId 551687），重新配置 MX `mx01.dm.aliyun.com`(priority 10)、SPF、DKIM（新生成公钥，选择器 `aliyun-cn-hangzhou._domainkey.mail.yipu`）与 DMARC 记录，域名验证通过并重置可用的 SMTP 密码（记录在本地私有文件 `本地私有/aliyun-directmail-restored.txt`，不入库）；保留 `mail.nanyuai.top` 与 `verify@mail.nanyuai.top` 不动。
- **Tauri 2 桌面端**：`01-客户端多端/desktop/`（Cargo/Tauri/图标/能力清单/README）；加载 `pc-web/dist/build/h5`；Tauri 源自动指向线上 API；本机构建 `山野智途.app`（4.73 MiB）与 `山野智途_0.0.3_aarch64.dmg`（2.5MB，CRC 校验 VALID）。
- **微信小程序**：`manifest.json` 正式 AppID 为 `wx73248e013d48b534`（沿用旧版徒步地球），`npm run build:mp-weixin` 产物 `project.config.json` 已核对为该 AppID。
- **部署**：Dockerfile 三阶段（web-build Node 构建 H5 → dsh-deps Node 安装 DSH CLI → Python 3.12 运行 FastAPI + `/opt/dsh` + H5）；compose 使用 `.env` 注入 SMTP 与 DeepSeek 密钥，挂载 `./data:/app/data`（含 `dsh-home`）；服务器增加 2GB swap（`/etc/fstab` 持久化）。
- **版本与文档**：统一 `v0.0.3`（`VERSION`、根/前端 `package.json`、`manifest.json`、桌面 `package.json`/`Cargo.toml`/`tauri.conf.json`、`/api/health`、`/api/meta`、页面顶栏）；文档 v0.3（PRD/架构/边界/版本/接口契约/OpenAPI v0.3/多端矩阵/隐私/CHANGELOG/各层 README）。

## 2. 环境与访问（不含任何密钥）

| 项 | 值 |
| --- | --- |
| 仓库 | `https://github.com/hiking-earth/Satoshi-Yamano`（仅 `main`，最新 `v0.0.3` 代码提交 `f61568a`） |
| 服务器 | 阿里云香港 ECS `i-j6c4tjbs3135xvk28jmt`，Ubuntu 22.04，2C2G + 2GB swap，`47.238.214.62` |
| 部署目录 | `/opt/shanyezhitu`；数据 `/opt/shanyezhitu/10-部署上架/data`（SQLite、`.jwt_secret`、`dsh-home`、`dsh-workspaces`） |
| 密钥 | `/opt/shanyezhitu/10-部署上架/.env`（chmod 600，不入库；含 `SMTP_PASSWORD`、`DEEPSEEK_API_KEY`） |
| 域名 | `https://shanyezhitu.nanyuai.top`（云解析 A `shanyezhitu` → 47.238.214.62，Caddy 自动 HTTPS） |
| 邮件 | 主发信：`shanyezhitu.nanyuai.top`（已验证）+ `verify@shanyezhitu.nanyuai.top`；恢复：`mail.yipu.nanyuai.top` + `noreply@mail.yipu.nanyuai.top`；保留：`mail.nanyuai.top` + `verify@mail.nanyuai.top`；SMTP `smtpdm.aliyun.com:465`，`AUTH_DEV_MODE=0` |
| Agent | `DEEPSEEK_API_KEY`（.env）、`DSH_BIN=/opt/dsh/dsh`、`DSH_HOME=/app/data/dsh-home`、`DSH_MODEL=deepseek-flash`、`DSH_REASONING_EFFORT=low`、`DSH_PROFILE=sdk-minimal`、`DSH_TIMEOUT_SECONDS=45` |
| 运行时 | Docker Compose：`app`（`10--app` 镜像约 1GB 级，含 Node+DSH+Python)+`caddy:2-alpine` |

## 3. 部署 / 更新

- 服务器 `.env` 位置：`/opt/shanyezhitu/10-部署上架/.env`（参考仓库 `10-部署上架/.env.example`）。
- 更新流程：推送 GitHub `main` → 在服务器备份 `data/` → 拉取新代码并替换目录 → 恢复 `data/` 与 `.env` → `docker compose -f 10-部署上架/docker-compose.yml up -d --build`（本次通过云助手后台脚本 `/opt/deploy-v003.sh` 完成，缓存命中时约 35 秒）。
- 首次/依赖变更构建：DSH CLI `npm install` 约 109 秒（667 packages）；复制 `/opt/dsh` 约 42 秒；需要 2GB swap。

## 4. 验证证据（2026-12-21）

### 本地
- [x] `npm run check`：`vue-tsc --noEmit` 0 错误 + 后端 `pytest` **25 passed**（规划/装备/足垫/账本/账号验证码/多端设备/接口/Agent 22 项 + 自定义 LLM 加密/掩码/测试连接/Agent 生效/SSRF/注销清理 3 项）。
- [x] `npm run build:web` 成功；`npm run build:mp-weixin` 成功，`dist/build/mp-weixin/project.config.json` 的 `appid` 为 `wx73248e013d48b534`；H5 `pages-account-account.*.js` 包含「AI 模型配置」。
- [x] 本地真实 DSH SDK 集成（`DSH_BIN` + DeepSeek key）：`/api/agent/chat` 返回 `mode=dsh-sdk`、`model=deepseek-flash`，trace 含规则工具与 `llm_summarize`；DSH 补丁测试中「请执行 ls /」返回「无工具模式」且 tool 事件为 0。
- [x] 本地伪 OpenAI 服务 pytest 验证自定义模型：保存加密、掩码、`llm/test`、`/api/agent/chat` 与 `/api/plan` 返回 `custom-openai-sdk`。
- [x] Tauri 2 构建：`src-tauri` release 编译通过（1m03s），`山野智途.app` 4.73 MiB；`tsconfig/tauri.conf.json` 版本 0.0.3；dmg 2.5MB `hdiutil verify` 校验 VALID（Tauri 自带 dmg 脚本受本机 grep 兼容问题影响，手动 `hdiutil create` 生成）。

### 线上（https://shanyezhitu.nanyuai.top，实测）
- [x] `/api/health` → `{"status":"ok","name":"山野智途","version":"v0.0.3","stage":"test"}`；首页 200，`<title>山野智途 · 3D 地球路线规划</title>`，主 JS `/assets/index-*.js` 200（约 235KB）。
- [x] `/api/meta` → technology 含 `agent: DeepSeek Harness (DSH) Python SDK`、`desktop: Tauri 2`；`auth: {emailVerification:true, smtpConfigured:true, devMode:false}`；`agent: {engine: DeepSeek Harness Python SDK, sdkVersion: 0.3.0-rc.4, enabled:true, available:true, model: deepseek-flash, reasoningEffort: low, profile: sdk-minimal, deepseekConfigured:true, customLlm:true, sdk:[dsh-sdk, custom-openai-sdk, dashscope-sdk, openai-sdk]}`。
- [x] 容器内 `/opt/dsh/dsh --version` → `0.3.0-rc.4`；`.env` 权限 `-rw-------`。
- [x] 线上真实发信（新主发信地址）：`POST /api/account/verification-code`（`purpose=register`）返回 200 `{sent:true, message:"验证码已发送至邮箱"}` 且**无 `devCode`**；服务器容器内 `smtplib` 登录验证 `verify@shanyezhitu.nanyuai.top`（LOGIN_OK）与 `noreply@mail.yipu.nanyuai.top`（LOGIN_OK）均成功。
- [x] 线上默认 Agent（登录账号）：`POST /api/agent/chat` 返回 200、`mode=dsh-sdk`、`model=deepseek-flash`、`elapsed≈6.5s`，trace 末项「由 dsh-sdk（deepseek-flash）生成摘要，未改变规则结论」；回复含「稳妥方案 嵩山三皇寨—少林寺穿越」并保留规则风险/缺口/天气提示。
- [x] 线上规划：`POST /api/plan` → 3 套方案（香山 100 / 麦理浩径第二段 94 / 莫干山 91），Open-Meteo `weather.available=true`，`ai.mode=dsh-sdk`、`enabled=true`。
- [x] 线上自定义模型：`PUT /api/account/llm`（`https://api.deepseek.com` / `deepseek-flash` / DeepSeek 测试 key）→ 200，掩码 `sk-…78f7`，响应不含明文；`POST /api/account/llm/test` → 200 `{ok:true, reply:"连接成功", latencyMs≈3438}`；`POST /api/agent/chat` → `mode=custom-openai-sdk`、`model=deepseek-flash`；`POST /api/plan` → `ai.mode=custom-openai-sdk`、`enabled=true`；`DELETE /api/account/llm` → 恢复 `default`。
- [x] DirectMail 终态：域名 3 个——`shanyezhitu.nanyuai.top`(595887，已验证)、`mail.yipu.nanyuai.top`(595886，已验证)、`mail.nanyuai.top`(590532，已验证)；发信地址 4 个——`verify@shanyezhitu.nanyuai.top`(551688)、`noreply@mail.yipu.nanyuai.top`(551687)、`noreply@mail.nanyuai.top`(551684)、`verify@mail.nanyuai.top`(545625)；yipu 的 MX/SPF/DKIM/DMARC 记录已全部重新添加并验证通过。

## 5. 已知限制与待办

- **微信小程序**：代码与 AppID 已就绪，需在微信开发者工具导入 `01-客户端多端/pc-web/dist/build/mp-weixin`，在公众平台配置 request 合法域名 `https://shanyezhitu.nanyuai.top` 与隐私协议后真机验收/提审。
- **桌面端**：仅 macOS arm64 已本机构建 `.app`/dmg；Windows/Linux 需在对应系统执行 `npm run build:desktop`；暂未接入自动更新与签名公证。dmg 由 `hdiutil create` 生成（Tauri 内置 dmg 脚本在当前本机环境报告 grep 正则错误，已绕过）。
- **DSH 延迟**：线上自定义 DeepSeek 推理模型首个摘要调用曾耗时 53s（在 90s 前端超时内）；DSH 摘要约 6.5s。后续可增加超时提示/流式输出或评测采样。
- **真实智能足垫**：仍为 `insole-feature-frame-v1` 特征帧协议与确定性模拟，BLE/原始波形/标定参数未接入。
- **路线库**：11 条示例档案，开放状态/天气阈值/来源需逐条官方复核；未登录匿名数据不自动合并到账号。
- **运维**：未建监控/告警/自动备份与 PostgreSQL 迁移；DSH 运行时安装体积约 930MB、镜像约 1GB+，需关注磁盘与内存；服务器密钥仅在 `.env`，请定期轮换 DeepSeek/SMTP 密钥（若泄露需同步更新 `.env` 并重启）。
- **测试账号**：线上保留一个历史测试账号（`live…@shanyezhitu.com`，自定义 LLM 配置已在验证后重置为默认）；无生产用户数据。

## 6. 关键文件索引

- 版本：`VERSION`（`v0.0.3`）、`01-客户端多端/pc-web/src/manifest.json`（AppID `wx73248e013d48b534`）、`01-客户端多端/desktop/src-tauri/tauri.conf.json`
- 前端：`01-客户端多端/pc-web/src/api/http.ts`、`src/pages/account/account.vue`（AI 模型配置）、`src/components/globe/ExploreGlobe.vue`
- 桌面端：`01-客户端多端/desktop/src-tauri/{Cargo.toml,tauri.conf.json,src/main.rs,capabilities/default.json}`；产物 `desktop/src-tauri/target/release/bundle/macos/山野智途.app` 与 `山野智途_0.0.3_aarch64.dmg`
- 后端：`03-业务服务集群/backend/app/{main.py,config.py}`、`app/services/{agent.py,dsh_runtime.py,llm_config.py}`、`app/vendor/deepseek_harness/`、`app/dsh_patch.yml`、`app/routers/account.py`、`tests/test_llm_config.py`
- 契约：`00-产品与架构设计/API-CONTRACTS-v0.3.md`、`02-接入与安全层/contracts/openapi-v0.3.yaml`
- 部署：`10-部署上架/{Dockerfile,docker-compose.yml,.env.example,Caddyfile,deploy.sh}`；`03-业务服务集群/backend/dsh-package.json`
- 文档：`00-产品与架构设计/{PRD,architecture,boundaries,multi-end,versioning,HANDOFF}-v0.3.md`、`12-运营与迭代闭环/CHANGELOG-v0.3.md`

## 7. v4 前端界面升级补完（2026-12-21）

- 并行会话重建的 v4 前端已补完：账号与多端页（pages/account/account.vue）重写为 v4 玻璃卡（桌面左右分栏）+ 已登录资料/设备/多端矩阵/AI 模型配置/危险区；`components/ui/` 薄封装与 `wot-design-uni@1.14.0` 接入；`AppTag` info 映射修复；移动端导航与首页路线胶囊不再被 flex 压缩竖排；修复 trips.vue 乱码与 gear/trips 类型错误。
- 本地验证：`vue-tsc --noEmit` 0 错误；`pytest` 25 passed；H5、mp-weixin 构建成功；Playwright 8 页 × 4 视口无横向溢出、无 pageerror、无自身接口 4xx/5xx；账号注册/登录/LLM 配置掩码与恢复默认/退出流程通过；pytest 使用 `/tmp` 临时虚拟环境运行，未改动项目依赖之外的文件。
- 线上部署：推送 GitHub `main` 后，在 `/opt/shanyezhitu` 执行 `git pull --ff-only`，并用 Docker Compose 重新构建镜像（重建 H5 与 FastAPI 容器），保留 `10-部署上架/.env` 与 `data/`。

## 8. 双地球修复与图标统一（2026-12-21 下午）

- 双地球根因：`ExploreGlobe.vue` 交互预览时在 1024/224 间切换纹理 canvas 分辨率，Safari 下 `uni-canvas` 内层 canvas 未同步恢复导致旧图层残留；已改为 H5 固定 1024 画布 + 离屏 canvas 放大预览，WebKit 实测拖拽/缩放/复位无残影。
- 图标：恢复旧版徒步地球山峦品牌图标（favicon / PWA / 导航栏品牌 / 桌面端图标），并给页头、区块标题、指标卡、按钮、错误态与弹层关闭统一补上本地 uni-icons 图标（离线随包，不请求外链字体）。
- 验证：vue-tsc 0 错误；WebKit 交互实测通过；Chromium 8 页 × 4 视口无溢出、无 pageerror、无自身接口错误；H5 / mp-weixin 构建通过；随本次提交推送并部署到香港 ECS。

## 9. 键盘/历史/未知路由/移动排版/规划计数/缩放/CSP/水合修复（2026-12-21 晚）

- 键盘与语义：`AppNav.vue`（H5 原生 a + aria-current + 移动 active 自动滚入可视区）、`PageShell.vue`（role=main）、`AppButton/AppChip/AppCard/AppModal/AppSheet/DemoPanel`（role/tabindex/Enter-Space/焦点还原）、`popup-focus.ts`（内容区优先聚焦）、`services/a11y.ts`（wot 分段/密码显隐/清除键语义补强）、`styles/index.css`（统一 focus ring、nav-item 与 chip 布局）。
- 路由：`services/nav.ts` 重写为 H5 `pushHash` + `history.state` 深度标记 + `replaceHash` 兜底，`withQuery` 一次编码；`services/route-guard.ts` + `pages/not-found/index.vue` 处理未知 hash（含 query、尾斜杠、旧链接）；`pages/plan/plan.vue` 用 `onShow` 读取 hash query 修复 SPA 复用预填丢失，并显示「已从路线带入」提示。
- 规划计数：`services/plan-copy.ts` + `plan.vue` 按 `options.length` 输出 0 空态 / 1 方案详情 / ≥2 对比 N 套。
- 缩放与 CSP：`index.html` 移除缩放限制与 `<!--app-html-->` 注释；`vite.config.ts` 自托管修正移除 wot 外链 `@font-face` 与 `cdn.dcloud.net.cn` shadow 图；CSP 未放宽。
- 测试：`pc-web/tests/regression.test.mjs`（4 项单测）、`pc-web/tests/regression.e2e.py`（端到端回归）；`package.json` 增加 `test:web` 并接入 `check`。
- 本地证据：`vue-tsc` 0 错误；node 单测 4/4；`pytest` 25 passed（`/tmp` venv）；8 页 × 5 视口零溢出/零 console error/零失败资源；纯键盘全流程、历史前进后退、NotFound、筛选计数、规划 0-3 套、装备空名校验、足垫 seed 42 复现与 -1 拦截、密码显隐保值、缩放与 720×450 弹窗均通过；H5、mp-weixin 构建通过。
- 遗留：本机系统 `python3` 缺 pytest，`npm run check` 最后一步需在已装后端依赖的环境运行；微信小程序需开发者工具真机验收，桌面端安装包需重新执行 `build:desktop` 才带新图标。

## 10. Retina 地球缩小错位修复（2026-12-22 凌晨）

- 现象：Safari Retina 截图中地球只有应有大小一半且偏左上，路线锚点按完整球面绘制，看起来像错位/图片重合。
- 根因：uni-canvas 在 DPR=2 把 canvas backing 放大为 2048×2048，但 `putImageData` 不走 hidpi 坐标补丁，1024×1024 纹理只写入左上 1/4。
- 修复：`ExploreGlobe.vue` H5 纹理层改为 H5 分支自建原生 canvas（`.earth-photo` 容器 + `.earth-photo-native`），backing 固定为 resolution；小程序/App 保留原 canvas。锚点层继续走 uni-canvas（hidpi 补丁按 CSS 坐标缩放正确）。
- 验证：WebKit DPR=2 桌面（1470×830）与 DPR=3 移动（390×844）纹理内容包围盒覆盖整个画布、地球与 pin 均落在中国区域；拖拽/缩放/复位无残影；E2E 回归、8 页 × 5 视口、node 单测全部通过。
## 11. 去除地球边缘蓝色光晕（2026-12-22 01:40）

- `earth-texture-renderer.ts` 去掉外圈大气光晕（`fade²*34` 蓝色 rgba）与球内边缘大气混色（`pow(1-nz,4)*0.42`），只保留地表色×光照与 1px 抗锯齿；`ExploreGlobe.vue` 去掉 `.earth-photo` 的 accent 外发光阴影。
- WebKit DPR=2 复验边缘像素为纯地表色，无蓝圈；E2E、单测、H5/mp-weixin 构建通过。
## 12. 前端重构为风格 B「山野汽水 Alpine Pop」（2026-12-22，未提交待审）

- 完成：`styles/index.css` 全量 B 令牌（沿用 `--he-*`）+ `--ap-*` + 全局覆盖层（圆点奶油底、右上柠檬黄大圆、墨线卡片/胶囊按钮/硬投影、橙色 3px focus ring、wot 浅色映射与 segmented/notice/input 覆盖）；`theme/wot-theme.ts` 浅色；`AppNav.vue` 桌面单行顶栏（品牌/导航/版本与演示胶囊/天气/登录/头像）与手机底部悬浮 nav；首页重写为左 hero + 右天空舞台（云/太阳/山丘 SVG + 贴纸 + 三方案卡 + 当前路线条），手机首页含问候/舞台/推荐路线卡/天气卡；路线库新增 16:9 SVG 山景封面；`plan.vue` 支持首页 `q` 一句话预填。
- 地球：新增 `components/globe/alpine-globe-texture.ts` 程序化扁平贴图；重写 `earth-texture-renderer.ts`（扁平采样+高光+1px 抗锯齿，无星空/大气蓝光）与 `ExploreGlobe.vue`（4px 墨线轮廓、Canvas2D 圆点锚点+选中 1s 脉动光环、大圆白虚线、拖拽惯性、滚轮/双指缩放、点击最近锚点 44px 命中、键盘方向键/+-/0、空闲 4 秒后约 0.05 rad/s 自转、reduced-motion/不可见时暂停、纹理 640/384 与预览 192/144 离屏缓存）；小程序保留 uni-canvas 分支；`globe-input.ts` 命中改为 22px 最近锚点。
- 验证证据：`npx vue-tsc --noEmit` 0 错误；后端 pytest 25 passed（`/tmp/syz-test-venv`）；`npm run build:web` 成功（3.7MB）；`npm run build:mp-weixin` 成功（project.config.json appid=`wx73248e013d48b534`）；node 单测 4/4、E2E 回归全部通过；8 页 × 5 视口（320/360/390/768/1440）零横向溢出、零 pageerror；Chromium 1440 桌面：地球拖拽前后纹理哈希变化（`3726305580→1540389445`）、滚轮放大 286→308px、复位、方向键纹理变化、`+` 缩放至 314px、点击“日月湾”锚点从“嵩山三皇寨—少林寺穿越”切换成功、空闲 5.5s 纹理变化（自转生效）、`reduced_motion=reduce` 下 5.2s 纹理静止；键盘 Tab 焦点环 computed `3px solid rgb(255,107,58)`；墨绿/奶油对比度 14.06:1；截图 `/tmp/syz-b-{index,plan,routes,detail,gear,insole,trips,account}-{1440,390}.png`。
- 已知限制：其余 7 页已完成浅色 B 主题、通用组件与关键控件迁移，但保留 v4 信息架构（未逐页重排为 mock 的专属布局，如规划页三段选项卡大卡、足垫 BI 大卡布局）；首页三方案卡 92/84/78 为视觉示例分（真实评分以规划页后端返回为准）；微信小程序与真机手势需开发者工具/真机复核；未提交/推送、未部署线上。

## 13. v0.4 / v0.5 融合升级：地球即入口 + 多主题 + 论坛/路线/装备库 + Agent 多模态（2026-12-23）

> 软件版本仍为 `v0.0.3`（沿用 v主.预发布.测试 命名；本轮不升版）。规格来源：`docs/v0.4-restructure/requirements-v0.4.md`、`requirements-v0.5-agent-multimodal.md`、`prompt-v0.5-merged.md`。

### 完成项
- **P1 多主题**：`src/theme/themes.ts` 7 套主题注册表（山野汽水 / 夜行荧光 / 晨雾薄荷 ready；落日山脊 / 酸感机能 / 山野杂志 / 泡泡森林 coming 显示敬请期待）；`styles/themes.css` 暗色与薄荷覆盖层；`store/theme.ts` 本地缓存 `syzt_theme` + 登录后 `/api/account/preferences` 同步 + H5 `html[data-theme]`；`wot-theme.ts` 新增 `buildWotTheme(theme)`；『我的』页新主题选择面板与足垫入口；地球贴图（ExploreGlobe 支持外部 z 与主题调色）与 2D 地图（street-canvas 读取 `theme.map`）随主题换色。
- **P2 信息架构**：底栏 5 项（地球 / 规划 / 路线 / 装备 / 论坛）；「路线」三段（路线库 / 我的路线 / 行程，400ms 搜索、筛选、收藏、删除确认、行程新建与 `pages/trip/detail` 复盘）；「规划」精简表单 + 三套方案 + 五维评分 + 折叠面板 + 保存我的路线；「装备」两段（我的装备 / 推荐装备库）；「论坛」列表 / 详情 / 发帖（分类、标签 ≤5、关联路线/装备、医疗宣称与敏感词由后端拦截、举报、评论、点赞、推荐装备帖一键收录）；旧 `pages/trips/trips` 重定向到 `/pages/routes/routes?tab=trips`；路线详情新增「在地球上查看」「收录到我的路线」。
- **P3 地球页**：`pages/index/index` 重写为 MapStage（左/上）+ AgentPanel（右/下），移除全部静态路线名文字与示例卡；`components/map/MapStage.vue` 统一相机：3D z∈[1,5.2] → 2D z∈[6.4,18]（交叉淡入 350ms、回差 6.0）；2D 主题化示意街道图 Canvas（奶油底+公园+水系+橙/黄主干道+纸白支路+墨绿描边+路名+POI+锚点），低缩放 LOD 自适应；右侧贴纸控件（+ / − / 3D·2D / 复位）、左下比例尺与指北针、常驻署名「示意地图 · 非导航用途 · 数据 © OpenStreetMap contributors」；落地镜头 `flyTo` 2.4s（起跳后拉→俯冲到 z=16.2、回弹落定；reduced-motion 350ms 直落）+ 落点卡（查看详情 / 用这条路规划 / 收录到我的路线 / 返回地球）；`window.__mapStage` 调试句柄用于自动化验证；AgentPanel 支持历史恢复、新对话、失败重试、路线/装备/方案卡与地图联动（推荐路线打点并选中首条）；Agent 输入行 `[相机][输入框][麦克风][发送]`。
- **P4 后端与演示层**：SQLite 新表 `user_routes / gear_recommendations / forum_posts / forum_comments / forum_likes / forum_reports / agent_messages / user_preferences`（幂等建表）；新增/扩展 16 个接口（见下）；`services/community.py`、`forum.py`、`gear_search.py`；`agent.py` 新增 `recommend_gear` 意图、`web_search_gear`（tavily/serper 可插拔，未配置/失败回退内置装备库并标注「未联网 · 来自内置装备库」）、响应新增可选 `recommendations{routes[],gear[]}` 与 `mapFocus`，每轮写入对话历史；演示层 `demo-db/demo-client` 新增我的路线 3、推荐装备 6、论坛 8 帖（含评论/点赞）、对话示例与全部新接口/上传仿真。
- **P5 多模态**：`app/services/vision.py`（POST `/api/agent/gear-scan`：multipart 图片 ≤8MB、魔数校验、内存处理、限流 10/min·100/day、并发 2、超时 30s、严格 JSON 归一、类别强制 10 类枚举、低置信提示、错误码 400/413/422/429/502/503）；`app/services/speech.py`（POST `/api/agent/transcribe`：≤5MB、≤60s、白名单 MIME、转写/ chat_audio 双模式、文本清洗与 500 字截断、空结果 422 ASR_NO_SPEECH、限流 10/min·200/day）；`POST /api/gear/bulk` 1–10 件原子入库；`/api/meta.agent.multimodal` 状态（不含密钥）；配置 `VISION_*`、`ASR_*`、`WEB_SEARCH_*` 全部环境变量；前端 `components/agent/{AgentCamera,VoiceInput,GearScanCard,AgentPanel}.vue`（拍照→压缩→预览→识别→可编辑确认卡→勾选入库→对话卡；按住/点击录音、上滑/Esc 取消、转写回填不自动发送；音频/图片不落盘）；装备页「拍照入库」；Tauri `src-tauri/Info.plist` 增加 `NSMicrophoneUsageDescription`。

### 接口与数据表变更
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/routes?q=&activity=&difficulty=&duration=&region=` | 路线库搜索/筛选（无参数保持旧行为） |
| GET/POST | `/api/me/routes` | 我的路线列表（`?source=&q=`）/ 新增（`source` ai/manual/favorite，收藏按库内路线去重） |
| PUT/DELETE | `/api/me/routes/{id}` | 更新 / 删除（按 owner 校验） |
| GET/POST | `/api/gear/recommendations` | 推荐装备库（`?source=&category=&q=`）/ 手动收录（owner+name+category 去重） |
| PUT | `/api/gear/recommendations/{id}` | 状态 active/wishlist/ignored/owned |
| POST | `/api/gear/recommendations/from-post` | 论坛「推荐装备」帖一键收录（需登录） |
| POST | `/api/gear/bulk` | 1–10 件批量入库（整体校验原子写入） |
| GET/POST | `/api/forum/posts` | 列表（category/q/sort/page/pageSize≤50）/ 发帖（登录） |
| GET/PUT/DELETE | `/api/forum/posts/{id}` | 详情（含评论）/ 作者编辑 / 作者删除 |
| POST/DELETE | `/api/forum/posts/{id}/like` | 点赞 / 取消（登录，幂等） |
| GET/POST | `/api/forum/posts/{id}/comments` | 评论列表 / 发表（1–500 字） |
| DELETE | `/api/forum/comments/{id}` | 删除自己的评论 |
| POST | `/api/forum/posts/{id}/report` | 举报（记录原因，不公开） |
| GET/DELETE | `/api/agent/messages` | 当前 owner 最近 50 条对话 / 清空 |
| GET/PUT | `/api/account/preferences` | 读取 / 保存 `{theme}`（7 个合法 id） |
| POST | `/api/agent/chat` | 新增可选 `recommendations{routes[],gear[]}`、`mapFocus`；旧字段不变 |
| POST | `/api/agent/gear-scan` | 拍照识别装备（multipart `image` + 可选 `hint`） |
| POST | `/api/agent/transcribe` | 语音转写（multipart `audio` + `durationMs?`/`platform?`） |

### 验证证据（本地，2026-12-23）
- `npm run check` 等价：`vue-tsc --noEmit` 0 错误；前端单测 `node --test tests/regression.test.mjs` 4/4；后端 `pytest -q` **35 passed**（原 25 + v0.4 5 项 + v0.5 5 项）。
- `uni build` H5 成功（`dist/build/h5`）；`uni build -p mp-weixin` 成功，`project.config.json` appid=`wx73248e013d48b534`。
- Playwright（本机 Chrome headless，1440×900 / 390×844）`tests/v04_smoke.py` **42/42 PASS**：拖拽地球经度 108→83.46；滚轮放大进入 2D `z=10.28` 且 canvas 可见；`flyTo` 2.4s 后 `z=16.2` 出现落点卡；点「返回地球」回 3D；`setZoom(6.4)` 切 2D；Agent 推荐后地图选中首条；8 页关键内容与无横向溢出；装备推荐库分段；主题切夜行荧光（`--he-color-background=#040b08`, `data-mode=dark`）→ 晨雾薄荷并刷新保持，2D 地图底色 `#eaf8f0`；移动端 5 页无溢出；桌面/移动无 pageerror/console error。
- `tests/v05_media_real.py` **6/6 PASS**：未配置视觉/语音模型时相机与语音均给出明确中文错误、重试/手动登记/取消出口，无伪造结果；录音浮层显示波形/计时/取消提示；失败不污染对话。
- `tests/v05_media_demo.py` **12/12 PASS**（演示模式）：识别确认卡 2 件（高置信默认勾选、低置信 0.54 橙框「请核对」默认不勾选）→ 取消勾选后「全部入库（1 件）」→ 完成卡「已入库 1 件装备」→ 对话 gear-scan 卡显示「已入库 1 件」；按住录音→松开转写回填「周末想在北京周边徒步半天，新手，预算 500」且不自动发送；无 pageerror。
- 截图：`%TEMP%\syz-v04\`（01-index-desktop、02-map-2d、03-landing、04-index-agent、05-plan、06~08-routes、09-gear-mine、10-forum、11-account、12-insole、13-gear-recs、14-theme-sheet、15-account-neon、16-index-mint、17~19 相机/语音失败分支、20~22 识别确认/已入库、23~24 录音浮层/转写回填、m01~m05 移动端）。

### 已知限制
- 2D 地图默认使用内置主题化示意街道图（确定性生成，不伪造真实导航数据）；`VITE_MAP_STYLE_URL` 的真实瓦片 MapLibre 适配尚未接入（MapLibre 未列入依赖，按降级方案交付）；微信小程序端 2D 阶段显示降级说明，3D 地球与全部业务页可用（`mp-weixin` 构建通过）。
- 视觉/语音模型需在服务器 `.env` 配置 `VISION_MODEL`/`ASR_MODEL`（及对应密钥）后才启用；当前本地与服务器未配置时按钮可用但点击给出明确不可用提示。拍照识别卡仅在前端对话流展示（`GET /api/agent/messages` 不持久化扫描卡，满足"不落盘图片"红线）。
- 论坛编辑/删除入口：详情页提供评论删除与举报；帖子编辑接口已提供但暂无前端编辑页（发帖/删除自己的帖子可按需补）。
- 行程详情、路线详情等子页在 same-route 查询参数切换时依赖 H5 `onShow` + `hashchange` 兜底（路线页已处理）。

### 13.1 线上补充修复（2026-12-23，commit b0648ff，已部署）
- 移动端地球页改为「一屏固定」布局：`.earth-layout.mobile` 高度 `calc(100vh - 58px)` 且 `overflow: hidden`，舞台 38vh、Agent 面板 `flex:1; min-height:0` 内部滚动，输入行（相机/输入框/麦克风/发送）始终在底部悬浮导航上方可见。
- 装备页 `<AgentCamera hide-trigger>`：移除与顶部「拍照入库」按钮重复的悬浮相机按钮，保留同一识别流程。
- 验证：`vue-tsc` 0 错、前端单测 4/4、H5 与 mp-weixin 重新构建（AppID 仍 `wx73248e013d48b534`）；线上 `https://shanyezhitu.nanyuai.top` 云助手重建容器后 `/api/health` = `v0.0.3`；`tests/v04_smoke.py` 线上 **42/42 PASS**；`tests/v05_prod_check.py` 线上 **6/6 PASS**（移动端输入行 bottom=742 < 底栏 top=770、装备页 cam-btn=0、桌面/移动无 pageerror）。
