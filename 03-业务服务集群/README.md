# 03 · 业务服务集群（后端单体）

目录：[`backend/`](backend/)，Node.js 22 原生 ESM，**零第三方依赖**。

## 模块

| 文件 | 职责 |
| --- | --- |
| `src/server.mjs` | HTTP 入口：路由表、JSON 读写、错误处理、静态托管、安全头 |
| `src/config.mjs` | 版本号（读取 `VERSION`）、端口、数据目录、静态目录 |
| `src/seed-routes.mjs` | 11 条示例路线档案（七类运动，含海拔剖面、轨迹点、来源与不确定项） |
| `src/planner.mjs` | 自然语言解析、需求规范化、追问、五维评分、稳妥/挑战/保底角色分配、检查单与应急卡 |
| `src/gear.mjs` | 装备清单规则：必备/建议/可选、已有装备复用、缺口优先级、预算区间 |
| `src/weather.mjs` | Open-Meteo 代理、7 天窗口、风险阈值、10 分钟缓存、失败降级 |
| `src/insole.mjs` | 足垫特征帧校验、指标解算（BI/压力/触地/冲击/步频趋势）、确定性模拟 |
| `src/ledger.mjs` | 装备账本成本/健康阈值、行程复盘报告 |
| `src/store.mjs` | JSON 文件存储（按 clientId 隔离、原子写入） |
| `src/ai.mjs` | 可选 LLM 摘要（环境变量启用，失败回退规则引擎） |

## 启动

```bash
npm start                 # 读取 VERSION，默认端口 3000
DATA_DIR=/tmp/syz npm run dev:api   # 开发监听
```

环境变量：`PORT`（默认 3000）、`DATA_DIR`（默认 `06-存储层/runtime`）、`WEB_DIST`（默认 `01-客户端多端/pc-web/dist`）、`APP_VERSION`（覆盖 VERSION）、`LLM_API_KEY`/`LLM_BASE_URL`/`LLM_MODEL`（可选）、`WEATHER_OFFLINE=1`（测试离线）。

## 边界

- 单体结构，不拆微服务；业务逻辑保持纯函数便于单元测试与复用。
- 示例路线为演示档案，新增真实路线必须带来源、核验日期、许可与不确定项。
- 不保存位置轨迹、原始足垫波形或任何密钥。
