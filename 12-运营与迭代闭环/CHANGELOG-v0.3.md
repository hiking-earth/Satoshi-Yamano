# 变更日志（CHANGELOG）· 文档 v0.3

## v0.0.3 · 官网 AI 首页与导航（本地预览）

- 主导航改为 AI、路线、装备、足垫数据和论坛，手机端使用足垫简称。右上角头像保留原个人中心。
- 地球和两种规划模式在首页联动，沿用原接口和数据。保留旧规划地址、路线与装备推荐、手动保存和聊天输入。

## v0.0.3 · 多端界面与图表（2026-12-22）

- 首页支持打断定位、输入清空、提交防重。修正画布实际像素与触摸坐标偏移。统一导航选中、卡片入场、弹层、按压和减少动画模式。
- 规划区区分加载与结果，路线库支持折叠筛选。详情以档案轨迹及海拔节点绘图，支持指针、触摸与方向键。
- 装备新增列表视图与背包空态。足垫支持左右四区模拟值对照。行程对照计划和实际数据，账号入口跟随会话。
- 增加小屏筛选、锚点及海拔交互浏览器回归。下方为本次合并的前期本地修订。

## v0.0.3 · 首页与移动端修订（2026-12-22，仅本地）

- 移除固定天气、出行结论、示例分数和固定环线标签。选中路线会同步更新名称、里程与来源。
- 首页输入需求后可直接生成规划。路线入口改为「带入规划」，可先核对条件。修正「周末」覆盖明确时长的问题。
- 调整地球尺寸、窗口切换、手机导航、详情操作区、路线筛选、标签对比度和登录状态展示。简化账号、足垫与规划文案。

## v0.0.3 · 键盘/历史/未知路由/移动排版/规划计数/缩放/CSP/水合修复（2026-12-21 晚，测试版）

### 修复
- **键盘主流程与控件语义**：`AppNav` H5 改为原生 `<a href="#/...">`（Tab 可达、Enter 原生触发、`aria-current="page"`），其他端 `role=link` + Enter/Space；`PageShell` 加 `role=main`；`AppButton`/`AppChip`/`AppCard(clickable)`/弹层关闭/首页缩放与快捷入口统一 `role`、`tabindex`、`aria-disabled`/`aria-expanded`/`aria-pressed` 与 Enter/Space 激活；弹窗打开记录触发控件、聚焦内容区、Tab 循环、关闭归还焦点；`services/a11y.ts` 为 wot 内部控件（分段 `wd-segmented__item`、密码显隐 `.wd-input__icon`、清除按钮）补 role/tabindex/aria-label 与键盘激活（组件自身处理器用 `data-kbd-own` 防重复）；全站 `:focus-visible` 2px 绿环。
- **浏览器历史**：`services/nav.ts` 统一 H5 站内跳转为 `location.hash` 推送 + `history.state.syzNav/depth` 标记，移除 `reLaunch`/重复 replace；`navigateBackSafe` 无站内历史时 `location.replace` 兜底。修复「首页→路线库→装备」「深链路线库→装备」「首页→规划」后退 about:blank；深链刷新、详情→规划预填与后退/前进正确（并修复规划页在 SPA 复用时 `onLoad` 不重触发导致预填丢失，`onShow` 按 hash 同步，query 只编码一次）。
- **未知路由兜底**：`services/route-guard.ts` 在启动/hashchange/popstate 检查未知 hash 并 `location.replace` 到 `pages/not-found/index?from=...`，保留公共导航与历史项；NotFound 页展示原路径与「返回首页 / 进入路线库」；路线详情无效 id 仍保留原空态。
- **移动路线库筛选排版**：`AppChip` `flex:0 0 auto; min-width:max-content; white-space:nowrap; word-break:keep-all`；`.filter-row` `width:max-content; min-width:100%`；`.filter-bar` `min-width:0`；chip 词内不逐字断行，整行横向滚动。
- **规划结果标题**：新增 `services/plan-copy.ts`（`planOptionsTitle/shouldShowOptionComparison`）；0 套空态、1 套「方案详情」且无对比卡、≥2 套「对比 N 套方案」；嵩山 1 套、通用 3 套均按真实数量显示，不伪造方案。
- **移动 active 导航滚动**：`AppNav` 在路由变化/挂载/窗口尺寸变化时将 active 项按 nearest 滚入可视区（仅横向、仅超出时滚动），宽屏无可滚动距离时跳过，用户手动横向浏览不抢滚动。
- **允许页面缩放**：`index.html` 改为静态 `width=device-width, initial-scale=1.0, viewport-fit=cover`，移除 `user-scalable=no`、`maximum-scale`、`minimum-scale`。
- **CSP 与资源来源**：`vite.config.ts` 构建期移除 wot 远程 `@font-face`（仅保留随包 `wd-icons.ttf`）与 `cdn.dcloud.net.cn` 的 `shadow-grey.png` 引用；CSP 保持 `font-src 'self' data:; img-src 'self' data: blob:`，无外链字体/图片、无 CSP 报错。
- **Hydration mismatch**：`index.html` 移除 `<div id="app"><!--app-html--></div>` 占位注释（无 SSR HTML 时触发 `createSSRApp` 水合比对），7 个主路由首次加载零 hydration 警告。

### 测试与验收
- 新增 `tests/regression.test.mjs`（4 项：hash 归一化/已知路由、withQuery 单次编码、规划标题计数）与 `tests/regression.e2e.py`（历史/未知路由/规划 0-1-2-3 套/360-390 筛选 chip 与计数/active 导航与 aria-current）；根 `package.json` 新增 `test:web`，`check` 纳入前端单测。
- 验证：`vue-tsc --noEmit` 0 错误；node 单测 4/4；`pytest` 25 passed（本机系统 python3 未安装 pytest，用临时 venv 执行）；H5 与 mp-weixin 构建通过；Chromium 8 页 × 5 视口（320/360/390/768/1440）零横向溢出、零 pageerror、零 console error、零失败资源；键盘可完成导航/筛选/路线卡/装备弹窗焦点陷阱/Esc 归还/规划生成/分段切换/密码显隐；meta viewport 可缩放，720×450（桌面 200%）无溢出且弹窗完整；CDP `pageScaleFactor=2` 生效（visualViewport.scale=2）。

## v0.0.3 · 修复 Retina Safari 地球缩小错位（2026-12-22，测试版）

- **根因**：uni-app H5 的 `<canvas>` 会经 `uni-canvas` + `ResizeSensor` 按 `devicePixelRatio` 放大 backing store（DPR=2 时 1024px 样式对应 2048px 像素），并给上下文打 `__hidpi__` 标记；但 `putImageData` 不在其坐标缩放补丁内，1024 宽的纹理 RGBA 只写入左上 1/4，地球显示为一半大小并偏左上，而锚点层按完整半径绘制，形成“地球与路线标记重合错位/像两个球面”。
- **修复**：`ExploreGlobe.vue` 的 H5 纹理层改为 `.earth-photo` 容器 + 代码创建的原生 `<canvas>`（`earth-photo-native`），backing 恒为 `resolution×resolution`，不经过 `uni-canvas` 的 hidpi 放大；预览帧仍由离屏 canvas 放大写入，路线锚点层保持原 `uni-canvas` 路径（其上下文补丁在 DPR=1/2/3 均按 CSS 坐标正确缩放）。小程序/App 端保持原 `<canvas>` 分支。
- **验证**：WebKit `device_scale_factor=2`（1470×830）与 `=3`（390×844）下纹理 backing 均为 1024/640、内容包围盒覆盖 0..1020/0..636，地球与 pin 对齐；拖拽、缩放、复位后无残影、无 pageerror；Chromium 8 页 × 5 视口、E2E 回归与 node 单测全部通过；H5 / mp-weixin 重建通过。

## v0.0.3 · 去除地球边缘蓝色光晕（2026-12-22，测试版）

- 按反馈去掉地球边缘的蓝色大气光晕：`earth-texture-renderer.ts` 移除球体外 4.5% 半径的蓝色外晕与球内边缘最多 42% 的蓝色大气混色，仅保留原地表色 × 球面光照及 1px 边缘抗锯齿；`ExploreGlobe.vue` 去掉 `.earth-photo` 的绿色主题外发光 box-shadow（保留深色投影）。
- 验证：WebKit DPR=2 下纹理边缘像素已为纯地表色，无蓝圈/光晕、无 pageerror；E2E 回归与 node 单测通过；H5 / mp-weixin 重建通过。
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

## 2026-12-23 v0.4 / v0.5 融合升级（版本号仍 v0.0.3）

- 多主题底座：7 套主题注册表（山野汽水 / 夜行荧光 / 晨雾薄荷可用，其余 4 套「敬请期待」）；地球贴图与 2D 示意地图随主题换色；『我的』页主题面板与足垫入口；登录后主题偏好同步。
- 信息架构：底栏改为 地球/规划/路线/装备/论坛；路线页合并 路线库+我的路线+行程（含 `pages/trip/detail`）；规划页精简为渐进披露表单；装备页新增推荐装备库；论坛列表/详情/发帖；旧行程页重定向。
- 地球页：3D 地球（z 1–5.2）连续放大过渡到 2D 主题化示意街道图（z 6.4–18），落地镜头 flyTo 2.4s 与落点卡；Agent 对话与地图联动；输入行新增相机/麦克风；移除静态路线名。
- 后端：新增 user_routes / gear_recommendations / forum_* / agent_messages / user_preferences 表与 16 个接口；Agent 新增装备推荐意图与可插拔联网搜索（失败回退内置库并标注）、结构化 recommendations 与 mapFocus、对话历史。
- Agent 多模态：拍照识别装备（`/api/agent/gear-scan`，可编辑确认卡 + 低置信「请核对」+ 确认后经 `/api/gear/bulk` 原子入库）；语音输入（`/api/agent/transcribe`，录音浮层/上滑取消/转写回填不自动发送）；图片/音频仅在内存处理，不落盘不入库；未配置/失败均有明确中文提示与降级出口。
- 验证：vue-tsc 0 错；前端单测 4/4；pytest 35 passed；H5 / 微信小程序构建通过（AppID 不变）；Playwright 端到端 42/42 + 多模态失败分支 6/6 + 演示成功流程 12/12；截图见 HANDOFF 第 13 节。

## 2026-12-23 v0.6 / v0.7 融合：新增「留白 Air White」主题（版本号仍 v0.0.3）
- 新增第 4 套可用主题 `air-white`（留白 / Air White，light）：雾白底 `#F5F5F7`、纯白卡片、石墨 `#1D1D1F` 文字、山野绿 `#2E9E6B` 单点强调 + 发丝线 + 柔和多层投影 + 白色毛玻璃胶囊；默认仍山野汽水。
- 同时换肤：全站变量/组件、wot 映射、地球贴图（柔和海陆+白细经纬+绿色锚点）、3D 舞台渐变、2D 示意街道图调色板、Agent 面板与对话卡、主题选择器（8 卡，4 ready + 4 coming）；既有 3 套 ready 主题不回归。
- 可访问性：淡绿选中态/深绿填充面/深色提示文字全套校正；8 页对比度审计 0 失败；reduced-motion 过渡压制；布局几何与山野汽水 rect 差 ≤1px。
- 偏好同步：本地 `syzt_theme` + `/api/account/preferences` 白名单支持 `air-white`（前端演示层与后端一致）。
- 验证：`vue-tsc` 0 错、单测 4/4、pytest 35 passed、H5 与小程序构建通过；`tests/v07_air_white.py` 28/28、`tests/v04_smoke.py` 44/44；截图 `%TEMP%\syz-v07-air`。

## 2026-12-24 v0.8 融合升级（版本号仍 v0.0.3）

- 首页（地球）：移除 Agent 对话；改为地球 + 当季路线推荐 3 卡 + 装备推荐 3 卡（桌面右侧栏 / 移动下半屏）；锚点改为当季推荐前 3，支持 `focusRouteId` 与自定义坐标落点。
- 路线页：三段改为 路线库 / 我的路线 / 推荐路线；移动端筛选默认收起、已选条件可删除；新增「登记我的路线」表单（完整校验/内联错误/可选经纬度）；新增季节推荐榜单（名次/综合分/理由/来源/规则）；行程与复盘迁为独立页面并保留 `?tab=trips` 兼容。
- 装备页：三段改为 装备库 / 我的装备 / 推荐装备；新增公共内置装备库（20 条，搜索/品类/运动过滤、参考价区间与来源、加入我的装备/想买/去规划）；顶部唯一主 CTA「拍照入库」；统一搜索框作用三段；空态去重。
- 规划页：双模式 AI 推荐 / 手动规划；Agent 唯一迁入规划页（移动一屏可见输入行）；组合意图路线+装备一起规划并自动落入我的路线/推荐装备（去重并标已收录）；卡片支持加入我的装备/想买/忽略/去我的路线；手动结果装备清单逐项加入我的装备/想买与保存我的路线。
- 足垫：5 种运动横向滑动（徒步/越野跑/滑雪/攀岩/骑行）确定性示意模拟；非步态/低步频场景标注示意说明与示意值；中文会话名；walk/run 输出不回归。
- 我的：统一设置中心（外观主题/足垫数据/行程与复盘 + 既有账号/设备/AI 模型/注销），底栏与页面标题统一「我的」。
- 后端：新增 `GET /api/routes/recommended`、`GET /api/gear/library`；我的路线字段校验与部分更新；装备类别统一映射；Agent 组合意图与自动落库去重；足垫 activity 扩展；pytest 40 passed。
- 演示层：demo-gear-library、推荐榜规则、装备库/榜单接口、5 运动模拟、组合 Agent 落库同步；种子保持。
- 验证：vue-tsc 0 错、单测 4/4、pytest 40、H5 与小程序构建通过（AppID 不变）；v08_smoke 63/63、v04_smoke 34/34、v07_air_white 28/28；截图归档 docs/v0.8-restructure/renders/。

## 2026-12-24 v0.9 界面打磨（P0–P4，版本号仍 v0.0.3）

- P0：弹层/遮罩 z-index 300/299 高于底栏 80，登记路线弹窗底部可点、Esc 可关；推荐装备空态「去 AI 规划 / 去装备库」；导航按实际页面判重修复子页高亮拦截。
- P1：路线/装备统一页头→Tab→搜索→筛选→统计→列表；行程来源 `from=mine|routes` 动态高亮/返回；首页桌面 440px 右栏、卡片头部与元信息分行、首屏两区可见（900 高各 2 张）；规划统一 1080px 容器、AI 两栏与首屏输入行、双模式 URL 同步；装备库三列精简卡片与单一免责声明；足垫全宽运动条与生成后滚动；我的页 960px 对齐+未登录完整分组；论坛三态空态；「生成方案」按实际数量标题；详情带入规划去重。
- P2–P4：最小字号 11px、元信息 11.5px/500–600、数值+单位不拆行；新增 `--he-link` 等主题令牌并清除改动文件硬编码色（插画 SVG 除外）；分隔线/焦点环/装饰圆统一；搜索 50/44、表单 48/44、AI 输入 48、移动控件 ≥44、320 底栏 44px 等分；横向 chips 按溢出方向渐隐 + snap。
- 验证：vue-tsc 0 错、单测 4/4、pytest 40 passed；H5 构建（`index--SN33PpX.js`）与小程序构建（AppID 不变）成功；新增 `tests/v09_polish.py` 73/73、v08_smoke 63/63、v04_smoke 34/34、v07_air_white 28/28；证据 `docs/v0.9-polish/acceptance-v0.9.md`、截图 `docs/v0.9-polish/renders/`。

## v0 · 官网 AI 合并页优化（本地验收）

沿用 c6e4f8a3 工作区中已修改的首页。当前方案按 routeId 联动候选、详情、装备、天气和保存对象，临时预览可返回原方案。按五项各自上限绘制条件匹配分，区分当季推荐分。手动表单优先展示运动、时长和体能，地球支持聚焦查看名称与地区，示意图移除生成道路和地名。接口、评分规则与版本号保持不变。

## v0 · 个人中心与头像返回（本地预览）

头像按实际页面路径进入和返回，登录定位邮箱，隐私允许访客独立查看。个人中心改为身份、四个常用入口、主题和按需展开的设置区。账号与安全保留独立退出和受保护的折叠注销。路线与装备返回保留用户手动选择。沿用原接口及版本，未部署。

## 路线与地点目录 · 20261226

新增路线和地点统一检索、地图分段显示、来源与待核验项、可撤销审核及 AI 规划资格校验。仅本地预览。见[数据对照与验收记录](../00-产品与架构设计/目录接入与验收-v0.3.md)。

## 同名资料与 AI 提问

路线列表、聚合点及 AI 回复显示外部资料编号。同名记录支持按 ID 询问、重试和返回详情。

## 路线库运动项目筛选

路线库按运动项目单选，支持资料类型、地图、核验、来源和高级条件组合。手机新增项目面板和筛选抽屉，详情和地图支持恢复筛选位置。见[改动与验收清单](../00-产品与架构设计/运动项目筛选验收-v0.3.md)。

## 20261227 潜点替换

新版替换旧潜点，637 个旧编号下线、26 个更新、101 个新增。其他项目增补 863 条。增加入水方式筛选和潜点详情。见[更新与验收记录](../00-产品与架构设计/潜点替换与增量验收-v0.3.md)。

## 路线库分页

新增返回当前筛选首页、输入页码跳转、行内校验和失败重试。成功翻页后首条资料对齐导航下方，详情及地图返回保留原位置。

## 路线审查后台 v0.3

新增受限路线与地点审查队列、证据对比、分项预览、草稿、退回和操作记录。暂停与撤销联动公开目录、人工规划和 AI 规划。
