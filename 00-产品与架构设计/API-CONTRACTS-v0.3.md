# 接口契约 · v0.3

> 机器可读契约：[`../02-接入与安全层/contracts/openapi-v0.3.yaml`](../02-接入与安全层/contracts/openapi-v0.3.yaml)。
> FastAPI 运行时实时模式：`https://shanyezhitu.nanyuai.top/api/docs` 与 `/api/openapi.json`。
> 服务地址：`https://shanyezhitu.nanyuai.top`（本地 `http://127.0.0.1:8000`）。

## 1. 通用约定

- JSON UTF-8；请求字段 camelCase（后端 Pydantic 自动别名），响应字段 camelCase。
- 请求头：
  - `Authorization: Bearer <JWT>`（可选；登录后携带。若携带但无效/过期 → `401 TOKEN_INVALID`，不会降级匿名）
  - `X-Client-Id: [a-zA-Z0-9_-]{1,64}`（匿名数据隔离，缺省 `demo`）
  - `X-Client-Platform: h5 | desktop | app | mp-weixin`（缺省 `h5`，写入登录会话）
- 数据归属 owner：登录后 `user:<id>`，未登录 `anon:<clientId>`；登录后装备/行程/足垫记录跨端同步。
- 更新接口同时接受 `PUT` 与 `PATCH`（前端统一 `PUT` 以兼容微信小程序）；删除用 `DELETE`（部分接口支持 JSON body，如注销账号）。
- 成功直接返回业务 JSON；创建返回 `201`；错误统一：

```json
{ "error": { "code": "ERROR_CODE", "message": "中文说明", "retryAfter": 42 } }
```

| HTTP | code 示例 |
| --- | --- |
| 400 | `INVALID_REQUEST`、`INVALID_GEAR`、`INVALID_TRIP`、`INVALID_FRAMES`、`INVALID_COORDS`、`CODE_INVALID`、`CODE_EXPIRED`、`CREDENTIALS_REQUIRED` |
| 401 | `AUTH_REQUIRED`、`TOKEN_INVALID`、`INVALID_CREDENTIALS` |
| 404 | `ROUTE_NOT_FOUND`、`GEAR_NOT_FOUND`、`TRIP_NOT_FOUND`、`INSOLE_NOT_FOUND`、`ACCOUNT_NOT_FOUND`、`SESSION_NOT_FOUND`、`PLATFORM_NOT_FOUND`、`NOT_FOUND` |
| 409 | `EMAIL_TAKEN` |
| 429 | `CODE_TOO_FREQUENT`（带 `retryAfter`）、`CODE_LOCKED` |
| 503 | `EMAIL_NOT_CONFIGURED`（未配置 SMTP 且未开启演示模式） |
| 500 | `INTERNAL_ERROR` |

## 2. 接口一览

### 系统与多端
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | `{status,name,version,stage,time}`；当前 `v0.0.3 / test` |
| GET | `/api/meta` | 版本、技术栈、运动类型、装备类别、足垫协议、边界、`platforms` 多端矩阵、`auth` 状态、`agent` 引擎与 SDK 状态（DSH SDK / 自定义模型） |
| GET | `/api/platforms/{platform}` | 单端功能矩阵（h5/desktop/app/mp-weixin） |

### 路线、需求与规划
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/routes` | 路线列表摘要（省略 `elevationProfile`/`track`） |
| GET | `/api/routes/{id}` | 路线详情（含海拔剖面、轨迹点、来源与不确定项） |
| POST | `/api/brief/parse` | `{text}` → `{brief, hints, followUps}` 自然语言规则解析 |
| POST | `/api/plan` | 规划请求 → 按匹配结果返回 0–3 套方案（含 `gear/checklist/emergencyCard`）、`weather`、`ai`、`boundaries`、`version` |
| GET | `/api/weather?lat=&lon=&date=` | Open-Meteo 7 天窗口；失败返回 `available:false, reason, uncertainty` |

首页直接提交时，客户端依次使用 `POST /api/brief/parse` 和 `POST /api/plan`。路线档案仅供选线，客户端不自行计算评分或判断是否适宜出发。已有接口字段保持不变。

`POST /api/plan` 请求字段（均可选）：`query, activity, hours, fitness, date, party, budget, riskTolerance, ownedGear[], emergencyContact`。
评分：体能 25 + 时间 25 + 季节 15 + 风险 20 + 补给/下撤/信号 15 = 100；角色 `steady 稳妥方案 / challenge 挑战方案 / bailout 保底撤退方案`；`preliminary=true` 表示条件不全并返回 `followUps`。
`ai`：`{mode, enabled, summary?, model?, note}`；未配置 LLM 密钥时 `mode=rule-engine, enabled=false`，`/api/plan` 永远由规则引擎兜底。

### 装备账本
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/gear` | `{items, summary:{count,totalCost,attention}}`，items 已附 `metrics` 与 `health` |
| POST | `/api/gear` | 登记装备 → `201 {item}`（`name` 必填；类别见 gearCategories） |
| PUT / PATCH | `/api/gear/{id}` | 局部更新（`exclude_unset`）→ `{item}` |
| DELETE | `/api/gear/{id}` | 删除 → `{ok:true}` |

健康阈值：鞋靴 关注≥450km/更换≥650km；鞋垫 关注≥70次/更换≥100次；匹配袜 关注≥30洗/更换≥45洗；其他 关注≥200次。成本：`costPerUse=purchasePrice/uses`、`costPerKm=purchasePrice/distanceKm`（保留 2 位）。

### 行程与复盘
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/trips` | 列表（每条附 `report`） |
| POST | `/api/trips` | `title` 必填；`routeId, routeName, date, role, status, plan, actual, gearUsed[], feedback` → `201 {trip}` |
| GET | `/api/trips/{id}` | 详情（含 `report`） |
| PUT / PATCH | `/api/trips/{id}` | 更新 `title/status/actual/feedback/gearUsed` 并重算 `report` |
| DELETE | `/api/trips/{id}` | 删除 |

### 足垫数据
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/insole/sessions` | 会话列表（含 `metrics`） |
| POST | `/api/insole/sessions` | `{name, activity, frames[]}` → 计算并保存指标 `201 {session}` |
| POST | `/api/insole/simulate` | `{activity:'walk'\|'run', durationSec, seed}` → 确定性模拟会话 |
| GET | `/api/insole/sessions/{id}` | 会话详情 |

特征帧 `insole-feature-frame-v1`：`{seq,ts,activity,steps,pressure:{left:[4],right:[4]},impactG,contactMs}`；`pressure` 四区为 `[足跟,足弓,前掌,趾区]` kPa 演示值。指标 `BI=(L−R)/(L+R)`，`avgCadence=steps/durationSec*60`；`cadenceChangePct` 对比前后各 1/3；提示阈值 `cadenceChangePct ≤ -5%`、`|BI| ≥ 0.1`、`peakImpactG ≥ 5.5`；响应必带 `disclaimer`（非医疗器械）。

### 账号与邮箱验证
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/account/verification-code` | `{email, purpose:'register'\|'login'\|'reset'}` → `{sent, purpose, expiresIn, resendAfter, message, devCode?}`；60s 冷却、10 分钟有效、最多 5 次尝试 |
| POST | `/api/account/register` | `{email, code, password≥8, nickname?}` → `201 {token, expiresAt, user, session, platforms}` |
| POST | `/api/account/login` | `{email, password? , code?}`（二选一）→ `{token, expiresAt, user, session, platforms}` |
| POST | `/api/account/logout` | 需登录；吊销当前会话 → `{ok:true}` |
| GET | `/api/account/me` | 需登录；`{user, session, platforms, auth}` |
| PUT / PATCH | `/api/account/me` | `{nickname}` → `{user}` |
| GET | `/api/account/devices` | 需登录；`{items:[{id,platform,clientId,userAgent,createdAt,expiresAt,current}]}` |
| DELETE | `/api/account/devices/{sessionId}` | 需登录；下线指定设备会话 |
| POST | `/api/account/password/reset` | `{email, code, newPassword≥8}` → 重置并吊销全部会话 |
| DELETE | `/api/account` | 需登录 + body `{password}` → 删除账号及名下装备/行程/足垫记录及自定义 LLM 配置 |
| GET | `/api/account/llm` | 需登录；`{config:{mode,baseUrl,model,apiKeyMasked,apiKeySet,updatedAt}, defaults:{engine,model,dsh:{engine,sdkVersion,enabled,available,model,deepseekConfigured},sampleBaseUrl,sampleModel}}` |
| PUT / PATCH | `/api/account/llm` | 需登录；`{mode:'default'\|'custom', baseUrl?, apiKey?, model?}`；`custom` 时 `baseUrl`（HTTPS 公网）与 `model` 必填，首次启用 `apiKey` 必填，之后留空复用已存密文 → `{config, defaults, message}` |
| POST | `/api/account/llm/test` | 需登录且已保存 custom 配置；向该 OpenAI 兼容接口发最小请求 → `{ok, model, reply, latencyMs}`；失败返回 `502 LLM_TEST_FAILED` |
| DELETE | `/api/account/llm` | 需登录；清除自定义模型配置并恢复平台默认 → `{config, defaults, message}` |

`devCode` 仅在未配置 SMTP 且 `AUTH_DEV_MODE=1` 时返回，用于本地/演示联调；线上已配置阿里云邮件推送（`SMTP_HOST=smtpdm.aliyun.com`、`SMTP_USER=verify@shanyezhitu.nanyuai.top`、`AUTH_DEV_MODE=0`），不返回 `devCode` 并真实发信。自定义模型密钥仅以 Fernet 密文入库（密钥由 JWT secret 派生），接口仅返回 `sk-…末4位`。

### Agent
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/agent/chat` | `{message(1-500), brief?}` → `{reply, mode, model?, trace[], generatedAt, plan?}` |

- `mode` 优先级：
  1. `custom-openai-sdk`：登录用户在账号页配置的自定义 OpenAI 兼容模型（`/api/account/llm`）；失败直接回退 `rule-agent`，不改用平台密钥；
  2. `dsh-sdk`：平台默认 **DeepSeek Harness Python SDK**（`DEEPSEEK_API_KEY`，默认模型 `deepseek-flash`、`reasoning_effort=low`、`max_tokens=1536`，`DSH_DISABLED=0` 且 `DSH_BIN` 可用；禁用全部工具）；
  3. `dashscope-sdk`（`DASHSCOPE_API_KEY`，默认 `qwen-plus`）；
  4. `openai-sdk`（`LLM_API_KEY`/`LLM_BASE_URL`/`LLM_MODEL` 环境变量兜底）；
  5. `rule-agent`（离线规则工具）。
- 响应新增 `llmNote`：未生成 LLM 摘要时说明回退原因（不含密钥）。
- `trace`：`[{tool,args,summary}]`，记录意图路由与工具执行（`parse_brief/search_routes/build_plan/fetch_weather/gear_advice/build_checklist/insole_simulate/gear_ledger/llm_summarize`）；`llm_summarize` 标注 sdk/模型或回退原因。
- LLM 仅摘要规则工具结果，不改变结论；超时/失败自动回退 `rule-agent`。
- `/api/plan` 响应 `ai`：`{mode, enabled, model?, summary?, note}`，携带登录态时同样优先使用自定义模型。

## 2026-12-22 可视化字段说明

无新增接口。路线详情读取 track 的 lat、lon 与 elevationProfile 的 km、elev。各自不足两个有效节点时独立降级。足垫读取 metrics.pressureByZone 的 zone、label、leftAvg 与 rightAvg，单位 kPa。分区图只用于本次模拟会话比较。

---

## v0.4 / v0.5 增补接口（2026-12-23，兼容 v0.3 旧字段）

- **认证与 owner**：同 v0.3（Bearer JWT；匿名用 `X-Client-Id`）；论坛写操作、推荐装备收录、偏好读写、我的路线修改需登录/按 owner 隔离。
- **错误格式**：统一 `{"error": {"code": "...", "message": "..."}}`；429 附带 `retryAfter`（秒）。
- **新增/扩展接口**：见 `HANDOFF-v0.3.md` 第 13 节接口表（`/api/routes` 查询参数、`/api/me/routes*`、`/api/gear/recommendations*`、`/api/gear/bulk`、`/api/forum/posts*`、`/api/forum/comments/{id}`、`/api/account/preferences`、`/api/agent/messages`、`/api/agent/gear-scan`、`/api/agent/transcribe`）。
- **`POST /api/agent/chat` 响应扩展**（均可选，旧客户端忽略即可）：
  - `recommendations: { routes: [{routeId,name,score,reason,lat,lon,inLibrary,region?,distanceKm?,ascentM?,durationHours?,updatedAt?,sourceLabel?}], gear: [{id?,name,category,priceRange,reason,sourceType,sourceUrl,sourceTitle,retrievedAt,uncertainty}] }`
  - `mapFocus: {lat, lon, zoom?, routeId?}`
  - 新增 `llmNote`（旧字段已存在则保持语义）。
- **`POST /api/agent/gear-scan`**：`multipart/form-data`：`image`（jpg/png/webp/heic，≤8MB，服务端魔数校验），`hint`（可选 ≤100 字）。响应 `{scanId, items:[{name,category,brand,model,condition,confidence,estimatedPrice,notes}], sceneNote, uncertain[], model, provider:"deepseek-vision", elapsedMs}`。错误码：`400 INVALID_IMAGE`、`413 IMAGE_TOO_LARGE`、`429 RATE_LIMITED`、`503 VISION_UNAVAILABLE`、`502 VISION_FAILED`、`422 VISION_UNREADABLE`。
- **`POST /api/agent/transcribe`**：`multipart/form-data`：`audio`（webm/mp4/m4a/mp3/wav/ogg/opus/aac，≤5MB、≤60s），`durationMs`、`platform` 可选。响应 `{text, language:"zh", durationMs, model, provider:"deepseek-asr", elapsedMs}`。错误码：`400 INVALID_AUDIO`、`413 AUDIO_TOO_LARGE`、`400 AUDIO_TOO_SHORT`、`429 RATE_LIMITED`、`503 ASR_UNAVAILABLE`、`502 ASR_FAILED`、`422 ASR_NO_SPEECH`。
- **`POST /api/gear/bulk`**：`{items: GearInput[1..10]}` → `201 {items, count}`；任一条校验失败整体 `400 INVALID_GEAR`，不部分写入。
- **`GET /api/meta`**：`agent.multimodal = {vision: {enabled, available, model}, asr: {enabled, available, model}}`（不含密钥）。

- **v0.7 主题偏好**：`GET/PUT /api/account/preferences` 的合法 `theme` 增加 `air-white`（共 8 个合法 id：alpine-pop / trail-neon / mist-mint / air-white / sunset-ridge / acid-cargo / editorial-zine / clay-pop；仅前 4 个为可用，后 4 个保留占位）。

---

## v0.8 接口增补（2026-12-24，兼容旧字段）

- **`GET /api/routes/recommended?season=春|夏|秋|冬&limit=6`**（公开）：
  - `season` 可省略（按服务器当前月份 3–5 春 / 6–8 夏 / 9–11 秋 / 12–2 冬）；`limit` 1–20（服务端夹取，默认 6）；非法季节 `400 INVALID_ROUTE_QUERY`。
  - 响应 `{version, season, generatedAt, rule, items:[{...路线摘要字段(id,name,type,region,center,distanceKm,ascentM,durationHours,difficulty,riskLevel,bestSeasons,summary,source,updatedAt,uncertainty,confidence...), rank, recommendScore(0–100), reasons[], bestSeasons[], season}]}`；规则见 HANDOFF §15。
- **`GET /api/gear/library?q=&category=&activity=`**（公开只读，无需登录）：
  - 响应 `{version, items:[{id,name,category,activities[],priceRange[low,high],reason,source:"内置装备库",updatedAt,uncertainty,ledgerCategory}], total, source, updatedAt, categories[], activities[]}`；20 条内置条目；`category`/`activity`/`q` 过滤；不含品牌型号与购买链接；`priceRange` 为品类参考价非实时价格。
- **`POST /api/me/routes`** 校验增补（失败均 `400 INVALID_ROUTE`）：title 1–100 非空；activity 非空时须属于 徒步登山/越野跑/骑行/滑雪/自驾/攀岩/水上；difficulty 非空时须为 新手/进阶/挑战；distanceKm 0–500（source=manual 时须 >0）；ascentM 0–10000；durationHours 0–240；score 0–100；lat -90–90；lon -180–180；summary ≤400。
- **`PUT/PATCH /api/me/routes/{id}`**：新增支持部分更新 `activity, difficulty, distanceKm, ascentM, durationHours, score, lat, lon, plan`（边界同上）。
- **类别映射**：`POST /api/gear`、`POST /api/gear/bulk` 接受公共库/推荐装备品类并自动映射（背包→背负、安全→急救、护具/配件/饮水/消耗品/推荐→其他），未知类别仍 400 `INVALID_GEAR`；推荐装备响应新增 `ledgerCategory`。
- **`POST /api/agent/chat`** 增补（旧字段不变）：
  - 组合意图（行程线索 + 装备线索）同时返回 `recommendations.routes` 与 `recommendations.gear`；
  - 路线推荐自动写入 `user_routes(source=ai)`（按 libraryRouteId 或标题去重），响应路线卡新增可选 `saved:true`、`savedRouteId`、`activity`、`difficulty`；
  - 装备推荐沿用 `gear_recommendations` 去重，响应装备卡新增可选 `saved:true`、`savedRecommendationId`。
- **足垫接口扩展**：`POST /api/insole/simulate`、`POST /api/insole/sessions` 的 `activity` 扩展为 `walk|run|ski|climb|ride`（未知值 422）；模拟会话名称「模拟徒步/越野跑/滑雪/攀岩/骑行 N 分钟」；`metrics` 新增 `activityLabel`、`scenarioNote`（滑雪/攀岩/骑行说明「非步态/低步频场景的示意模拟，不代表真实测量」）。

## 路线与地点目录 · 20261226

GET /api/catalog 支持 q、group、kind、capability、page、limit，返回 total、page、limit、items。GET /api/catalog/points 提供范围聚合，GET /api/catalog/{record_id} 返回详情。POST /api/plan 与 /api/agent/chat 允许指定目录 routeId。规划受限时 plan 返回空 options、note 与 catalogMatches。见[数据对照与验收记录](目录接入与验收-v0.3.md)。

## 同名资料与 AI 提问

客户端从详情发起提问时，POST /api/agent/chat 使用顶层 routeId 指定记录。重试保留原值，用户取消选择后省略该字段。

## 路线库运动项目筛选

GET /api/catalog 与 /api/catalog/points 新增 sport、source、mapInfo、status、region、difficulty、hours、distance。sports 排除项目自身限制，mapTotal 为可定位数。旧参数仍受支持。见[改动与验收清单](运动项目筛选验收-v0.3.md)。

## 20261227 潜点替换

目录列表与地图支持 entryType。shore 和 boat 各含兼有两种方式的潜点，both 仅查双方式。batch 标记来源批次，潜点详情按需提供水温、能见度、水流、月份和物种。见[更新与验收记录](潜点替换与增量验收-v0.3.md)。

## 路线审查后台 v0.3

以 /api/admin/route-reviews 为根，GET 根路径、/me、/history、/{key} 获取队列、角色、日志与详情。PUT /{key}/draft 保存草稿。POST /{key}/preview、/decision、/undo 分别预览、执行或撤销。写入携带 batch、expectedVersion、requestId、action。通过、暂停、恢复、撤销还需同一内容的 previewId。401 未登录，403 无权限，409 版本、领取或请求冲突。完整字段见 openapi-v0.3.yaml。
