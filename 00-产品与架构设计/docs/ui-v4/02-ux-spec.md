# 山野智途 v4 体验与交互规范 · 02-ux-spec

<!--
  概述（职责说明）：
  本文档是「山野智途」v4 前端升级的唯一体验/交互规范来源（Phase 2）。职责：
  ① 定义「本地演示数据模式」的 UX 总则与逐接口仿真契约（给 Phase 3a 演示数据层工程师照做）；
  ② 把 v4 升级提示词 3.2 节交互逻辑 I01–I12 落地为 8 页逐页交互规范（入口/层级/主流程/四态状态机/
  单飞与防抖参数/校验时机与错误文案/Toast 与确认策略/焦点管理/键盘可达）；
  ③ 响应式四档断点行为与无障碍细则；④ 导航与状态保留规则；⑤ 交互反模式逐条自查清单。
  视觉参数一律引用 Phase 1《01-visual-direction.md》章节号，不重复定义；两者冲突时以
  《前端界面升级提示词-v4.md》原文裁决（裁决记录见 0.2）。
  适用：01-客户端多端/pc-web/（uni-app 3 + Vue 3.4 + TS，H5/桌面 Tauri/App/微信小程序）。
  本轮不接后端：全部 API 由 request 级演示数据层拦截（仅 DEV 生效），写操作仅内存态、刷新即重置；
  软件版本保持 v0.0.3。本文档只定义交互行为，不改任何代码文件。
  依据核实：逐接口契约已对照 src/api/index.ts、src/types.ts 与后端
  app/routers/{system,routes,gear,trips,insole,account,agent,weather}.py、
  app/services/{planner,gear,insole,auth,weather,ledger,llm_config,agent}.py、
  app/data/seed_routes.json（11 条路线）逐一核对，阈值与文案取自真实后端实现，非凭空编写。
-->

> 版本：v4 体验规范 1.0 ｜ 软件版本 `v0.0.3`（测试版）不变 ｜ 上游依据：`docs/前端界面升级提示词-v4.md`（权威）
> 平行规范：`docs/ui-v4/01-visual-direction.md`（视觉唯一来源，下文简称「视觉规范」）
> 下游消费：Phase 3a 演示数据层与 ui/ 封装、Phase 3b–3d 页面实现、步骤 3.6 交互断言。

---

## 0. 阅读指引与裁决记录

### 0.1 文档结构

| 章节 | 内容 | 主要消费者 |
| --- | --- | --- |
| 1 | 演示数据模式 UX 总则（标识、演示账号、内存态提示、边界声明） | 全体前端 |
| 2 | 演示数据层逐接口行为契约 + 每页错误/空态触发路径 | Phase 3a 演示层工程师 |
| 3 | 通用交互铁律 + 8 页逐页交互规范（I01–I12 落地） | Phase 3b–3d |
| 4 | 响应式四档断点 + 无障碍细则 | Phase 3b–3d + 步骤 3.5 |
| 5 | 导航与状态保留规则 | Phase 3a store 设计 + 3b–3d |
| 6 | 交互反模式自查清单（N17–N27 / N34–N39 / N51–N60） | 交付验收 |

### 0.2 裁决记录（与任务简报/视觉规范不一致处，以 v4 提示词与真实后端契约为准）

| # | 冲突点 | 裁决 | 依据 |
| --- | --- | --- | --- |
| R1 | 任务简报写 brief/parse 防抖 **300ms** | 采用 **400ms** | v4 I01/I05 原文「输入解析防抖 400ms」；步骤 3.6 断言「停止后 400–600ms 内只生效最后 1 次」 |
| R2 | 任务简报写装备健康阈值「uses>60 或 distanceKm>600 关注 / >100 或 >1000 退役」 | 采用真实后端分类阈值：**鞋靴 450/650km、鞋垫 70/100 次、匹配袜 30/45 洗、其他 ≥200 次关注**（其他类无「建议更换」档） | v4 第 2 节关键规则 + `ledger.py enrich_gear()`；演示层必须仿真真实契约 |
| R3 | 任务简报写足垫告警阈值「cadenceChangePct<-8 / balanceIndex<0.85 / peakImpactG>3.2」 | 采用真实后端：**cadenceChangePct ≤ −5%、\|BI\| ≥ 0.1、peakImpactG ≥ 5.5g** | v4 第 2 节关键规则 + `insole.py compute_insole_metrics()` |
| R4 | 任务简报把「导航与状态保留」标注为 N40–N44 | N40–N44 实为美学反模式；导航/状态保留的权威条目是 **I03、I06、I11、N13–N16、N53、N59**，本文第 5 章按这些条目落地，N40–N44 归视觉规范第 8 章 | v4 第 4 节原文 |
| R5 | `src/api/index.ts` 缺 `PUT /api/gear/{id}`、`GET /api/insole/sessions/{id}` 封装；`simulateInsole` 未传 `seed` | 后端契约本就有这些接口（`routers/gear.py`、`routers/insole.py`），v4 I07/I08 要求编辑与 seed。**允许在 api/index.ts 新增对应封装函数**（路径/字段/方法与后端一致，写操作用 PUT），不属 N17「改契约」 | v4 第 2 节映射表 + 后端路由源码 |
| R6 | 演示模式 Agent/plan 的 AI 徽标 | 演示层**不做任何真实/伪装的 LLM 调用**：`plan.ai.enabled=false`、`agent.mode='rule-agent'`，trace 与 note 明确「演示模式未接入 LLM 摘要」。徽标组件仍按视觉规范 4.2 支持全部模式（为接后端预留），演示态只显示「规则引擎」 | N18/N22「不编造、规则为准」；任务简报「规则摘要 reply + 演示模式说明文案」 |
| R7 | 刷新后残留 token 的处理 | 演示层启动时发现本地 token 为演示签发（`demo.` 前缀）且内存会话表为空 → **静默清 token**，账号页显示一次性 notice「演示数据已重置，请重新登录」，不弹「登录已过期」toast（那是会话中途失效专用，见 3.1.2） | I02 语义保留；避免每次刷新误报「登录已过期」 |

---

## 1. 演示数据模式 UX 总则

### 1.1 全局身份标识（必须，不可关闭）

1. **AppNav 演示胶囊**：版本胶囊 `v0.0.3 · TEST` 旁新增一枚**黄底深字**胶囊，文案固定：
   `本地演示数据 · 未连接后端`（11px 等宽不必，正文 11px、`--he-color-warning` 8% 底 + 36% 描边 + 本色字，见视觉规范 5.3 语义芯片）。
   - 桌面：与版本胶囊同排；移动 compact 导航放不下时缩写为 `演示数据`，但**点击展开完整文案**（wd-notify 或 popover 均可，命中 ≥44px）。
   - 该胶囊由演示层开关驱动（`isDemoMode()`，见 2.0），生产构建（`import.meta.env.DEV === false`）不渲染。
2. **关键页 notice**（`AppNotice tone="warn"`，12px，页头下方第一块，不可折叠）：
   - 首页 HUD 来源行上方、plan 需求卡顶部、gear 汇总条上方、trips 页头下、insole 声明条内合并展示、account 未登录卡顶部。
   - 统一文案：`当前为本地演示数据：内容仅供界面演示，不代表真实路线、天气或账号服务；刷新页面后新增/修改的数据将重置。`
   - routes / route/detail 可复用页头说明行（示例档案声明 + 演示标注合并为一句，避免双 notice 堆叠）。
3. **数据来源标注**：演示层返回的所有 `source` 字段自带「演示」字样（见第 2 章逐接口），前端只渲染响应字段，不自行编造（N18/N24）。

### 1.2 演示账号流程（与真实契约 UI 行为一致）

- `meta.auth.devMode=true`、`smtpConfigured=false`（演示层固定返回）。账号页显示**演示提示条**（黄 notice）：
  `演示模式：邮件服务未连接，验证码直接展示在下方（devCode），不发送真实邮件。`
- 获取验证码成功后，响应 `devCode`（6 位数字）以**等宽加粗**展示在提示条内，附「填入验证码」链接（点击写入输入框并聚焦提交按钮）。文案沿用现有实现：`本次验证码为 123456，点击此处可直接填入。`
- **倒计时/重发间隔照真实契约**：`resendAfter=60` 秒冷却、`expiresIn=600` 秒有效；按钮立即变 `重新获取 (60s)` 并禁用，截止时间戳持久化（见 3.8.3）；冷却内重复请求返回 429 + `retryAfter`，UI 按 `retryAfter` 对齐倒计时。
- 验证码 HMAC 摘要语义在演示层简化为**明文比对**（内存 Map 存 `email:purpose → {code, expiresAt, attempts}`），但 UI 行为完全一致：错误码 `CODE_INVALID/CODE_EXPIRED/CODE_LOCKED`、5 次错误锁定、过期重取。
- 登录双模式（密码/验证码）、注册、重置密码、设备下线、改昵称、注销全流程可演示（契约见 2.10）。
- **生产不显示**：`devMode=false` 时演示提示条与 devCode 一律不渲染（代码以 `meta.auth.devMode` 驱动，不硬编码）。

### 1.3 内存态与刷新重置提示

- 所有写操作（装备/行程/足垫/账号/LLM 配置）仅存演示层内存 Map；**刷新即重置**。
- 提示位置：① 1.1 的关键页 notice 已含「刷新后重置」；② 每次**写成功 toast** 后不再追加额外提示（避免噪音）；③ account 已登录视图底部固定一行 11px 次要色：`演示账号与数据仅保存在当前页面内存中，刷新后需重新注册/登录。`
- 演示层提供**「重置演示数据」**入口（见 2.0.5 演示控制面板）：二次确认后清空全部内存数据并恢复种子路线，toast「演示数据已重置」。
- clientId 沿用 `getClientId()` 持久化（匿名数据按 clientId 隔离，与真实后端 `get_owner` 语义一致）；演示 token 带 `demo.` 前缀，刷新后按 R7 静默清理。

### 1.4 边界声明挂载矩阵（N21/N23，不可省、不可折叠到不可见）

| 页面 | 声明 | 位置与形式 |
| --- | --- | --- |
| index | 平台非导航/非救援 + 演示路线非官方实时 | HUD 边界折叠（入口显著，视觉规范 3.2-8）+ NASA 署名「非实时」 |
| plan | `plan.boundaries` 全量（5 条） | 页底「行前边界与数据声明」卡，正文 12px 可读 |
| routes / detail | 示例档案 + 来源/核验/更新/置信度/不确定项 | 页头说明 + 详情来源卡（不折叠，N20） |
| gear | 清单/健康提示为参考，不替代专业要求 | 汇总条下 11px 说明行（取 `gear.notes` 语义） |
| insole | **非医疗器械**（`meta.insoleDisclaimer` 全文） | 顶部黄 notice 显著常驻 + 详情底部 disclaimer 11px |
| trips | `report.boundary`「报告为个人复盘参考，不构成安全承诺或医疗建议」 | 报告卡底部 11px |
| account | 隐私与边界三条（沿用现有文案） | 页底卡 |
| 应急卡 | `emergencyCard.boundary` | 卡内黄字 + 复制文本必须包含（N57） |

文案红线：全站禁用「诊断/治疗/预防/保命」与导航/救援承诺表述；推荐一律展示来源、更新时间、不确定项与适用边界。

---

## 2. 演示数据层行为契约（逐接口仿真规格）

### 2.0 层架构与通用规则

#### 2.0.1 拦截点与开关

- 新增 `src/demo/` 目录：`demo-client.ts`（路由分发）、`demo-db.ts`（内存数据 + 种子）、`demo-planner.ts`（评分/装备/检查单/应急卡规则移植）、`demo-insole.ts`（确定性模拟移植）、`demo-auth.ts`、`demo-panel.ts`（控制面板状态）。
- **拦截位置**：`src/api/http.ts` 的 `request<T>()` 入口处：
  ```ts
  // 仅 DEV 生效；生产构建走真实 uni.request，演示代码不参与运行
  if (import.meta.env.DEV && demoEnabled()) return demoRequest<T>(path, options);
  ```
  `demoEnabled()` 默认 true（DEV），可被 `VITE_DEMO=0` 关闭以便本地联调真实后端。**不改任何接口路径/字段/方法**（N17）；页面与 api/index.ts 无感知。
- 种子数据：把 `backend/app/data/seed_routes.json` **复制**为 `src/demo/seed-routes.json`（11 条路线 + activities，内容不改），构建期 import。后端目录只读，不得修改。
- 演示层返回的 Promise 行为与真实 request 一致：成功 resolve payload；失败 reject `Error(message)`，message 取 `error.message`（中文）。**错误对象需附带 `code/status/retryAfter`**（建议自定义 `DemoApiError extends Error`），供 429 倒计时与 401 会话失效分支使用；http.ts 现有 401 清 token 逻辑对演示层同样生效。

#### 2.0.2 模拟延迟（固定值，便于步骤 3.6 请求计数断言）

| 接口类 | 延迟 |
| --- | --- |
| meta / health / platforms | 120ms |
| routes 列表 / 详情 | 250ms / 200ms |
| brief/parse | 220ms |
| plan | 700ms |
| weather | 300ms |
| agent/chat | 900ms |
| gear / trips / insole 读 | 200ms |
| 全部写操作（POST/PUT/DELETE） | 250ms |
| insole/simulate | 600ms |
| verification-code / register / login / reset | 300ms |
| llm/test | 800ms |

延迟用 `setTimeout` 实现；**不引入随机抖动**（可复现）。演示面板可开「慢速网络 ×3」开关用于观察 loading/骨架。

#### 2.0.3 数据所有权与隔离

- 匿名：`owner = clientId`（X-Client-Id）；登录后 `owner = userId`。**登录/注册后匿名数据不自动合并**（I02），与真实后端一致。
- 内存表：`users / sessions / codes / gear / trips / insole / llmConfigs`，全部 Map；刷新即空。
- 预置演示数据：为让首屏不空，**匿名 owner 首次访问 gear/trips/insole 时播种**：
  - gear：3 条（鞋靴 1 条 distanceKm=520「关注」、鞋垫 1 条 uses=82「关注」、匹配袜 1 条 washCount=12「良好」），用于演示健康三档与置顶；
  - trips：1 条已完成行程（武功山金顶穿越，plan/actual 有差值，报告可展开）；
  - insole：1 条 walk 600s seed=42 的模拟会话。
  - 播种数据同样标注演示身份；「重置演示数据」后重新播种。登录后的新账号 owner 不播种（演示空态路径）。

#### 2.0.4 统一错误格式

所有失败返回 `{ error: { code, message, retryAfter? } }` 语义（演示层以 DemoApiError 承载），文案逐接口见下文；网络级失败（演示面板注入）message 固定 `网络开小差了，请检查连接后重试`（I02）。

#### 2.0.5 演示控制面板（DEV 专属，故障注入与场景开关）

- 入口：AppNav 演示胶囊**长按/点击**打开 `wd-popup` 小面板（桌面右下浮动按钮「演示」亦可，二选一，实现取前者）。面板标题 `演示控制（仅开发环境）`。
- 开关与动作（全部内存态）：
  1. `下一次请求失败`：注入一次网络错误（任意接口），用于演示每页 error 态 + 重试；
  2. `天气不可用`：weather 与 plan.weather 强制 `available:false`（reason 见 2.5）；
  3. `慢速网络 ×3`：延迟乘 3；
  4. `使当前登录失效`：撤销当前 session（下次受保护请求 401 TOKEN_INVALID，演示并发 401 只提示一次）；
  5. `清空业务数据`：gear/trips/insole 清空（演示空态）；
  6. `重置演示数据`：全量重置 + 重新播种（二次确认）。
- 面板本身遵守模态焦点规则（3.1.4）；生产构建不打包入口。

### 2.1 系统：getMeta / getHealth / getPlatform

| 函数 | 演示响应要点 |
| --- | --- |
| `getHealth()` | `{status:'ok', name:'山野智途', version:'v0.0.3', stage:'test', time:ISO}` |
| `getMeta()` | 完整 `Meta` 契约：`version:'v0.0.3'`、`stage:'test'`、`versionScheme:'主版本.预发布版本.测试版本'`；`technology` 四字段照抄后端 system.py（agent 写 `DeepSeek Harness (DSH) Python SDK`，**另加演示注记**放 `agent.note`）；`activities` 取种子（徒步登山/越野跑/骑行/滑雪/自驾/攀岩/水上）；`gearCategories` 10 类（鞋靴/鞋垫/匹配袜/背负/服装/照明/导航/急救/露营/其他）；`insoleProtocol:'insole-feature-frame-v1'`；`insoleDisclaimer` 取后端全文（「智能足垫为运动辅助与安全提示硬件，不是医疗器械……」）；`boundaries` 取 planner.BOUNDARY_NOTES 5 条全文；`routeCount:11`；`platforms` 四端矩阵（h5/desktop/app/mp-weixin，label/features/notes 照抄 services/platforms.py 语义，当前端 ready）；`auth:{emailVerification:true, smtpConfigured:false, devMode:true, codeTtlSeconds:600, tokenTtlHours:168, providers:['email-code','password']}`；`agent:{mode:'demo-rule-fallback', enabled:false, available:false, model:'deepseek-flash', deepseekConfigured:false, customLlm:true, sdk:[…四 SDK], fallback:'rule-agent', note:'演示模式：未接入真实 LLM，摘要由规则引擎生成'}` |
| `getPlatform(p)` | p 在四端内 → `{platform:矩阵[p], all:['h5','desktop','app','mp-weixin']}`；否则 404 `PLATFORM_NOT_FOUND`「未知的客户端平台」 |

### 2.2 路线：listRoutes / getRoute

- `listRoutes()` → `{version:'v0.0.3', routes:种子11条}`，字段与 `Route` 契约完全一致（含 elevationProfile/track/source/updatedAt/confidence/uncertainty/rescue/exits/supplies）。**种子 source.label 已是「公开资料整理（示例档案）」，原样返回**（N24）。
- `getRoute(id)` → `{route}`；id 不存在 → 404 `ROUTE_NOT_FOUND`「路线不存在或已下线」。
- 11 条 id 清单（供测试）：`songshan-sanhuangzhai / wugongshan-jinding / moganshan-gudao / xiangshan-zhiwuyuan / macauleishan / moganshan-trailrun / qiandaohu-cycling / chongli-taohua / zheduoshan-drive / yangshuo-climbing / riyuewan-surf`。

### 2.3 需求解析：parseBrief(text)

- 移植 `planner.parse_brief_text()` 全部正则规则（运动类型 7 组、半天/一日/周末/「N小时」、体能三档、同行四类、预算 `(?:预算|花费)\s*(\d{1,6})`、日期 `20\d{2}-\d{2}-\d{2}`、目的地词表 PLACE_WORDS 18 词）。
- 响应 `{brief, hints, followUps}`：
  - `brief`：`PlanBrief` 全字段（query/parsedHints/activity/hours/fitness/date/party/budget/riskTolerance/ownedGear/emergencyContact/placeHints），未识别字段给空值（hours/budget=null，字符串=''）；
  - `hints`：中文识别提示数组，文案照抄后端（如「运动类型识别为「徒步登山」」「预算识别为约 500 元」「目的地线索：嵩山」）；
  - `followUps`：按 `build_follow_ups()` 规则——activity 缺失/不限、hours 缺失、fitness 缺失、party 缺失、date 缺失各产出一条 `{field, question, options}`，question 与 options 文案照抄后端（hours options `['4','6','8','12','16']`，date options `[]`）。
- 空文本 → `{brief:空草稿, hints:[], followUps:全部5条}`，不报错。
- **防抖 400ms 与 seq 丢弃在页面侧实现**（3.3），演示层只负责 220ms 延迟响应。

### 2.4 规划：createPlan(brief)

移植 `planner.py` 全链路，输出完整 `PlanResponse`。规则参数（工程师照抄，不得自创）：

1. **normalize_brief**：query≤300 字；activity 白名单（含「不限」）；hours 合法域 `(0.5, 72]`，越界→null；budget 合法域 `(0, 100000]`，越界→null；date 需 `YYYY-MM-DD` 且真实存在；fitness/party/riskTolerance 白名单回退（riskTolerance 默认「均衡」）；ownedGear 去重≤20 项；emergencyContact≤100 字。**越界不报错、静默回退**（与后端一致）；前端在输入侧先行内联校验提示（3.3.4），两层不矛盾。
2. **五维评分 score_route**（满分 25/25/15/20/15）：
   - 体能：难度 rank（新手1/进阶2/挑战3）≤自评→25；高一档→12；高两档→4；未填自评→14 + 不确定项「未填写体能自评，暂按“进阶”均衡假设评分」。
   - 时间：`ratio = durationHours / hours`；≤1→25；≤1.25→14；>1.25→4；未填→14 + 不确定项。
   - 季节：date 月份→春3–5/夏6–8/秋9–11/冬12–2；在 bestSeasons→15，否则 6；未填 date→10 + 不确定项「按当前月份估算」。
   - 风险：RISK_SCORE 表——保守{低20,中12,高3}、均衡{低20,中16,高6}、进取{低18,中18,高12}。
   - 补给：`min(6, exits数×3) + min(4, supplies数×2) + (信号良好5/一般3/其他1)`。
   - reasons/cautions/uncertainties 文案模板照抄 planner.py（含「体能匹配：…」「时间可行：预计 6h ≤ 可支配 8h」等）。
   - confidence：总分≥78 且体能+时长齐→高（原低→中）；总分<50→低；否则沿用路线 confidence。
3. **三方案选择 recommend_routes**：先按 activity 过滤，再按目的地关键词（placeHints + SHORT_PLACES 10 词）匹配 name/region/summary/highlights；无匹配→回退同类型备选 + note「未找到与输入目的地直接匹配的路线，以下为同类型备选方案。」；单条匹配→note「已按目的地关键词筛选；如需更多备选可放宽目的地限制。」。排序 `(-score, durationHours)`，去重选角：
   - `steady` 稳妥：难度≤自评 且 耗时≤hours 的最高分；兜底取剩余最高分；
   - `challenge` 挑战：难度≤自评+1 且 耗时≤hours×1.15 且 难度≥steady；兜底取剩余 ascentM 最大；
   - `bailout` 保底撤退：剩余第一条；兜底取难度/耗时/里程最小。
   - role 文案：`稳妥方案 / 挑战方案 / 保底撤退方案`；候选为空 → `options:[]` + note「当前条件下没有可推荐的路线，请放宽运动类型或补充需求。」（前端渲染空态，见 3.3.6）。
4. **装备 gear（build_gear_list 移植）**：BASE_ITEMS 6 项 + BY_ACTIVITY 每类 2–3 项 + 条件项（重装/≥10h→重装背包+露营；川/甘孜/江西或滑雪/自驾/高风险→保暖中层+保温毯；高风险→通信冗余；家庭/团队→团队公共补给），数据照抄 gear.py。`owned = ownedTag ∈ brief.ownedGear`；gaps=非已有且非可选，priority 按序 1..n；`estimatedCost.low/high = Σ gaps.priceRange[0/1]`；summary `{total, owned, missingRequired, estimatedCost}`；notes 2–4 条照抄。**预算仅用于前端对照展示（缺口区间 vs 预算），不参与评分**。
5. **检查单**：固定 10 项（check-open/weather/route/offline/light/water/gear/aid/emergency/exit），label/detail 照抄 `build_checklist()`，detail 内插路线 region/rescue.phone/exits[0]；`done:false`。
6. **应急卡 emergencyCard**：`{contact: brief.emergencyContact || '（请填写紧急联系人姓名与电话）', meetingPoint:'（请与同行者约定集合点与最晚返程时间）', routeName, region, planSummary:'12 km · 爬升 760 m · 预计 6 h · 风险中', nearestRescue:route.rescue, exits, boundary:'紧急通知依赖通信条件，可能失败；遇险请第一时间拨打当地救援电话并向同行者求助，本平台不替代专业救援。'}`。
7. **weather**：按首选项 route.center 调 2.5 演示天气，附 `targetRouteId/targetRouteName`。
8. **ai**：固定 `{mode:'rule-engine', enabled:false, note:'演示模式：未接入 LLM 摘要，结论由可解释规则引擎生成（接后端后自动启用摘要）。'}`（R6）。
9. **summary/conditions/followUps/preliminary/boundaries/generatedAt**：照抄 build_plan()；`preliminary = activity不限 || !hours || !fitness`；headline「为你生成 3 套可解释方案」；conditions 7 项（含「未填写/未选择」占位文案）。

### 2.5 天气：getWeather(lat, lon, date)

- **演示固定窗口**：以运行当日为第 1 天生成 7 天确定性数据（用日期做种子的简单 PRNG，同一天内结果稳定）：
  - `weatherCode` 在 [0,1,2,3,61,80] 轮转；`weather` 用后端 WEATHER_TEXT 映射；tempMin/Max 按季节基线 ±3℃；precipitationMm 0–12；windMaxKmh 8–26。
  - 风险阈值照抄 `evaluate_day_risk()`：code≥95 雷暴 / 降水≥20 强降水 / 风≥38 大风 / 高温≥35 / 严寒≤−5（演示数据正常不触发，面板可注入「恶劣天气日」把第 2 天设为 code95+降水25 用于演示预警条）。
- `source:'本地演示固定窗口（非实时，未连接 Open-Meteo）'`、`fetchedAt:ISO`、`available:true`。
- `targetDate/target`：date 在窗口内→命中日；date 超窗→`target:null` + note「出发日期 xxx 不在未来 7 天预报窗口内，临近出发时请重新查看天气。」；无 date→window 前 3 天 risks 汇总为 warnings（≤6 条，照抄 `_select_target_day`）。
- `note:'天气为演示固定数据，存在不确定性；出行前请复核官方预警。'`
- **降级**：面板「天气不可用」开启或坐标非法（|lat|>90/|lon|>180/非数值）→ `{available:false, source:同上, reason:'演示模式：天气服务未连接'（坐标非法时 '缺少有效坐标'/'坐标超出范围'）, fetchedAt, uncertainty:'天气数据暂不可用或已过期；请以当地气象部门与现场信息为准。'}`。**UI 只显示不可用 + reason，不编造**（N19）。

### 2.6 Agent：agentChat(message, brief?)

移植 `agent.py` 规则层（不做 LLM 调用，R6）：

- **意图路由**：关键词表照抄 INTENTS（insole/weather/gear/account，其余 plan）；trace 首条恒为 `{tool:'intent_router', args:{message:前80字}, summary:'识别意图：plan'}`。
- **plan 意图**：trace 依次 `parse_brief → search_routes → build_plan → fetch_weather → gear_advice → build_checklist`（summary 文案照抄 `_plan_tools`），`plan` 字段 = 2.4 完整 PlanResponse；`reply` = 确定性多行草稿（首选/备选/装备缺口/天气/注意/不确定项/边界行，照抄后端 lines 模板）。
- **weather 意图**：`_find_route` 同规则（路线名/地区/短词/类型匹配）；找不到→追问回复；找到→演示天气窗口多行文本；不可用→降级文案。
- **insole 意图**：模拟 300s（含「跑/越野」→run），reply 含步数/步频/BI/峰值冲击/触地/步频变化 + hints + disclaimer 全文。
- **gear 意图**：读当前 owner 账本汇总 + 以匹配路线为例的清单摘要（照抄后端 lines）。
- **account 意图**：固定账号能力说明文案（照抄后端）。
- **收尾 trace**：恒追加 `{tool:'llm_summarize', args:{fallback:'rule-agent'}, summary:'演示模式：未接入真实 LLM 摘要，已回退规则 Agent'}`；若当前用户已保存自定义 LLM 配置，summary 改为 `检测到你的模型配置（sk-…末4），演示模式不发起真实调用，已回退规则 Agent`（**只出现掩码**）。
- 响应：`{reply, mode:'rule-agent', model:'', trace, generatedAt, plan?}`；reply 末尾追加一行 `（本地演示数据：回复由规则引擎生成，未调用真实模型。）`。
- 空 message → 400 `INVALID_MESSAGE`「请输入 1–500 字的问题」（前端已先校验，此为兜底）。

### 2.7 装备：listGear / createGear / **updateGear(新增)** / deleteGear

- `listGear()` → `{items:[enrich_gear…], summary:{count, totalCost:Σprice 保留2位, attention:health.level!=='良好' 的件数}}`。
- `createGear(data)` → 201 `{item}`；校验照抄 `sanitize_gear_input`：name 必填≤80（空→400 `INVALID_GEAR`「装备名称不能为空」）；category 白名单 10 类（默认「其他」，非法→「装备类别无效」）；brand≤60/size≤30/purchaseDate≤10/notes≤300；purchasePrice/uses/distanceKm/washCount 非负数值（非法→0）。缺省字段补 0/''。
- **`updateGear(id, data)`（api/index.ts 新增 `put<{item:GearRecord}>('/api/gear/'+id, data)`，R5）**：部分更新，name 若传则仍必填；不存在→404 `GEAR_NOT_FOUND`「装备记录不存在」；返回 enrich 后的完整 item。
- `deleteGear(id)` → `{ok:true}`；不存在→404 同上。
- **enrich_gear 健康规则（R2，照抄 ledger.py）**：
  | 类别 | 关注 | 建议更换 |
  | --- | --- | --- |
  | 鞋靴 | distanceKm≥450 | ≥650 |
  | 鞋垫 | uses≥70 | ≥100 |
  | 匹配袜 | washCount≥30 | ≥45 |
  | 其他各类 | uses≥200 | —（无此档） |
  - health.text 文案照抄 ledger.py 四组；`metrics:{costPerUse: price/uses（uses>0 否则 null）, costPerKm: price/distance（>0 否则 null）, totalCost:price}`，均 round2。
  - **前端不重复计算健康/成本，一律渲染返回值**（I01）。

### 2.8 行程：listTrips / createTrip / updateTrip / deleteTrip

- `createTrip(data)` → 201 `{trip}`（含 report）；title 空→400 `INVALID_TRIP`「行程标题不能为空」（title 缺省取 routeName）；plan 四字段 float 化；actual 缺省 `{distanceKm:0, ascentM:0, durationHours:0}`；gearUsed≤50；status ∈ planned/completed。
- `updateTrip(id, data)` → `{trip}`；支持 title/status/actual（数值非法回退旧值）/feedback（浅合并）/gearUsed；**每次更新后重算 report**（后端语义）；不存在→404 `TRIP_NOT_FOUND`「行程不存在」。
- `deleteTrip(id)` → `{ok:true}` / 404。
- **report.lines 生成规则（照抄 build_trip_report）**：
  1. `里程：计划 12 km，实际 13.5 km（多 1.5 km）。`（diff≥0 用「多」，否则「少」，abs 保留 1 位）；
  2. `耗时：计划约 6 h，实际约 7.2 h。`；
  3. `状态：已完成；装备使用记录 3 件。`
  - suggestions：实际耗时>计划×1.2→「实际耗时明显长于计划：下次预留更充裕的返程余量，或选择更短路线。」；feedback.issue 非空→「已记录本次问题：建议在下次出发检查单中重点核对相关装备与路段。」；comfort≤2→「足部舒适度偏低：检查鞋靴尺码、袜层搭配与鞋垫状态，必要时更换耗材。」；全空→「本次计划与执行基本一致，继续保持行前检查与记录习惯。」
  - `boundary:'报告为个人复盘参考，不构成安全承诺或医疗建议。'`、generatedAt ISO。

### 2.9 足垫：listInsole / simulateInsole / **getInsoleSession(新增)**

- `simulateInsole(activity, durationSec, seed?)`（R5：签名扩展可选 seed，POST body `{activity, durationSec, seed}`）→ 201 `{session}`：
  - **durationSec 夹取 30–1800**（后端语义；前端先校验提示，见 3.6）；activity ∈ walk/run。
  - **确定性模拟移植 `simulate_insole_session()`**：walk 基线 {cadence108, contactMs272, impactG2.4, zones[112,55,92,30]}；run 基线 {cadence168, contactMs222, impactG3.7, zones[88,62,128,40]}；疲劳因子 progress>0.66 后线性升至 1（步频 −8%、触地 +7%、冲击 +6%、右侧负荷 −5%）；左右 scale 1.03/0.97 ± 噪声。**同 seed 两次结果必须完全一致**（步骤 2 断言）。PRNG 可用 mulberry32(seed) 替代 Python random（允许数值差异，但同 seed 自洽、统计形态一致：walk 步频≈108、run≈168，BI≈+0.03，后程步频变化≈−2.7%）。
  - metrics 全字段照 `InsoleMetrics`：protocol/durationSec/frames/steps/avgCadence/balanceIndex(3位)/loadShare/pressureByZone(四区顺序 heel→midfoot→forefoot→toes，label 足跟/足弓/前掌/趾区)/avgContactMs/peakImpactG/cadenceChangePct/hints/confidence/disclaimer。
  - **hints 阈值（R3）**：cadenceChangePct≤−5→疲劳提示；|BI|≥0.1→左右负荷提示；peakImpactG≥5.5→冲击提示；全无→「本次步态与负荷指标相对平稳，建议结合主观感受继续观察趋势。」文案照抄 insole.py。
  - `confidence:'演示数据（特征帧）'`；`disclaimer` = meta.insoleDisclaimer 全文；session `{id, name:'模拟徒步 10 分钟'（run→'模拟越野跑 N 分钟'）, activity, source:'simulated', metrics, createdAt}`。
  - **演示告警路径**：seed 输入框旁提供「演示告警样本」快捷（面板或 seed=888888 约定）：生成 run 1800s 且疲劳加剧参数（步频降幅×2.2、右负荷 −12%、冲击×1.6），使三项阈值全部触发，用于演示危险色 + 小三角 + 三档预警。该样本 `name:'模拟越野跑 30 分钟（告警演示）'`。
- `listInsole()` → `{items}`（含完整 metrics，列表切换无需再请求）。
- **`getInsoleSession(id)`（新增 `get<{session}>('/api/insole/sessions/'+id)`）**：缺字段时兜底；不存在→404 `INSOLE_NOT_FOUND`「足垫记录不存在」。
- `POST /api/insole/sessions`（真实帧上传）本轮前端无入口，演示层可返回 501 `NOT_IMPLEMENTED`「演示模式不支持真实特征帧上传」，不阻塞任何页面。

### 2.10 账号全流程：requestCode / register / login / logout / getMe / updateMe / listDevices / revokeDevice / resetPassword / deleteAccount

内存语义照抄 auth.py（HMAC/scrypt/JWT 简化为明文比对 + `demo.` 前缀 token，UI 行为一致）：

| 接口 | 演示行为 |
| --- | --- |
| `requestCode(email, purpose)` | 邮箱 normalize（trim+lower）。register 且已注册→409 `EMAIL_TAKEN`「该邮箱已注册，请直接登录或使用邮箱验证码登录」；login/reset 且未注册→404 `ACCOUNT_NOT_FOUND`「该邮箱尚未注册」；60s 内重发→429 `CODE_TOO_FREQUENT`「验证码发送过于频繁，请 N 秒后再试」+ retryAfter。成功：生成 6 位随机码存内存（TTL 600s），返回 `{sent:false, purpose, expiresIn:600, resendAfter:60, message:'演示模式：邮件服务未配置，验证码通过 devCode 返回', devCode:'123456'}` |
| `register({email,code,password,nickname?})` | 验证码校验：无记录→400 `CODE_INVALID`「验证码无效，请重新获取」；过期→400 `CODE_EXPIRED`「验证码已过期，请重新获取」；错 5 次→429 `CODE_LOCKED`「尝试次数过多，请重新获取验证码」；不匹配→400 `CODE_INVALID`「验证码不正确」（attempts+1）。密码 <8 位→400 `INVALID_PASSWORD`「密码至少 8 位」。成功 201：建 user（nickname 缺省邮箱前缀≤30）+ session，返回 `{token:'demo.xxx', expiresAt:now+168h, user, session, platforms:四端矩阵}` |
| `login({email,password?|code?})` | 用户不存在或密码/验证码错→401 `INVALID_CREDENTIALS`「邮箱或密码/验证码不正确」；两者皆空→400 `CREDENTIALS_REQUIRED`「请输入密码或邮箱验证码」；验证码走同一校验链。成功同 register 载荷（**每次登录新建 session**，设备列表可演示多端） |
| `logout()` | 撤销当前 session → `{ok:true}`；未登录→401 `AUTH_REQUIRED`「请先登录账号」 |
| `getMe()` | 有效 token → `{user, session(current:true), platforms}`；无效/过期/已撤销→401 `TOKEN_INVALID`「登录已过期，请重新登录」（**http.ts 清 token，页面只提示一次**，I02/N56） |
| `updateMe(nickname)` | ≤30 字，返回 `{user}`；空昵称→400「昵称不能为空」 |
| `listDevices()` | 当前用户全部未过期未撤销 session，`current` 标记当前；平台芯片用 X-Client-Platform |
| `revokeDevice(id)` | 撤销→`{ok:true}`；不存在/已撤销→404 `SESSION_NOT_FOUND`「设备会话不存在或已退出」；**当前设备后端也允许撤销，但 UI 必须禁用入口**（N54，前端责任） |
| `resetPassword({email,code,newPassword})` | 校验链同上；成功撤销该用户**全部** session → `{ok:true, message:'密码已重置，请使用新密码重新登录'}` |
| `deleteAccount(password)` | 密码错→401 `INVALID_CREDENTIALS`「密码不正确，无法注销账号」；成功删除 user + 名下 gear/trips/insole/llm → `{ok:true, message:'账号及关联的装备、行程、足垫记录已删除'}` |

### 2.11 自定义 LLM：getLlmConfig / saveLlmConfig / deleteLlmConfig / testLlmConfig

- `getLlmConfig()` → `{config:{mode:'default', baseUrl:'', model:'', apiKeyMasked:'', apiKeySet:false, updatedAt:''}, defaults:{engine:'rule-agent', model:'deepseek-flash', dsh:{engine:'DeepSeek Harness Python SDK', enabled:false, available:false, model:'deepseek-flash', deepseekConfigured:false}, sampleBaseUrl:'https://api.openai.com/v1', sampleModel:'gpt-4o-mini'}}`（未登录 401）。
- `saveLlmConfig({mode,baseUrl?,apiKey?,model?})`：
  - mode='default' → 清空配置，message「已恢复平台默认模型」。
  - mode='custom' 校验链（**错误文案照抄 llm_config.py**，前端原样显示 message）：
    - baseUrl 空→400 `LLM_BASE_URL_REQUIRED`「请填写 OpenAI 兼容接口地址（例如 https://api.openai.com/v1）」；
    - 非 http(s) 完整 URL / 含账号密码 / 含 query/fragment→400 `LLM_BASE_URL_INVALID` 对应文案；
    - `http://`→400 `LLM_BASE_URL_INSECURE`「自定义接口必须使用 HTTPS（本机联调例外）」；
    - localhost/127.0.0.1/::1/0.0.0.0/内网 IP（10./172.16–31./192.168.）/.local/.internal/.localhost/.home.arpa→400 `LLM_BASE_URL_BLOCKED`「不允许配置本机或内网地址」（演示层用正则+IP 段判断替代 DNS 解析，语义一致）；
    - model 不匹配 `^[A-Za-z0-9][A-Za-z0-9._:/-]{0,79}$`→400 `LLM_MODEL_INVALID`「模型名称格式无效（仅支持字母、数字、点、冒号、斜杠、横线、下划线）」；
    - apiKey 首次必填（空且无已存→400 `LLM_API_KEY_REQUIRED`「首次启用自定义模型时必须填写 API Key」）；长度 8–256 且无空白，否则 400 `LLM_API_KEY_INVALID`「API Key 格式无效（8–256 位，不含空白字符）」；留空且已存→沿用旧 key。
  - 成功：**只存内存 + 只回掩码** `apiKeyMasked:'sk-…'+末4`，响应任何位置不得出现完整 Key（N25/N60）；message「模型配置已保存」。
- `deleteLlmConfig()` → 清空 + message「已清除自定义模型配置」。
- `testLlmConfig()`：未保存 custom→400 `LLM_NOT_CONFIGURED`「请先保存自定义模型配置后再测试」；已保存→**演示响应**（800ms 后）`{ok:true, model:配置model, reply:'连接成功（演示模拟，未发起真实请求）', latencyMs:800}`；面板「下一次请求失败」可注入 502 `LLM_TEST_FAILED`「模型接口调用失败（演示注入），请检查地址、密钥与模型名」用于演示失败分支。**测试不改动已保存配置**。

### 2.12 每页错误/空态可触发路径汇总（验收用，每页 ≥1）

| 页面 | 错误路径 | 空态路径 |
| --- | --- | --- |
| index | 面板「下一次请求失败」→ meta/routes 加载失败 notice+重试（地球照常渲染） | —（路线恒 11 条；清空业务数据不影响路线） |
| plan | 预算输入 200000 / 时长 0.2 → 内联校验；面板注入 → 生成失败 notice+重试保留输入；activity=攀岩+query「嵩山」→ 无匹配备选 note | 条件过严（面板「清空业务数据」不影响；用 activity=水上+hours=0.6）→ options 可能仍非空，**标准空态用 options:[] 注入开关**（面板加「规划返回空方案」） |
| routes | 面板注入 → 列表错误+重试 | 筛选组合「滑雪 + 地区浙江」→ 0 条空态+清除筛选 |
| route/detail | URL `?id=not-exist` → 404「路线不存在或已下线」+返回路线库；缺 id 同 | — |
| gear | 表单空 name 提交 → 内联「装备名称不能为空」；面板注入 → 提交失败保留表单 | 面板「清空业务数据」→ 空态+「登记装备」CTA |
| insole | durationSec 输入 10 → 夹取提示；seed 输入 -1 → 内联「种子需为非负整数」；面板注入 → 生成失败保留参数 | 新登录账号（无播种）→ 历史列表空态 |
| trips | 编辑实际数据填负数 → 内联「数值不能为负」；面板注入 → PUT 失败保留表单 | 新登录账号 / 清空业务数据 → 「还没有行程」+去规划 CTA |
| account | 非法邮箱 `abc@` → 内联；未注册邮箱取 login 码 → 404；错码 → 400；冷却重发 → 429 倒计时；面板「使当前登录失效」→ 并发 401 只提示一次；LLM `http://` 保存 → 400 message | 未登录即设备/LLM 区不渲染（登录引导卡）；新账号设备仅当前设备 |

---

## 3. 逐页交互规范（I01–I12 落地）

### 3.1 通用交互铁律（全站强制，I01/I02/I11）

#### 3.1.1 反馈与单飞

- 任何可点元素 **100ms 内**出现按压/变亮反馈（active 下压 1px，视觉规范 5.1–5.4）。
- 异步动作立即 loading：按钮**宽度锁定**（渲染前测宽设 min-width）+ 内联 `wd-loading` 16px + 文案（「生成中…」「保存中…」「发送中…」）；只锁触发区，不锁整页（允许切标签/返回）。
- **单飞**：`if (busy) return;` 事件守卫 + disabled 双保险；请求未返回前重复触发**直接忽略**（不只是禁用外观）。封装进 `AppButton`（loading prop + 内部守卫）与页面 action 函数。
- 同资源重复 GET 合并（模块级 pending Promise 缓存）；带自增 seq 丢弃过期响应（见 3.3.2）；H5 可用 AbortController，小程序用 seq 比较（`requestTask.abort()` 可选）。
- 失败：**保留已填内容 + 内联错误 + 手动重试按钮**，不自动重试、不死循环。
- 写成功后健康/成本/报告/指标**一律用服务端返回值渲染**，前端不重复计算（N17/I01）。

#### 3.1.2 会话与请求头（I02）

- 启动：`restoreSession()` 读 token + 持久 clientId；有 token 调 `getMe()` 校验。演示层按 R7 先静默清理刷新残留的 demo token。
- 每请求带 `X-Client-Id`、`X-Client-Platform`（h5/desktop/app/mp-weixin）、有 token 带 `Authorization: Bearer`（http.ts 现状保留）。
- **401 TOKEN_INVALID**：清 token/user，清空依赖登录态的列表与选中，**保留正在填写的表单草稿**；并发多个 401 **只提示一次**「登录已过期，请重新登录」（模块级 `notified401` 标志，登录成功后复位；用 `wd-notify` danger，不用 toast 堆叠）；不静默显示旧数据（N26/N56）。
- 登录/注册成功：立即 `setSession` → 重拉当前页数据 → 标记业务页 dirty（5.3）；匿名数据不合并。
- 错误文案统一取 `err.message`；网络失败「网络开小差了，请检查连接后重试」；429 用 `retryAfter` 倒计时禁用；503 提示「邮箱服务未配置」（演示模式不会出现，代码保留分支）。

#### 3.1.3 加载/空/错/成功四态（A09，版式同位不跳动）

- 首屏数据立即骨架（**延迟 120ms 出现**避免闪烁；按钮反馈即时）；局部操作（筛选/展开/切标签）不整页骨架。
- 骨架同构（卡片=芯片条+标题条+指标块）；禁页面级「加载中…」纯文字。
- 空态=等高线插画+标题+说明+1 主按钮；错误=图标+标题+中文 message+重试；三者共用同一版式位置。
- 增删改成功**就地更新** + 刷新 summary，不整页 reload 闪屏（N53）。
- `onShow` 仅首次或 dirty 时重拉（5.3 dirty 注册表）。

#### 3.1.4 弹层焦点与键盘（I11/N58，H5 全量、小程序降级）

- 打开模态/sheet：焦点移入**首个可交互字段**；Tab 循环锁定在弹层内（H5 focus trap）；背景滚动锁定；遮罩 `rgba(1,3,10,.72)+blur(6px)`。
- 关闭（按钮/取消/遮罩/Esc）：焦点**还原到触发按钮**；有未保存改动先确认「放弃修改？」（确认后才丢弃，取消不发请求）。
- Esc 关闭最上层弹层（H5 `#ifdef H5` keydown 监听，卸载时移除）；Enter 提交单行表单（textarea 除外）；确认弹窗 Enter=确认、Esc=取消。
- 小程序无 DOM 焦点管理：降级为「打开时首个输入 auto-focus、关闭后不还原」，其余行为一致（N32 条件编译）。

#### 3.1.5 Toast 与确认策略

- 全站**同一时刻只有一个 toast**（PageShell 挂 wd-toast），相同文案合并；成功 1.5s / 错误 2.5s；位置避开底部 sheet 与安全区（有吸底操作条时 toast 上移）。
- 成功=toast；失败=**inline 错误 + 重试**（不用 toast 承载表单错误）；破坏性操作（删除装备/行程、下线设备、注销、恢复默认 LLM、重置演示数据）=**wd-message-box 二次确认**，确认文案说明后果，取消 0 请求。
- 剪贴板等 H5 可能失败的 API 必须 try/catch + 降级 toast，不让页面报错（N57）。

### 3.2 index 首页（I04 + 视觉规范第 3 章）

**入口与导航**：默认入口与返回兜底；一级导航 reLaunch；HUD 主按钮/快捷入口/详情按钮用 navigateTo（带参，5.1）。

**信息层级**：地球（焦点）→ HUD 路线名 → 指标 → 来源行 → CTA；Dock 与快捷入口为辅助层。

**主流程**：
1. `Promise.all([getMeta(), listRoutes()])`；骨架期间**地球照常渲染**，HUD 显示同构骨架。
2. 成功默认选第一条（`selectedId`）；失败 HUD 内 error notice + 重试（地球不受影响）。
3. 点锚点/胶囊 → **纯本地切换**：`selectedId` 变化 → 地球转向路线中心（沿用 watch）→ 面板 **180ms 交叉淡入**；**不重新请求**。
4. 拖拽旋转 / 滚轮 0.92/1.08 步进 / 双指 0.8–3× / 长按复位（组件现有，不改）；交互中降分辨率、结束恢复；重绘 16ms 合并（现有 schedule）。
5. 右上缩放三键走 `requestGlobeZoom(1.08 / 0.92)`；**复位约定 `requestGlobeZoom(0)`**：globe-control 语义扩展 factor=0 → 组件 watch 分支执行现有 `reset()`（lon=105,lat=28,zoom=1）。这是展示层信号消费分支，不改投影/交互 .ts（N28 合规，视觉规范 3.4 方案 B 配套）。
6. Dock 选中项仅横向 `scroll-into-view`，**不带动整页滚动**。
7. 「用此路线生成方案」→ `navigateTo('/pages/plan/plan?routeName=…&activity=…&region=…')`（encodeURIComponent）；「查看路线详情」→ `detail?id=`。
8. **「回到地球」定位**：从 plan/detail 返回首页时带 `index?focus=<routeId>`（5.1），index onLoad 读 focus → 设 selectedId → 地球转向该路线中心 + Dock 滚入可见；focus 非法/缺失 → 安全回退默认第一条，不白屏。

**状态机**：loading=HUD 骨架（地球正常）；empty=不适用（种子恒 11 条，routes 空数组时 HUD 显示「暂无路线数据」+重试）；error=HUD notice+重试；success=HUD 完整。纹理失败沿用 `renderNotice`+重试。

**防误触**：面板/ Dock /快捷入口点击不穿透画布（层 z-index 见视觉规范 3.1）；锚点命中 ≥44px。

**焦点/键盘（H5）**：Dock 胶囊可 Tab 聚焦，Enter/Space 选中；缩放三键 aria-label「放大地球/缩小地球/复位视角」；画布 `role="application"` + aria-label「3D 地球，拖拽旋转，点击锚点选择路线」。

### 3.3 plan 规划页（I05，最重交互页）

**入口与导航**：一级 reLaunch 进入；首页/详情 navigateTo 带 query 预填。桌面两栏（左 380 吸顶需求卡+Agent 卡，右结果区），移动堆叠+吸底操作条（视觉规范 4.2）。

**信息层级**：需求卡（第一步）→ 结果摘要+AI 徽标 → 三方案卡（第二步）→ 详情标签（装备/检查单/应急卡/天气，第三步）→ 边界声明。

#### 3.3.1 预填与提示

- onLoad 读 `routeName/activity/region`：query 预填「{region} {routeName}，{fitness}，{party}同行」（沿用现有逻辑），activity 白名单校验；顶部显示可关闭 info notice「已从首页带入：嵩山三皇寨—少林寺穿越」，**仍可编辑**。
- 提供「回到地球」幽灵小按钮（需求卡右上角）：`navigateTo('/pages/index/index?focus=<routeId>')`（routeId 由 query 透传或按 routeName 反查；无则不带 focus）。

#### 3.3.2 需求解析（防抖 + seq）

- textarea 输入停止 **400ms**（R1）自动发 `parseBrief`；每次发送 seq+1，响应回来 `seq !== latest` 则**丢弃**；组件卸载 `clearTimeout`（N52）。
- 新响应未回前**保留旧 hints 标签** + 小 loading 图标，不闪烁清空。
- 解析结果只**补空字段**（手动已选值优先）；`hints` 渲染为蓝芯片；`followUps` 渲染为「补一句」描边芯片，点击把问句/选项追加进输入（或直接写入对应字段）并触发重解析。
- **手动快捷条件优先于自动解析**：被手动改过的字段记入 `manualFields` Set，解析回填跳过；条件摘要芯片标注「手动」（11px 灰芯片）。
- 快捷条件芯片组：活动（meta.activities+不限）/时长档位/体能/同行/风险/预算；选中绿底深字+✓；「展开更多」wd-collapse（日期/已有装备/紧急联系人）。

#### 3.3.3 生成方案（单飞 + 旧结果保留）

- 生成按钮单飞、锁宽、文案「生成中…」；已有结果时**顶部细进度条**（wd-progress 不定态或 CSS），**不清空旧结果**。
- 已生成后改任何条件 → 结果区顶部黄提示条「条件已修改，重新生成以更新方案」，旧结果标灰芯片「基于旧条件」；重新生成成功后提示消失、标注移除。
- 成功：选中第一套（steady），**滚动到结果锚点**（只滚结果标题，不滚顶）；分项条入场一次 300ms（reduced-motion 直达）。
- 失败：notice + 重试，保留输入与旧结果。
- 方案卡点击切换**单选**（selected index）；详情标签切换纯本地、不跳顶。

#### 3.3.4 表单校验时机与文案

| 字段 | 时机 | 规则与文案 |
| --- | --- | --- |
| query | 输入时 | ≤300 字计数；超限 maxlength 截断 |
| hours | blur + 提交前 | 数值 0.5–72；越界内联「可支配时长需在 0.5–72 小时之间」 |
| date | blur | `YYYY-MM-DD` 真实日期；非法「日期格式应为 YYYY-MM-DD」 |
| budget | blur + 提交前 | 0–100000；越界「预算需在 0–100000 元之间」 |
| emergencyContact | 提交前 | ≤100 字，无格式强校验 |

校验失败聚焦首个错误字段；**不阻断其它字段编辑**。

#### 3.3.5 检查单 / 应急卡 / 保存行程

- 检查单：勾选即时更新 `n/10`，**0 网络请求**；按 `roleKey` 独立存内存（`checked[roleKey:itemId]`，**用 roleKey 而非 index**，避免方案顺序变化串态）；切方案再切回各自保留；**重新生成后全部重置**；「重置」幽灵小按钮清当前方案勾选。
- 复制应急卡：`emergencyCard` **全字段**格式化（路线/行程/紧急联系人/集合与返程/最近救援/撤离线/边界，沿用现有 copyCard 文本结构）→ `uni.setClipboardData`；成功 toast「应急卡已复制」、失败 toast「复制失败，请长按手动选择」；**500ms 内连点去重**；H5 权限拒绝必须捕获降级（N57）。
- 保存行程：`createTrip`，title 默认 `路线名 · MM-DD`（date 空则 `路线名 · 日期待定`）；单飞；成功 toast「已保存到行程与复盘」，按钮置为「已保存 · 查看行程」（点击 navigateTo trips，**不强制跳转**）；**再次保存去重**（同 plan+同方案+同日期已保存则按钮保持已保存态）；失败保留状态可重试；保存成功 markDirty('trips')。
- 天气不可用：只展示不可用 + reason + 「以官方为准」；**重试靠重新生成**，无独立重试按钮。

#### 3.3.6 状态机

loading=需求卡可用+结果区骨架（首次）/细进度条（再生成）；empty=options:[] → 结果区空态「当前条件下没有可推荐的路线」+「放宽条件」主按钮（聚焦活动芯片）；error=notice+重试；success=完整结果。四态同位。

#### 3.3.7 AgentBox（I05 Agent 段 + I11）

- 输入 **1–500 字**校验：计数 11px，超限禁用发送并红色计数；空文本禁用。
- 发送：追加用户气泡 + 「思考中…」占位气泡（骨架脉冲）；**单飞**（busy 期间发送键禁用，Enter 同样守卫）；成功替换占位为 `reply` + 模式徽标 + 可折叠 trace（wd-collapse，11px 等宽工具名时间线）；失败在对话内显示**错误气泡 + 「重试」**（重发同一句，**不重复插用户气泡**）。
- 出现 `plan` → 气泡下「应用该方案」次按钮，点击**先确认**「将替换当前结果区方案，继续？」→ 确认后 applyPlan + 滚动到结果区。
- 发送后自动滚到对话底部；**桌面 Enter 发送 / Shift+Enter 换行；移动端不拦截回车**（条件编译）。
- 对话历史存模块级 store（切页保留，5.2）；演示模式说明文案常驻卡顶（2.6）。

**焦点/键盘**：方案卡 `role="radio"` + `aria-checked`，方向键切换（H5）；详情标签 wd-tabs 原生可达；检查单 checkbox 原生 Space 勾选；复制按钮 aria-label「复制应急卡到剪贴板」。

### 3.4 routes 路线库 + route/detail（I06）

**routes**：
- 首次进页加载并**缓存到模块 store**；筛选（类型/地区/风险/难度四维芯片）**纯客户端即时过滤**，无网络。
- 无结果：保留筛选条 + 空态「该筛选暂无路线」+「清除筛选」主按钮（一键复位四维）。
- 整卡可点 → `navigateTo('detail?id=')`；**返回时保留筛选与滚动位置**（navigateBack 页面实例存活；reLaunch 场景由 store 恢复，5.2）。
- 状态机：loading=同构卡片骨架 ×6；empty=筛选空态；error=notice+重试；success=网格。
- 键盘：卡片 `tabindex=0` + Enter 进入；筛选芯片 Space/Enter 切换。

**route/detail**：
- onLoad `id` 缺失/非法/404 → **安全回退**：空态「路线不存在或已下线」+「返回路线库」按钮，不白屏不崩溃（N60）。
- 骨架同构（标题+指标+剖面）；吸底 CTA 常驻（主「用此路线生成规划」+次「返回路线库」），safe-area 留白。
- 来源卡与不确定项**可读正文不折叠**（N20）；海拔剖面跨端 CSS 柱 + 刻度 + 最高点（视觉规范 4.4），H5 Canvas 增强必须降级。
- CTA → plan 带 `routeName/activity/region`；返回按钮 `navigateBack({fail: () => reLaunch('/pages/routes/routes')})`（沿用现有）。
- 「回到地球」次入口（页头动作槽幽灵按钮）→ `index?focus=<id>`。

### 3.5 gear 装备账本（I07）

- 进入加载 list + summary；**需关注置顶**（黄/红顶边卡）；分类芯片客户端过滤。
- 新增/编辑表单：**桌面 wd-popup 居中模态（宽 480）/ 移动底部 sheet**（<768 自动切换，I12）；字段按 GearRecord：name*（必填红*）、category（10 类 picker）、brand/size、purchaseDate（wd-datetime-picker）、purchasePrice（¥ 前缀）、uses/distanceKm/washCount（数值）、notes。
- 校验：name 空→内联「装备名称不能为空」；数值负→「数值不能为负」；**blur 校验 + 提交前全量**；提交单飞。
- 成功：关闭表单 + toast「已登记装备」/「已更新装备」+ **以返回 item 就地更新列表** + 重拉 summary（不全量 reload）；失败保留表单 + 字段内联错误。
- 编辑预填当前值；PUT 成功用返回值更新该卡与 summary。
- 删除：wd-message-box「删除后不可恢复，确定删除「xxx」？」→ 确认后 DELETE（单飞）→ 移除卡片 + 刷新 summary + 判断空态；**取消 0 请求**。
- 关闭方式：按钮/取消/遮罩/Esc（H5）；有未保存内容先确认「放弃修改？」；关闭后焦点回触发按钮（3.1.4）。
- 状态机：loading=汇总条+卡片骨架；empty=「还没有装备记录」+「登记装备」CTA；error=notice+重试；success=网格。
- 健康徽标/进度条/阈值刻度/成本全部渲染返回值（视觉规范 4.5）；**前端不算健康**（R2）。

### 3.6 insole 足垫数据（I08）

- 顶部非医疗声明常驻（1.4）；模拟卡：walk/run wd-segmented + 时长档位芯片 300/600/900/1800 + 自定义时长输入 + seed 输入 + 「换种子」+ 生成主按钮。
- **参数校验**：durationSec **30–1800 夹取并提示**（输入 10→自动夹到 30 + 内联「时长已夹取到 30–1800 秒范围」；非数值→「请输入 30–1800 的秒数」）；seed 非负整数（非法→「种子需为非负整数」）；「换种子」生成新随机整数填入（0–999999）。
- 生成单飞 loading 锁宽；成功**置顶并自动选中**新会话，展示指标 + 声明；失败 notice + 重试保留参数。
- 会话切换**优先用列表已含 metrics**，缺字段才 `getInsoleSession(id)`（R5 新增封装）；不自动轮询。
- **阈值告警完全由后端 metrics/hints 驱动，前端不改判**（R3）：超标值危险色+▲+文字；BI 条 ±0.1 阈值刻度；步频 −5% 参考线；三档预警 notice。
- 状态机：loading=模拟卡可用+详情骨架；empty=历史空态「暂无足垫记录」+「生成一次模拟」CTA；error=notice+重试；success=详情全量。
- 键盘：分段/档位芯片 Space 切换；seed Enter 触发生成。

### 3.7 trips 行程与复盘（I09）

- 进入加载列表；卡片**展开/收起按 id 保留**（模块 store，5.2）；「去规划新行程」→ plan。
- 展开=计划 vs 实际对比表（差值语义色+文字，视觉规范 4.7）+ 报告结论/建议/boundary。
- 补充/编辑实际数据：模态/sheet（同 gear 规则）；字段 actual.distanceKm/ascentM/durationHours/weatherNote + feedback（difficulty/comfort 1–5、issue/highlight）+ status 切换；**数值非负校验**内联「数值不能为负」。
- 保存 `PUT /api/trips/{id}` 单飞；成功**用返回 trip 替换该卡并重渲染报告**（后端重算，前端不算）+ toast「已更新复盘报告」；失败保留表单。
- 删除二次确认 → DELETE → 移除卡片 + 判断空态；取消 0 请求。
- 空态 CTA → 规划页；**从 plan 保存后进入/返回本页触发 dirty 刷新**（5.3）。
- 状态机：loading=卡片骨架；empty=「还没有行程」+「去规划新行程」；error=notice+重试；success=列表。

### 3.8 account 账号与多端（I10）

**未登录**：居中玻璃卡（桌面左右分栏）；标签 登录（密码/验证码二选一）/注册/重置密码。

#### 3.8.1 标签与表单

- 切换标签：**清错误与验证码输入、保留邮箱**；清 devCode 展示。
- 登录双模式切换（wd-segmented「密码登录 / 验证码登录」）；注册=邮箱+验证码+密码+昵称（可选）；重置=邮箱+验证码+新密码。
- 校验时机：邮箱 **blur + 获取验证码前 + 提交前**（正则 `^[^\s@]+@[^\s@]+\.[^\s@]+$`，非法→内联「邮箱格式不正确」，获取验证码按钮禁用）；验证码 6 位数字（提交前，「请输入 6 位验证码」）；密码 ≥8 位（blur+提交前，「密码至少 8 位」），显隐切换 wd-input show-password。
- 提交单飞；错误**字段下方内联**（服务端 message 映射到对应字段：CODE_*→验证码字段、INVALID_CREDENTIALS→表单顶部、EMAIL_TAKEN→邮箱字段）。

#### 3.8.2 验证码与 devCode

- 获取验证码：发送中 loading；成功以响应 `resendAfter` 起倒计时，按钮**立即** `重新获取 (60s)` 禁用（wd-count-down 或自绘等宽数字）；devCode 展示+「填入」（1.2）。
- **429**：按 `retryAfter` 对齐倒计时（不重置为 60）。

#### 3.8.3 倒计时持久化（N55）

- 截止时间戳存 `uni.setStorageSync('syz_code_deadline', {email, purpose, deadline})`；**切页/重进页面恢复继续倒计时**；到 0 清除并恢复按钮。
- 组件卸载清 interval（用截止时间戳计算剩余，不依赖累加）；演示数据重置时同步清除该 key。

#### 3.8.4 登录成功与已登录视图

- 成功：setSession → 切已登录视图 → 重拉 me/devices/llm → toast「登录成功」→ markDirty 全部业务页。
- 重置密码成功：切回登录标签**保留邮箱** + toast「密码已重置，请使用新密码重新登录」。
- 资料卡：昵称编辑（≤30，空禁用保存）+ 退出登录（清 token/user 切未登录，**不跳走**；服务端失败也清本地）。
- 设备列表：平台芯片 + current 绿徽标「当前设备」+ UA 摘要 + 时间；下线**先确认**「下线后该设备需重新登录」→ DELETE → 移除；**当前设备禁用下线并说明「本机」**（N54）。
- 多端矩阵：四端卡，当前端绿描边+「当前端」芯片。

#### 3.8.5 AI 模型配置卡

- 初始 GET 回显 baseUrl/model/maskedKey；**Key 输入框留空**，占位「已配置：sk-…末4，留空则不修改」。
- 保存 PUT 单飞；成功刷新为新掩码 + toast「模型配置已保存」；失败字段下方/卡片内显示 message **保留输入**（http://、内网、model 格式等文案见 2.11）。
- 测试连接单飞、按钮 loading；成功显示「连接成功 · model · 800ms」等宽延迟；失败内联 message；**不改动已保存配置**。
- 恢复默认**先确认**再 DELETE；成功清空输入 + 显示「默认模型」徽标。
- **任何情况下界面不出现完整 API Key，不写入日志/console**（N25/N60）；演示层响应本身只含掩码。

#### 3.8.6 危险区

- 注销折叠在红描边 wd-collapse 内；需输入密码 + 二次确认（说明数据清理范围）；成功清本地状态切未登录 + toast；密码错内联「密码不正确，无法注销账号」。

**状态机**：未登录=表单卡（无骨架，meta 加载仅影响提示条）；已登录首屏=资料/设备/LLM 骨架；error=各卡独立 notice+重试（不整页）；401=全局一次提示+切未登录。

### 3.9 I12 响应式断点行为（详见第 4 章）

≥1200 完整桌面 / 960–1199 压缩两栏 / 768–959 单列过渡 / <768 移动 sheet。模态↔sheet 切换以 **768px** 为界（gear/trips 表单、account 危险区确认仍用 message-box）；断点变化时**已打开的弹层不强制关闭**，仅新打开按当前断点选型。

---

## 4. 响应式与无障碍细则

### 4.1 四档断点逐页布局切换

| 页面 | ≥1200 | 960–1199 | 768–959 | <768 |
| --- | --- | --- | --- | --- |
| index | 满幅舞台+左 HUD 380+Dock+右上缩放+右下快捷 2×3（视觉规范 3.2） | HUD 360、球心 55vw、直径≤400 | 舞台 62vh+下方流式面板 720 居中（视觉规范 3.1） | 舞台 48vh+底部 sheet 上覆 48px+快捷 3 列（视觉规范 3.3） |
| plan | 两栏 380+结果；方案 3 列 | 两栏压缩（左 340）；方案 3 列窄卡 | 单列；方案横向吸附 scroll-snap | 单列+吸底操作条 56+safe-area；方案横滑 |
| routes | 3 列 | 2 列 | 2 列 | 1 列 |
| detail | 内容 1280 居中；剖面宽幅 | 1200 | 单列 | 单列；吸底 CTA |
| gear | 3 列卡+模态 480 | 2 列+模态 | 2 列+模态 | 1 列+底部 sheet |
| insole | 模拟卡左+详情右（或上下） | 上下 | 上下 | 上下；四区压力左右两列保持 |
| trips | 2 列卡+模态 | 2 列 | 1–2 列 | 1 列+sheet；对比表卡片化 |
| account | 未登录左右分栏≤720；已登录双列卡 | 同左压缩 | 单列 | 单列；标签横滚 |

通用：≥1440 内容 1280 居中、1200–1439 用 1200；<400 不缩字号只换行；844×390 横屏可纵向滚动不崩坏（A11）；hover 全包 `@media (hover:hover)`。

### 4.2 触控与指针

- 触控目标：移动可点元素渲染框 **≥44px**（主按钮/关闭/锚点）；芯片视觉 24/32 但**命中区外扩 ≥40×40**（透明 padding 或 min-height，步骤 3.5 按渲染框断言）；桌面最小 36（小按钮 32 仅限次要动作，且命中 padding 补足）。
- 触屏无 hover 粘连；按压 1px 反馈；disabled 阻断点击（属性+守卫）。

### 4.3 对比度与可读性

- 正文 ≥4.5:1、大字 ≥3:1；HUD 压地球区蒙层 0.92+局部 scrim（视觉规范 3.5），步骤 3.5 逐块抽测（N44）。
- 最小字号 11px（来源/元信息），正文 13–14px；声明文案 ≥11px 且对比达标。
- 状态**颜色+文字+图形**三重编码（徽标带文字、超标带▲、选中带✓），灰度测试层级可辨。

### 4.4 动效与 reduced-motion

- 150–250ms ease-out；入场阶梯 ≤400ms；地球 260ms 入场后静止；锚点脉冲为唯一循环且 reduced-motion 关闭。
- `prefers-reduced-motion: reduce` 全站总闸（视觉规范 1.2 末尾 CSS）：过渡/动画 0.01ms、scroll-behavior auto；分项条入场直达、面板交叉淡入直达、骨架柔光静止。
- 小程序不做复杂动画（条件编译，N09/N32）。

### 4.5 焦点与键盘（H5）

- `:focus-visible` 2px 外环 `rgba(184,243,107,.55)`（令牌 --he-focus-ring）；输入 focus 绿描边+外环。
- Tab 序=视觉序：AppNav → 页头动作 → 主内容 → 吸底 CTA；弹层焦点陷阱+关闭还原（3.1.4）。
- Enter 提交单行表单/发送 Agent（Shift+Enter 换行）；Esc 关弹层；方向键切换方案单选组与 tabs（wd-tabs 自带）。
- 读屏：图标按钮 aria-label；地球 canvas role=application+说明；toast/notify `role="status"`/`role="alert"`；错误文案与字段 `aria-describedby` 关联（wd-input error 插槽）。
- 小程序降级：无 DOM 焦点管理，保留 auto-focus 与 aria-label（uni 组件支持属性透传）。

### 4.6 横向溢出防护（N13/N14，任务简报所称 N44 溢出项实为 N13）

- 全站 `box-sizing: border-box`；flex 子项 `min-width: 0`；宽度用 `min()`/百分比，**禁 100vw**（滚动条差值）。
- 设计内横滚仅允许：Dock 胶囊条、筛选芯片条、移动方案卡 scroll-snap、nav-scroll；全部 `scroll-view scroll-x` + `show-scrollbar=false`，**不得带动整页横向滚动**。
- 长文本（路线名/邮箱/trace 工具名）`overflow-wrap: anywhere`；表格窄屏卡片化。
- 断言：`document.documentElement.scrollWidth <= innerWidth + 1`（8 页 ×4 视口）。
- 安全区：`env(safe-area-inset-bottom)` 用于吸底条/sheet/toast；刘海顶部同理（N15）。

---

## 5. 导航与状态保留规则（I03/I06/I11/N53/N59）

### 5.1 导航拓扑与传参

- **一级导航（AppNav 7 项）= reLaunch**（清栈，避免返回重复页）；高亮由 `active` prop 固定传入；连续点击同一项 **300ms 内只跳一次**（模块级时间戳守卫）；点击当前项不跳。
- **二级跳转 = navigateTo**：routes→detail、index→plan/detail、plan→trips（已保存·查看行程）、account→gear/trips/insole、trips 空态→plan、detail→plan。返回用 navigateBack（fail 兜底 reLaunch 对应一级页）。
- **页面栈 ≥9 时改用 redirectTo**（uni.getCurrentPages().length 判断，封装 `navigateSafe(url)`）。
- 传参：`plan?routeName=&activity=&region=`（encodeURIComponent）、`detail?id=`、`index?focus=`；**缺失/非法参数安全回退不白屏**（detail→空态+返回；plan→忽略预填；index→默认第一条）。
- 首页为默认入口与返回兜底（N16）。

### 5.2 状态保留（reLaunch 会销毁页面，必须模块级 store）

新增 `src/store/ui-state.ts`（reactive 单例，**不引状态管理库**，N27）：

| 键 | 内容 | 恢复时机 |
| --- | --- | --- |
| planDraft | form 全字段 + manualFields + hints + followUps | plan onLoad（query 预填仅在草稿为空时生效，避免覆盖用户草稿） |
| planResult | plan + selected + checked(roleKey) + savedTripIds + 「条件已修改」标志 | plan onLoad 直接渲染，**不重复 POST** |
| agentChat | 消息列表 + 输入草稿 | AgentBox 挂载 |
| routesFilter | 四维筛选 + 滚动位置 | routes onLoad 恢复筛选；onReady 后 scrollTop 恢复 |
| tripsExpanded | 展开 id 集合 | trips onLoad |
| insoleState | activity/durationSec/seed/选中会话 id | insole onLoad |
| accountForm | 邮箱（标签切换保留） | account onLoad |

- navigateBack 场景页面实例存活，天然保留；reLaunch 场景由上表恢复。**返回/切页不得丢失筛选、展开、已生成方案、表单草稿**（N59）。
- 登录态变化/写成功 → 按 5.3 置 dirty；**草稿本身不清**（401 保留表单，I02）。

### 5.3 dirty 刷新注册表（N53）

`src/store/dirty.ts`：`dirtyFlags: Record<pageKey, boolean>` + `markDirty(key|'all-business')` + `consumeDirty(key)`。

- 触发 markDirty：登录/注册/注销/401（all-business）、保存行程（trips）、装备增删改（gear 自身就地更新，另置 gear 以防它页入口）、足垫生成（insole 自身）、LLM 配置变更（plan 的 AI 徽标说明）。
- `onShow`：`if (首次 || consumeDirty(key)) 重拉；else 不动`。**禁止每次 onShow 无条件重拉**。
- 同资源重复请求合并（pending Promise 缓存），切页回来不重复 POST /api/plan（I12 断言）。

### 5.4 account 未登录态各页行为

- gear/trips/insole：**匿名可用**（按 clientId 隔离，与真实后端一致），页头显示 info notice「未登录：数据仅保存在本机匿名标识下，登录后可按账号同步」（12px，可关闭但每会话首次显示）。
- plan/routes/index：完全可用，无登录门槛。
- account：未登录显示登录引导卡；设备/LLM/危险区不渲染。
- 401 后：依赖登录态的列表清空，业务页回退匿名 owner 数据（不显示旧账号数据，N26）。

---

## 6. 交互反模式自查清单（交付逐条核对）

> 用法：Phase 3 各阶段完成后逐条勾选；步骤 3.6 断言覆盖项标注「断言」。视觉类 N01–N16/N40–N50 见视觉规范第 8 章，不重复。

**功能与数据（N17–N27）**
- [ ] N17 未改接口路径/字段/方法；写操作统一 PUT；新增封装（updateGear/getInsoleSession/seed）与后端契约一致（R5）。
- [ ] N18 只渲染响应字段；无假天气/假救援/假官方状态；演示数据全部带「演示」来源标注。
- [ ] N19 available:false 显示 reason + 不确定项 + 「以官方为准」，不当正常渲染。
- [ ] N20 来源/核验/更新/置信度/不确定项全保留，≥11px 可读，不折叠隐藏。
- [ ] N21 边界声明/非医疗声明在首页/plan/insole 显著位置（1.4 矩阵）。
- [ ] N22 AI 只做摘要标注；演示态规则为准（R6）；无 LLM 改判分项分。
- [ ] N23 无医疗化/导航/救援承诺文案。
- [ ] N24 演示路线标「示例档案」+ 来源核验时间，不冒充官方实时。
- [ ] N25 界面无完整 API Key；无硬编码密钥/token/邮箱/devCode/线上 IP；Key 不入日志/console。
- [ ] N26 401 清 token 只提示一次，不静默显示旧数据；429 按 retryAfter 倒计时禁用。
- [ ] N27 运行时依赖仅 wot-design-uni@1.14.0（+可选 ucharts）；未升级 Vue/Vite/TS/uni-app；ui-state 用原生 reactive。

**过程与测试（N34–N39）**
- [ ] N34 改完执行第 5 节完整测试流程，不「改完即完成」。
- [ ] N35 只报告真实命令输出与证据，无「理论上通过」。
- [ ] N36 8 页 ×4 视口 + 6 条流程全覆盖，不只测桌面首页。
- [ ] N37 不删改既有 pytest 25 项与断言。
- [ ] N38 失败项如实列出并修复重测；环境受限写「未验证+原因」。
- [ ] N39 分阶段推进（3a→3b→3c→3d），修复后先跑受影响项，交付前全量。

**交互逻辑（N51–N60）**
- [ ] N51 按钮 100ms 反馈+单飞+锁宽；再生成保留旧结果并标「基于旧条件」。【断言：双点生成仅 1 次 POST】
- [ ] N52 解析 400ms 防抖 + seq 丢弃过期响应；卸载清 timer。【断言：连续输入只应用最后一次】
- [ ] N53 onShow 首次/dirty 才拉；写成功就地更新+刷新 summary，不整页 reload。【断言：切页返回不重复 POST】
- [ ] N54 删除/下线/注销/恢复默认先确认，取消 0 请求；当前设备禁用下线并说明。【断言：取消 0 DELETE、确认 1 次】
- [ ] N55 验证码倒计时持久化截止时间，切页/重进继续；429 按 retryAfter 对齐。【断言：离开重进倒计时继续】
- [ ] N56 并发 401 只提示一次；保留表单草稿；清登录态列表。【断言：3 并发受保护请求 1 次提示】
- [ ] N57 复制应急卡全字段（联系人/集合/救援/撤离线/边界）；成功/失败 toast 降级，无 pageerror。【断言】
- [ ] N58 模态首字段聚焦+Tab 锁定+关闭还焦点+脏检查「放弃修改？」。【断言：Esc/取消关闭还焦点】
- [ ] N59 返回/切页保留筛选/展开/方案/草稿（5.2 store）。【断言：plan 跳装备再回，输入与结果仍在】
- [ ] N60 详情 404/缺参安全回退不白屏；AI 配置全程仅掩码、不入日志。【断言】

**补充自查（I11 细节，易漏）**
- [ ] 骨架延迟 120ms 出现；按钮反馈即时；局部操作不整页骨架。
- [ ] 同一时刻仅一个 toast，相同文案合并；成功 1.5s/错误 2.5s；避开吸底条与安全区。
- [ ] 切标签/筛选不跳顶；仅生成成功滚到结果锚点。
- [ ] 检查单按 roleKey 独立、重新生成重置、勾选 0 网络请求。【断言】
- [ ] 保存行程去重、按钮「已保存 · 查看行程」不强制跳转。
- [ ] Agent 失败重试不重复插用户气泡；Enter/Shift+Enter 桌面、移动不拦截回车。
- [ ] 地球复位信号 factor=0 约定已实现；Dock 仅横向滚入；面板不穿透画布。
- [ ] 演示面板仅 DEV 打包；生产无演示胶囊/notice/入口。

---

*本规范为 v4 体验/交互唯一来源；视觉参数引用 01-visual-direction.md，冲突以 v4 提示词原文裁决（0.2 裁决记录）。所有毫秒数、阈值、文案均为可直接落地值，工程师照做即可；落地后由步骤 3.5/3.6 实测裁决（N35/N38）。*