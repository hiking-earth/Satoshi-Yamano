# 交接文档（HANDOFF）· v0.3

> 软件版本：`v0.0.3`（测试版）｜文档版本：`v0.3`｜日期：2026-12-21

## 官网 AI 首页与五项导航 · 本地预览

- 基于 c6e4f8a3，修改前核对官网入口脚本、首页脚本和全局样式的 SHA-256，均与本地构建一致。预览地址为 http://127.0.0.1:18736/#/pages/index/index 。保留 v0.0.3，未部署。
- 共享导航固定在桌面顶部及手机底部，账号从头像进入。规划面板复用 AI 和手动模式，通过原有详情接口定位公共路线。推荐区在首屏下方，示例轨迹和模拟街区仅用于行前预览。
- npm run check 通过类型检查、前端 4 项和后端 40 项。H5、微信小程序构建通过。Edge 验证千岛湖骑行、香山与莫干山切换、草稿、仅装备回复、点击球面、返回地球、账户登录退出与导航滚动。
- 验收资料保留于本地参考资料/官网AI导航验收。论坛长列表与软键盘高度采用浏览器模拟。微信真机 Canvas、原生软键盘及线上账号未验证。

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

## 14. v0.6 / v0.7 融合：新增可切换主题「留白 Air White」（M1，2026-12-23 本地）

> 软件版本仍为 `v0.0.3`。按所有者指示「按照第七版的走」：v0.6 的「接入第二可切换主题」框架由 v0.7 选定的 M1 留白（`air-white`）承接，v0.6 候选 T1–T5 未加入；总数 8 套（4 ready：山野汽水 / 夜行荧光 / 晨雾薄荷 / 留白；4 coming 不变），默认仍 `alpine-pop`。

### 完成项
- **令牌**：`src/types.ts` ThemeId 增 `air-white`；`src/theme/themes.ts` 增留白条目（tokens `#F5F5F7/#FFFFFF/#1D1D1F/#6E6E73/#2E9E6B/#B26A24`，globe 海洋 `#DFF2FF→#6BA9DD`、陆地 `#C9EFC9→#5FB987`、陆缘 `#A8DFB4`、白色细网，map `#F2F2F7` 底 + `#BFE0F7` 水系 + `#D6EBD8` 公园 + 白路/`#FFE3A8` 主干高亮 + `#D8D8DE` 路缘 + 绿色 POI）。
- **换肤覆盖**：`src/styles/themes.css` 追加 `[data-theme="air-white"]` 变量块与组件覆盖（雾白底/纯白卡片/发丝线/柔和投影/毛玻璃胶囊；暗色装饰圆移除、点阵取消；桌面白色毛玻璃导航胶囊 + 选中白底投影；移动端毛玻璃底栏 + 淡绿选中；石墨主按钮/白底次按钮/绿色文本按钮；分段/输入/弹窗/Toast/空态/主题选择器/地球舞台/地球控件/落点卡/2D 地图控件/Agent 面板/对话卡/相机语音弹层；路线卡封面插画白线淡彩）。
- **wot**：`src/theme/wot-theme.ts` `buildWotTheme` 增 air-white 浅色映射（主色山野绿、石墨主按钮、白弹窗/浅灰输入、圆角/描边发丝线）。
- **地球**：`alpine-globe-texture.ts` / `earth-texture-renderer.ts` 接受主题 `globe` 调色板（缓存键含 themeId）；`ExploreGlobe.vue` 随 `currentTheme().id` 重绘，air-white 用柔和海陆渐变 + 浅色陆缘 + 白色淡经纬 + 绿色锚点白边，选中为静态柔环（不无限呼吸）；既有三套 ready 主题走原分支不回归。`agent` 面板/地图截图已核对。
- **2D 街道图**：`MapStage`/`street-canvas.ts` 原有 `currentTheme().map` 自动生效（雾白底/浅蓝水系/淡绿公园/白路+暖黄主干/浅灰路缘/绿色 POI）；未改 3D↔2D 阈值、落地镜头与地图交互。
- **持久化与同步**：本地缓存 `syzt_theme` 即时保存；后端 `services/community.py` THEME_IDS 与演示层 `demo-client.ts` 白名单加入 `air-white`，`GET/PUT /api/account/preferences` 可存 `air-white`；`tests/test_v04.py` 补断言。
- **对比度收口**：正文 `#1D1D1F` on `#F5F5F7` 15.46:1；次要 `#6E6E73` on `#F5F5F7` 4.66:1 / on `#F2F2F7` 4.54:1；白字 on 深绿填充 `#1F7A52` 5.30:1；淡绿底文字 `#145C3B` on `#E9F2EE` 7.01:1；淡橙底 `#8A5216` on `#FFF4E5` 5.86:1；焦点环 `rgba(46,158,107,.6)` 3px；所有校正均未改变布局几何（边框以同宽 transparent + inset hairline 叠加）。
- **测试脚本**：`pc-web/tests/v07_air_white.py`（新增主题交互/持久化/还原、对比度审计、地球 canvas 指纹与 2D 地图像素变化、双主题几何 rect 对比、双端截图、reduced-motion）。

### 验证证据（本地，2026-12-23）
- `vue-tsc --noEmit` 0 错；前端单测 4/4；后端 `pytest -q` **35 passed**（新增 air-white preferences 校验）。
- `uni build` H5 成功（`dist/build/h5/assets/index-Cmj5T_m5.js` / `index-C2jIo1hM.css`）；`uni build -p mp-weixin` 成功，`project.config.json` appid=`wx73248e013d48b534`。
- `tests/v07_air_white.py` **28/28 PASS**：主题面板 8 张卡含「留白 Air White」；点击后 `data-theme=air-white`、`--he-color-background=#f5f5f7`、`--he-color-panel=#ffffff`、`color-scheme: light`、`localStorage.syzt_theme=air-white`、刷新保持；切回山野汽水恢复 `#f6f1e3`；8 页对比度审计 0 失败；地球贴图 canvas 指纹 `alpine 10e47509:427450 → air ae73a9dc:412738`；2D 地图中心像素 `191,233,247 → 191,224,247`、`z=8` 一致；布局关键元素 rect 差 ≤1px（含 7 项底栏几何不变）；移动端 7 页无横向溢出；reduced-motion 过渡 0s；全程无 pageerror/console error。
- `tests/v04_smoke.py` 回归 **44/44 PASS**（主题面板断言更新为 8 套含留白）。
- 对比截图：`%TEMP%\syz-v07-air\`（`alpine-*` 与 `air-*` 桌面 1440×900 / 移动 390×844：index3d、map2d、plan、routes、gear、forum、account、theme-sheet、insole、detail）。人工检查：首页/地球/2D 地图/规划/路线/装备/论坛/账号与多端/足垫/详情均为雾白+纯白卡+发丝线+山野绿单点，无奶油底/粗墨线/硬偏移投影残留（默认主题截图保持原样）。

### 已知限制
- 未新增 v0.6 候选 T1–T5；如需其中某套另加一组同名主题条目即可。
- 路线封面与空态为 CSS 覆盖调色（未改模板结构）；AI 生图插画未替换为位图。
- 本地改动未提交/未推送；线上服务器仍为回退版本 `8c4f6a8`。

## 15. v0.8 融合升级：Agent 迁入规划 · 路线/装备三库对称 · 足垫多运动 · 我的统一设置 · 首页推荐（2026-12-24 本地）

> 软件版本仍为 `v0.0.3`（沿用命名规则）。规格来源：`prompt-v0.8-agent-plan.md`、`docs/v0.8-restructure/scan-report-v0.8.md`。本地实现未提交/未推送，线上服务器仍为回退版本 `8c4f6a8`。

### P1 首页（pages/index/index）
- 彻底移除 Agent 对话（AgentPanel/示例提问/输入行/相机麦克风/语音提示）与旧聊天文案；首页只保留地球舞台 + 两组推荐卡片。
- 桌面：左地球（MapStage）+ 右侧 400px 推荐栏（路线推荐 3 张 + 装备推荐 3 张）；移动：顶部地球 42vh，下方推荐纵向滚动，首屏可见路线卡开头；底栏 7 项保持（地球/规划/路线/装备/足垫/论坛/我的）。
- 路线推荐来自 `GET /api/routes/recommended` 当季前 3：名次/名称/运动/地区/里程/爬升/耗时/难度/风险/最佳季节标签/综合分/季节理由/来源与更新时间/不确定提示；操作：查看详情 / 在地球上查看（落地镜头）/ 去规划（`plan?mode=ai&routeName&activity`）。
- 装备推荐优先 `GET /api/gear/recommendations` 有效项前 3，为空回退公共装备库前 3：名称/品类/参考价区间/理由/来源徽标/抓取时间/不确定项；操作：加入我的装备（类别映射后写入台账，标已加入）/想买（写入推荐装备 wishlist）/查看详情（跳装备页推荐段）。
- 地球锚点默认改为当季推荐前 3 个带有效经纬度点；另支持 `?focusRouteId=` 与自定义坐标 `?focusLat=&focusLon=&focusName=`（我的路线登记点在地球落地，SPA 复用时 onShow 读 hash 兜底）。

### P2 路线页（pages/routes/routes）
- 三段：路线库 / 我的路线 / 推荐路线（`?tab=library|mine|recommended`；旧 `?tab=trips` 重定向行程页；无 tab 参数时默认回路线库，修复 SPA 残留分段）。
- 路线库：统一搜索（防抖 400ms、回车、清空）；运动类型横向 chips 一行；「筛选(N)」折叠难度/地区（移动默认收起，桌面展开），已选条件以可删除 chip 呈现并支持清除全部。
- 我的路线：来源筛选（全部/收藏/AI 推荐/手动登记）+ 搜索；「登记我的路线」弹窗（标题 1–100 必填、运动类型必选、地区必填 ≤30、难度 新手/进阶/挑战、里程 0–500 且 >0、爬升 0–10000、耗时 0–240、简介 ≤400、可选起点经纬度 -90..90 / -180..180、备注），内联中文错误、不写半条；卡片 查看详情/去规划/在地球上看（含自定义坐标）/删除二次确认；顶部「行程与复盘」入口跳独立行程页。
- 推荐路线：春夏秋冬 chips（默认当前月份季节）、生成时间、规则说明；`GET /api/routes/recommended?season=&limit=6`；榜单卡含 #名次/路线名/综合推荐分/季节与最佳季节标签/风险/理由/来源与更新时间/操作（查看详情、收藏、在地球上看、去规划）；底部规则与官方复核提示。
- 行程独立页 `pages/trips/trips.vue`：列表、状态标签、新建行程（标题必填、关联路线、日期）、进入 `pages/trip/detail` 复盘。

### P3 装备页（pages/gear/gear）
- 三段：装备库 / 我的装备 / 推荐装备（`?tab=library|mine|recommended`，兼容 `recommend|recs`；默认装备库）。
- 顶部统一搜索框（400ms 防抖，作用于三段：装备库/我的装备本地过滤，推荐装备传关键词请求）；页头保留「拍照入库」唯一主 CTA + 次按钮「登记装备」；我的装备空态不再重复登记按钮。
- 装备库（新 `components/gear/GearLibraryPanel.vue`）：`GET /api/gear/library` 公开只读 20 条内置装备；品类 chips 横滑；卡片名称/品类/适用运动/参考价区间（明确品类参考价非实时价格）/理由/来源「内置装备库」/更新时间/不确定项；操作：加入我的装备（经 ledgerCategory 映射为合法 10 类）、想买、去规划。
- 我的装备：沿用账本全部能力（汇总、分类筛选、健康进度条/阈值、次均与每公里成本、编辑/删除二次确认、拍照入库全流程）；加入的装备即时刷新。
- 推荐装备：沿用 GearRecommendPanel（来源筛选、状态、链接、想买/忽略/加入我的装备并标记 owned），外部搜索词接入统一搜索框，类别映射改用 `ledgerCategory`。

### P4 规划页（pages/plan/plan）
- 顶部模式分段 [AI 推荐] [手动规划]（`?mode=ai|manual`，默认 ai）；兼容旧 `?routeName` 无 mode 时进入手动并预填。
- AI 推荐：唯一 AgentPanel 承载页（山野搭子 · AI 规划助手）。桌面左侧说明与已收录 AI 路线列表（可跳我的路线）+ 右侧聊天面板；移动端隐藏大页头、聊天面板 `calc(100dvh - 232px)` 一屏可见（输入行在底栏上方）。欢迎 3 条通用引导（推荐一条周末半日路线 / 帮我列一份徒步装备清单 / 路线和装备一起规划）；输入行保留相机、输入框、麦克风、发送、字数与语音提示；`initialDraft` 仅预填不自动发送。
- 路线卡显示「已收录到我的路线 · 可在路线页『我的路线』查看」+ 去我的路线；装备卡显示「已收录到推荐装备」+ 加入我的装备（映射类别）/想买/忽略；「在地球上查看」跳首页 `?focusRouteId=` 触发落地。
- Agent 服务：组合意图（行程线索 + 装备线索）同时返回路线与装备卡并各自落库去重；纯路线意图路线自动写 `user_routes(source=ai)` 按 libraryRouteId/标题去重，卡片带 `saved:true` + `savedRouteId`；装备推荐卡带 `saved:true` + `savedRecommendationId`。
- 手动规划：保留原表单/结果全部字段与折叠面板；装备清单逐项新增「加入我的装备 / 想买」，底部「查看推荐装备」；保存到我的路线（防重复、已保存态）。

### P5 足垫 / 我的 / 后端 / 演示层 / 测试
- 足垫页：活动类型改为 5 种运动横向滑动 chips（徒步 walk / 越野跑 run / 滑雪 ski / 攀岩 climb / 骑行 ride），切换更新说明；滑雪/攀岩/骑行显示示意说明与「示意值」标签（骑行步频/触地不适用以低值示意）；历史会话按中文运动名。
- 我的页（account）：标题「我的」/ MY · SETTINGS，外观主题、足垫数据、行程与复盘三项设置行；保留登录/注册/重置、设备多端、AI 模型配置、注销；底栏项 label 统一「我的」；pages.json 标题同步。
- 后端接口：
  - `GET /api/routes/recommended?season=春|夏|秋|冬&limit=1..20`：planner.rank_recommended 规则（季节匹配优先：当季 +60/相邻 +15；风险 低+15/中+6/高0；难度 新手+10/进阶+5/挑战+2；≤12km 且 ≤8h +10，≤20km 且 ≤12h +4，超长 −5；补给/下撤成熟 +5；总分 clamp 0–100，同分按 id 稳定排序）；缺省季节按服务器当前月份；非法季节 400 `INVALID_ROUTE_QUERY`。
  - `GET /api/gear/library?q=&category=&activity=`：公开只读，`app/services/gear_library.py` 20 条内置条目（含 id/name/category/activities/priceRange/reason/source/updatedAt/uncertainty/ledgerCategory），返回 version/items/total/source/updatedAt/categories/activities。
  - `POST/PUT /api/me/routes`：ledger.validate_user_route_fields 补齐字段范围/枚举校验，错误 400 `INVALID_ROUTE`；PUT/PATCH 支持部分更新 activity/difficulty/distanceKm/ascentM/durationHours/score/lat/lon/plan；manual 来源强制里程 >0（兼容旧 ai/favorite 段落）。
  - 类别统一映射 `ledger.map_to_ledger_category`（鞋靴/鞋垫/匹配袜/背负/服装/照明/导航/急救/露营保留；背包→背负、安全→急救、护具/配件/饮水/消耗品/推荐→其他），`POST /api/gear` 与批量入库自动映射，未知类别仍 400；推荐装备返回 ledgerCategory。
  - `POST /api/agent/chat`：组合意图、路线自动落我的路线去重、装备推荐去重、卡片 saved/savedRouteId/savedRecommendationId；旧字段不变。
  - 足垫：schemas Literal 扩展 ski/climb/ride；services/insole.py ACTIVITY_PRESETS（walk/run 输出与旧版逐值一致，新增三项低频/非步态示意预设），metrics 增加 activityLabel/scenarioNote；会话名称「模拟滑雪/攀岩/骑行 N 分钟」；未知运动 422。
- 演示层：`demo-gear-library.ts`（20 条公共库 + 季节榜单规则副本）；demo-client 新增 `/api/routes/recommended`、`/api/gear/library`、装备类别映射、5 运动模拟与中文名称、组合 Agent 返回路线+装备并写入演示我的路线/推荐装备（去重 + saved 标记）。
- 文档：本文件 §15、API-CONTRACTS、PRD、CHANGELOG；截图归档 `docs/v0.8-restructure/renders/`。

### 验证证据（本地，2026-12-24）
- `vue-tsc --noEmit` 0 错误；前端单测 `node --test tests/regression.test.mjs` **4/4**；后端 `pytest -q` **40 passed**（原 35 + `tests/test_v08.py` 5 项：季节榜规则/装备库/路线校验与类别映射/Agent 组合落库去重/足垫 5 运动）。
- `uni build` H5 成功（`dist/build/h5/assets/index-D58H6dfy.js`）；`uni build -p mp-weixin` 成功，`project.config.json` appid=`wx73248e013d48b534`。
- `tests/v08_smoke.py`（真实后端 `VITE_DEMO=0`，Chromium 1440×900 与 390×844 DPR2）**63/63 PASS**：
  - 首页无 `.agent-panel`/输入行/旧聊天文案，路线推荐 3 卡 + 装备推荐 3 卡，地球 3D z=1，点「在地球上查看」出现落点卡；「去规划」进 AI 模式且只预填不发送。
  - 规划 AI 组合消息「周末香山半天新手要带什么装备」返回路线卡 + 装备卡，文案含「已收录到我的路线/推荐装备」；装备卡加入我的装备后按钮变已加入；我的路线页出现 AI 推荐卡。
  - 推荐路线 6 条含 #名次/综合推荐分/规则，切换春季刷新；路线库收藏写入成功；登记表单空提交显示内联中文错误，填 8 项后提交成功（source=manual/distanceKm=8.5/lat=39.99），列表 +1，带坐标在地球落地出现自定义落点卡。
  - 装备库 20 条、明确「品类参考价，非实时价格」与来源；搜索「头灯」命中 1 条；加入我的装备后出现在我的装备。
  - 我的页标题/三项设置行；行程与复盘独立页可用；主题面板 8 套、留白/山野汽水切换恢复；全程无 pageerror/console error。
  - 移动端：首页无溢出、地球舞台高约 354px（42vh）、首屏见路线卡、底栏 7 项 ≥44px；路线库筛选默认收起、首屏见卡、点筛选展开、已选可删除；登记表单底部 sheet；装备库 20 卡无溢出；规划 AI 隐藏大页头后聊天面板顶 138、输入行底 748 < 底栏顶 775；手动模式生成三套方案；足垫 5 运动 chip 横向可滑动，依次生成滑雪/攀岩/骑行会话并显示示意说明/示意值；无 console error。
- `tests/v04_smoke.py`（更新为新 IA 后的历史回归）**34/34 PASS**：拖拽经度变化、滚轮放大进入 2D（z>6.4 + canvas 可见 + 署名）、flyTo 2.4s 落点 z≈16.2 与落点卡、返回 3D、夜行荧光 `#040b08/dark` → 晨雾薄荷刷新保持与地图底色 `#eaf8f0` → 留白 → 山野汽水、11 页关键内容/无溢出、移动 5 页 + 底栏 7 项。
- `tests/v07_air_white.py` **28/28 PASS**：8 页留白对比度审计 0 失败、切换/刷新/还原、地球与 2D 地图换色、双主题几何 rect 差 ≤1px、移动 7 页无溢出、reduced-motion。
- 截图：`00-产品与架构设计/docs/v0.8-restructure/renders/`（26 张：`v08-d01~d12` 桌面 1440×900、`v08-m01~m13` 移动 390×844）。

### 已知限制
- 首页「装备推荐」在匿名/新账号无推荐装备时回退展示公共装备库前 3（标注内置装备库），加入后进入推荐装备；论坛/公开库种子仍只在 DEV 演示层（`VITE_DEMO`），真实后端新环境初始为空，需通过操作或手工数据填充。
- 组合意图判定为规则关键词（行程线索 + 装备线索）；纯装备语句（如「徒步推荐装备」）仍只返回装备卡。
- 我的路线「在地球上看」对自定义坐标仅渲染单个临时锚点与落地镜头，不生成轨迹；地图仍为示意街道图非导航。
- 滑雪/攀岩/骑行指标为确定性示意预设，不代表真实硬件/生物力学测量；足垫历史/论坛/推荐装备的真实后端仍未预置运营种子。
- 线上服务器 `https://shanyezhitu.nanyuai.top` 仍运行回退版本 `8c4f6a8`；本地改动未提交/未推送（GitHub 代理 502 历史问题），待确认后再部署。

## 16. v0.9 界面打磨与缺陷修复（2026-12-24，版本号仍 v0.0.3）

依据 `docs/v0.9-polish/prompt-v0.9-polish.md`、`scan-report-v0.9.md` 与《前端开发方案》第八节，对 v0.8 预览做 P0–P4 打磨；不改信息架构/路由/Tab 数量/接口与数据规则，不新增依赖或外链资源。完整验收表见 `docs/v0.9-polish/acceptance-v0.9.md`，截图归档 `docs/v0.9-polish/renders/`。

### 关键修复
- **P0**：`AppModal/AppSheet` 的 `wd-popup` 显式 `z-index=300`（遮罩 299 > 底栏 80），`elementFromPoint(195,800)` 命中弹窗内部，滚到底提交按钮完整命中、Esc 仍可关闭；`GearRecommendPanel` 空态改为「去 AI 规划」+「去装备库」；`AppNav` 按实际 hash 路径判重（高亮不再拦截主导航），路线详情/行程点「路线」均回主页。
- **P1**：路线/装备统一「页头→Tab→搜索→筛选/分类→统计→列表」，移动页头操作收进标题行；行程页支持 `from=mine|routes` 动态高亮与返回文案；首页桌面 `minmax(0,1fr) 440px`（≤1180 收 400）、卡片头部/元信息分行/2 按钮+去规划文本链、按视口给预览条数（900 高 2+2、≥1020 3+3）、右栏不再内部滚动；规划页统一 1080px 容器、AI 两栏 300px+1fr 且 `calc(100dvh - 356px)` 整页不滚动、移动保留紧凑页头、`mode/activity/routeName` 的 onShow/hashchange 同步与 `replaceState` 回写；装备库 1400–1679 三列/≥1680 四列/768–1399 两列、卡片精简、免责声明只留工具条一处；足垫运动条全宽顶部（桌面换行、移动横滑）+ 生成后滚到结果；我的页 960px 对齐 + 未登录完整分组 + 「登录后可修改」引导；论坛三态空态与游客单一入口；手动页「生成方案」、结果标题按实际数量、路线详情「带入规划」单入口。
- **P2–P4**：全站字号下限 11px，元信息 11.5px/500–600，数值+单位 nowrap、`text-wrap: pretty`；新增主题令牌 `--he-link / --he-color-soft-accent / --he-color-soft-warn / --he-color-on-caution`（4 主题），改动文件除插画 SVG 外无裸 HEX，链接/分隔线/焦点环/装饰大圆统一走变量；搜索框外 50/内 44、表单外 48/内 44、AI 输入行 48px、移动控件/头像 ≥44、320 底栏 7 项 44px 等分不重叠；`services/hscroll.ts` 按实际溢出方向切换左右 24px 渐隐。
- **验收脚本**：新增 `tests/v09_polish.py`（73 项），更新 `tests/v08_smoke.py` 中 v0.9 新口径断言（桌面预览 2+2、免责声明位置、按钮文案）。

### 验证证据（本地 2026-12-24）
- `vue-tsc --noEmit` 0 错；`node --test tests/regression.test.mjs` 4/4；后端 `pytest -q` 40 passed。
- H5 `uni build` 成功（`dist/build/h5/assets/index--SN33PpX.js`）；`build -p mp-weixin` 成功，appid `wx73248e013d48b534`；Tauri 配置未改未构建。
- `tests/v09_polish.py` **73/73 PASS**：弹层 z 300/遮罩 299 与命中；移动 7 页可点击控件热区例外 `{}`、头像 44×44；最小字号 11px；AI 输入内 44/14px；规划桌面 `scrollH=900`、输入 bottom 845；装备库 1440 三列；足垫桌面 5 项全显；我的页两卡同宽 960；论坛游客空态与登录跳转；四主题链接色切换；390/320/768/1024/1440 无横向溢出；全程无 pageerror/console error。
- `tests/v08_smoke.py` **63/63**、`tests/v04_smoke.py` **34/34**、`tests/v07_air_white.py` **28/28**（air-white 链接色 #1F7A52、caution #9A5A18 后对比度 0 失败）。

### 已知限制
- 自动化为 Chromium 移动仿真，未覆盖真机软键盘/安全区与系统字号放大。
- 真实后端匿名 owner 无运营种子（论坛/推荐装备/足垫历史为空态），登录后链路沿用 v0.8 后端/演示层测试。
- 装备库分类 chips 保持 API 原始顺序；路线封面 SVG 为插画色板例外；本次未部署线上（服务器仍 `8c4f6a8`）。

## v0 · 官网 AI 合并页优化（本地验收）

沿用 c6e4f8a3 工作区中已修改的首页。当前方案按 routeId 联动候选、详情、装备、天气和保存对象，临时预览可返回原方案。按五项各自上限绘制条件匹配分，区分当季推荐分。手动表单优先展示运动、时长和体能，地球支持聚焦查看名称与地区，示意图移除生成道路和地名。接口、评分规则与版本号保持不变。

- 本次前端修改位于 01-客户端多端/pc-web/src 下的 pages/index/index.vue、pages/account/account.vue、components/PlanningPanel.vue、components/agent/AgentPanel.vue、components/map/MapStage.vue、components/map/street-canvas.ts、components/globe/ExploreGlobe.vue、components/AppNav.vue、styles/index.css、services/plan-score.ts，另更新 pc-web/tests/regression.test.mjs、交接记录及迭代日志。
- npm run check 通过，vue-tsc 无错误，前端 5 项及后端 40 项通过。npm run build:web 和 npm run build:mp-weixin 成功。
- Edge 访客视口 1366×768、1440×900、390×844、375×812 验证香山 → 日月湾临时预览 → 返回香山 → 莫干山。香山 95 分，各条约为 100%、100%、67%、100%、100%。另测 HTTP 503、延迟返回、末项、确认改用日月湾、键盘聚焦、模拟可视区域变小及恢复、头像入口。
- 本地证据在 本地参考资料/官网AI导航验收/优化验收/对照验收.html。预览 http://127.0.0.1:18736/#/pages/index/index 使用本地 FastAPI 和 H5 构建产物。未部署，未验证微信运行时、真机键盘与安全区、登录同步、在线天气和外部模型。

## v0 · 个人中心与头像返回（本地预览）

头像按实际页面路径进入和返回，登录定位邮箱，隐私允许访客独立查看。个人中心改为身份、四个常用入口、主题和按需展开的设置区。账号与安全保留独立退出和受保护的折叠注销。路线与装备返回保留用户手动选择。沿用原接口及版本，未部署。

- 变更覆盖 pc-web/src 下 services/nav.ts、components/AppNav.vue、components/ui/PageShell.vue、pages/account/account.vue、pages/routes/routes.vue、pages/gear/gear.vue、pages/forum/{forum,compose,detail}.vue、styles/index.css 和 pc-web/tests/regression.test.mjs。
- H5 用内存记录校验来源，原历史项保留查询串与界面状态。直达或刷新无有效来源时替换回 AI。非 H5 走 uni 页面栈。离开时清除未提交的密码、验证码和模型密钥。
- npm run check 通过，前端 7 项、后端 40 项通过。npm run build:web 与 npm run build:mp-weixin 成功。
- Edge 1366×768、390×844 验证头像往返、香山方案与 90 px 滚动恢复、登录定位、隐私和主题焦点。另测直达、刷新、历史前进后退、AI 草稿、路线装备关键词与地址、320 px 窄屏末项和模拟键盘。行程详情使用测试 ID，仅验证路由。截图及连续步骤见 本地参考资料/官网AI导航验收/个人中心验收/个人中心验收.html。
- 登录后的模型分组恢复、昵称、设备列表、深色主题、论坛草稿和退出使用浏览器模拟账号响应。未实测真实跨设备同步、邮件、设备下线、注销、外部模型、手机真机及微信或 App 运行时。

## 路线与地点目录 · 20261226

本机 18736 预览共 822 条，外部 811 条中 403 条可定位、3 条有地图线形、0 条通过风险审核。check 前端 7 项、后端 44 项通过，H5 与微信构建通过。未做真机与实测，待补 408 个位置及其余路线线形。见[数据对照与验收记录](目录接入与验收-v0.3.md)。

## 同名资料与 AI 提问

[本机热更新路线库](http://127.0.0.1:5173/#/pages/routes/routes?tab=library) 通过代理访问 18736。Edge 验证同名资料发送、重试和返回详情均命中 CYC-0006，手机视口改选 CYC-0007 并改写问题后解除绑定。前端 7 项、后端 44 项通过，H5 与微信构建通过。未做真机与在线模型验证。

## 路线库运动项目筛选

18736 预览已更新。目录 822 条，可定位 414 条。骑行分页、切换项目、断网缓存和返回位置已复测。前端 9 项、后端 45 项与 H5、小程序构建通过。仍需微信真机和读屏验证。见[改动与验收清单](运动项目筛选验收-v0.3.md)。

## 20261227 潜点替换

18736 本地预览共 1,149 条资料，潜点 127 个，可定位 126 个。前端 10 项和后端 46 项通过，两端构建成功。未做微信真机验证，6 条岩场分类差异待审核。见[更新与验收记录](潜点替换与增量验收-v0.3.md)。

## 路线库底部分页

[本地第 8 页](http://127.0.0.1:18736/#/pages/routes/routes?tab=library&sport=hiking&source=collected&page=8&scroll=3200) · [桌面与手机截图](本地参考资料/官网AI导航验收/分页跳转验收/分页跳转验收.html)

- 修改 01-客户端多端/pc-web 下 src/components/CatalogBrowser.vue、src/services/catalog-filters.ts 和 tests/regression.test.mjs。沿用 page、limit 契约与每页 12 条，未改动数据库、导航、审核或部署。
- 231 条收录徒步资料实测 1 → 15 → 16 → 1 → 20，末页 3 条。详情和地图返回恢复第 15 页及 575、490 像素滚动位置。无效输入与当前页不请求，模拟离线后可重试第 7 页，快速提交及更改筛选无旧响应覆盖。模拟总量缩小仅回退首页一次。
- 浏览器夹具核对 0、1、12、13、1201 条的分页边界。npm run check 通过，前端 13 项、后端 46 项。npm run build:web 与 npm run build:mp-weixin 成功。Edge 桌面 1366×768 和手机视口 390×844、375×812 通过，软键盘仅模拟视口变化。尚未验证物理手机软键盘、App 与微信真机。

## 路线审查后台 v0.3

已接入个人中心与分项审查，隔离库完成 11 次样例操作。npm run check 通过 13 项前端和 50 项后端检查，缺少原始 ZIP 跳过 1 项。H5 与微信小程序构建通过。真实授权、真机验证和生产发布尚未进行。授权步骤及截图见 [路线审查后台](路线审查后台-v0.3.md)。
