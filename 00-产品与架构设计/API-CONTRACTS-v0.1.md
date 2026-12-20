# 接口契约 · v0.1

> 机器可读版本见 [`../02-接入与安全层/contracts/openapi-v0.1.yaml`](../02-接入与安全层/contracts/openapi-v0.1.yaml)（OpenAPI 3.1）。
> 服务地址：`https://shanyezhitu.nanyuai.top`（本地 `http://localhost:3000`）。

## 1. 通用约定

- 协议：HTTPS + JSON（`Content-Type: application/json; charset=utf-8`）。
- 客户端标识：请求头 `X-Client-Id`（浏览器本地生成，用于 MVP 数据隔离；缺省为 `demo`，仅允许 `[a-zA-Z0-9_-]{1,64}`）。
- 请求体上限：4 MiB；非法 JSON 返回 `400 INVALID_JSON`。
- 成功响应：直接返回业务 JSON 对象；创建返回 `201`。
- 错误格式统一为：

```json
{ "error": { "code": "ERROR_CODE", "message": "中文可读说明" } }
```

| HTTP | code 示例 | 说明 |
| --- | --- | --- |
| 400 | `INVALID_JSON`、`INVALID_GEAR`、`INVALID_TRIP`、`INVALID_COORDS`、`BAD_PATH` | 参数或请求体无效 |
| 404 | `ROUTE_NOT_FOUND`、`GEAR_NOT_FOUND`、`TRIP_NOT_FOUND`、`INSOLE_NOT_FOUND`、`NOT_FOUND` | 资源不存在 |
| 405 | `METHOD_NOT_ALLOWED` | 方法不支持 |
| 413 | `BODY_TOO_LARGE` | 请求体超过 4 MiB |
| 500 | `INTERNAL_ERROR` | 服务内部错误（不返回堆栈） |

## 2. 接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查：`{status,name,version,stage,time}` |
| GET | `/api/meta` | 元信息：版本、运动类型、装备类别、足垫协议、边界声明、路线数 |
| GET | `/api/routes` | 路线列表摘要（不含 elevationProfile/track） |
| GET | `/api/routes/{id}` | 路线详情（含海拔剖面、轨迹点、来源与不确定项） |
| POST | `/api/brief/parse` | 自然语言 → 需求草稿、识别提示与追问列表 |
| POST | `/api/plan` | 生成规划结果（三套方案、装备、检查单、应急卡、天气、AI 说明） |
| GET | `/api/weather?lat=&lon=&date=` | 天气窗口（7 天，可选目标日期） |
| GET | `/api/gear` | 装备账本列表 + 汇总（件数/累计投入/需关注数） |
| POST | `/api/gear` | 登记装备（返回含成本指标与健康提示的 item） |
| PATCH | `/api/gear/{id}` | 局部更新装备（字段同 POST，均可选） |
| DELETE | `/api/gear/{id}` | 删除装备 → `{ok:true}` |
| GET | `/api/trips` | 行程列表（含实时生成的 report） |
| POST | `/api/trips` | 保存行程（title/routeId/routeName/date/role/plan/gearUsed） |
| GET | `/api/trips/{id}` | 行程详情（含 report） |
| PATCH | `/api/trips/{id}` | 更新状态/实际数据/反馈并重新生成 report |
| DELETE | `/api/trips/{id}` | 删除行程 |
| GET | `/api/insole/sessions` | 足垫会话列表（含 metrics） |
| POST | `/api/insole/sessions` | 提交特征帧并解算保存 `{name,activity,frames[]}` |
| POST | `/api/insole/simulate` | 生成确定性模拟会话 `{activity:'walk'\|'run',durationSec,seed?}` |
| GET | `/api/insole/sessions/{id}` | 单条足垫会话详情 |

## 3. 关键数据结构

### 3.1 `POST /api/plan` 请求

```json
{
  "query": "周末想去嵩山徒步，我是新手，和朋友一起，预算500",
  "activity": "徒步登山",
  "hours": 8,
  "fitness": "新手",
  "date": "2026-12-21",
  "party": "朋友",
  "budget": 500,
  "riskTolerance": "均衡",
  "ownedGear": ["鞋靴", "照明"],
  "emergencyContact": "张三 13800000000"
}
```

字段均可选；`activity ∈ {不限,徒步登山,越野跑,骑行,滑雪,自驾,攀岩,水上}`，`fitness ∈ {新手,进阶,挑战}`，`party ∈ {独行,朋友,家庭,团队}`，`riskTolerance ∈ {保守,均衡,进取}`。非法值安全回退为空/默认值；`query` 中的自然语言会被规则解析补全字段。

### 3.2 `POST /api/plan` 响应（摘要）

```json
{
  "version": "v0.0.1",
  "brief": { "activity": "徒步登山", "hours": 8, "fitness": "进阶", "date": "2026-12-21", "party": "朋友", "riskTolerance": "均衡", "ownedGear": ["鞋靴"], "emergencyContact": "" },
  "conditions": [{ "key": "activity", "label": "运动类型", "value": "徒步登山" }],
  "followUps": [{ "field": "date", "question": "计划哪天出发？（用于季节匹配与天气窗口）", "options": [] }],
  "preliminary": false,
  "note": "",
  "options": [
    {
      "roleKey": "steady", "role": "稳妥方案",
      "score": 86,
      "breakdown": { "fitness": 25, "time": 25, "season": 15, "risk": 16, "support": 5 },
      "reasons": ["体能匹配：路线难度「进阶」不高于自评「进阶」"],
      "cautions": [],
      "uncertainties": ["景区开放范围与预约规则需以官方最新公告为准"],
      "confidence": "中",
      "source": { "label": "公开资料整理（示例档案）", "url": "https://www.dengfeng.gov.cn/", "checkedAt": "2026-12-20" },
      "updatedAt": "2026-12-20",
      "route": { "id": "songshan-sanhuangzhai", "name": "嵩山三皇寨—少林寺穿越", "distanceKm": 12, "ascentM": 760, "durationHours": 6, "difficulty": "进阶", "riskLevel": "中", "elevationProfile": [], "track": [] },
      "gear": { "items": [], "gaps": [], "summary": { "total": 9, "owned": 1, "missingRequired": 6, "estimatedCost": { "low": 870, "high": 2880 } }, "notes": [] },
      "checklist": [{ "id": "check-open", "label": "核对开放状态与预约", "detail": "...", "done": false }],
      "emergencyCard": { "contact": "", "meetingPoint": "", "routeName": "", "region": "", "planSummary": "", "nearestRescue": { "name": "", "phone": "" }, "exits": [], "boundary": "" }
    }
  ],
  "summary": { "headline": "为你生成 1 套可解释方案", "text": "...", "basis": ["..."] },
  "weather": { "available": true, "source": "Open-Meteo", "targetRouteId": "songshan-sanhuangzhai", "target": { "date": "2026-12-21", "weather": "晴", "tempMaxC": 8, "tempMinC": -2, "precipitationMm": 0, "windMaxKmh": 12, "risks": [] }, "window": [], "warnings": [], "note": "" },
  "ai": { "mode": "rule-engine", "enabled": false, "note": "未配置 LLM_API_KEY：由可解释规则引擎生成结论（默认离线可用）。" },
  "boundaries": ["..."],
  "generatedAt": "2026-12-20T15:00:00.000Z"
}
```

### 3.3 评分与角色规则

- 五维：体能 0–25、时间 0–25、季节 0–15、风险 0–20、补给/下撤/信号 0–15；总分四舍五入为 0–100。
- 角色：`steady` 稳妥方案（难度≤体能且时长≤可用时长优先）、`challenge` 挑战方案（难度≤体能+1、时长≤1.15×）、`bailout` 保底撤退方案（剩余中最短/最低难度）。
- 候选不足时使用同类型备选并保留 cautions 与 uncertainties；`preliminary=true` 表示条件不全。

### 3.4 足垫特征帧协议 `insole-feature-frame-v1`

```json
{
  "name": "10 分钟徒步演示",
  "activity": "walk",
  "frames": [
    {
      "seq": 0, "ts": 1766192400000, "activity": "walk", "steps": 1,
      "pressure": { "left": [112.3, 54.8, 91.2, 30.1], "right": [105.6, 52.4, 88.9, 29.5] },
      "impactG": 2.45, "contactMs": 271
    }
  ]
}
```

- `pressure.left/right`：固定 4 区 `[足跟, 足弓, 前掌, 趾区]`，单位 kPa（演示值），范围 0–1000。
- `frames`：1–7200 帧（建议每秒 1 帧特征帧）；`steps` 为当秒步数（0–10）。
- 指标：`BI = (L − R) / (L + R)`（L/R 为时间窗内左右压力总和）；`avgCadence = steps / durationSec * 60`；`cadenceChangePct` 对比前后各 1/3；提示阈值 `cadenceChangePct ≤ -5%`、`|BI| ≥ 0.1`、`peakImpactG ≥ 5.5`。
- 响应字段：`metrics { protocol, durationSec, frames, steps, avgCadence, balanceIndex, loadShare, pressureByZone[4], avgContactMs, peakImpactG, cadenceChangePct, hints[], confidence, disclaimer }`。

### 3.5 装备账本健康阈值

| 类别 | 关注 | 建议更换 |
| --- | --- | --- |
| 鞋靴 | `distanceKm ≥ 450` | `distanceKm ≥ 650` |
| 鞋垫 | `uses ≥ 70` | `uses ≥ 100` |
| 匹配袜 | `washCount ≥ 30` | `washCount ≥ 45` |
| 其他 | `uses ≥ 200` | — |

成本：`costPerUse = purchasePrice / uses`（uses>0）；`costPerKm = purchasePrice / distanceKm`（distanceKm>0），均保留 2 位小数。

## 4. 契约变更流程

1. 修改后端实现前先更新 `openapi-v0.1.yaml` 与本文件；
2. 同步更新 `01-客户端多端/pc-web/src/types.ts` 与调用方；
3. 更新 `03-业务服务集群/backend/test/api.test.mjs` 覆盖新字段；
4. 破坏性变更升契约版本（v0.2）并在 `HANDOFF-v0.1.md` 记录迁移说明。
