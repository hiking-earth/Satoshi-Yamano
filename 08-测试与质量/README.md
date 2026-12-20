# 08 · 测试与质量

## 测试资产

| 类型 | 位置 | 命令 |
| --- | --- | --- |
| 规划与装备单元测试（8 项） | `03-业务服务集群/backend/test/planner.test.mjs` | `npm test` |
| 足垫指标与账本单元测试（7 项） | `03-业务服务集群/backend/test/metrics.test.mjs` | `npm test` |
| HTTP 接口冒烟测试（8 项） | `03-业务服务集群/backend/test/api.test.mjs` | `npm test` |
| 前端 TypeScript 类型检查 | `01-客户端多端/pc-web/tsconfig.json` → `src/**/*` | `npm run type-check:web` |
| 前端生产构建 | Vite | `npm run build:web` |
| 一键检查 | 根脚本 | `npm run check`（type-check + test） |

## 覆盖重点

- **规则正确性**：自然语言解析、非法输入回退、季节映射、五维评分边界、三角色方案、目的地过滤、追问生成。
- **装备规则**：已有装备复用、缺口优先级、预算区间、替代说明。
- **指标公式**：BI=(L−R)/(L+R)、左右占比、步频、触地时间、冲击峰值、疲劳趋势触发；同一 seed 模拟可复现；非法帧拒绝。
- **账本与报告**：次均/每公里成本、鞋靴/鞋垫/匹配袜阈值、行程报告建议规则。
- **接口契约**：版本号、路由详情 404、规划响应字段、装备 CRUD 与 clientId 隔离、行程更新、足垫模拟/帧接口、错误格式、SPA 回退、路径穿越防护、安全头。
- **部署冒烟**（手动/脚本）：线上 `/api/health`、首页、`/api/routes`、`/api/plan`、HTTPS 证书。

## CI 门禁

`.github/workflows/ci.yml`：`npm ci`（web）→ `type-check:web` → `npm test` → `build:web`。

## 未建设

E2E 浏览器自动化（Playwright）、性能压测、混沌测试、多浏览器兼容矩阵、容器/依赖漏洞扫描、无障碍自动化测试。
