# 01 · 客户端多端（Web MVP）

当前只实现 Web 端（响应式，适配 PC 与手机浏览器），代码位于原有命名的 [`pc-web/`](pc-web/)。旧版客户端 `app/`、`desktop/`、`shared/`、`assets/`、`scripts/` 等目录按原结构保留，其中未使用代码已删除，空目录以 `.gitkeep` 占位；`shared/design/palette.json` 与历史文档已恢复保留。

## 技术栈与结构

- React 19 + TypeScript（strict）+ Vite 7，无第三方 UI/状态管理库，自定义 CSS 设计系统。
- 入口：`web/src/main.tsx` → `App.tsx`（顶栏版本号 v0.0.1 + 五个视图导航 + 边界页脚）。
- 视图：
  - `views/PlannerView.tsx`：追问式需求表单 → 三套方案对比 → 方案详情 → 装备清单/检查单/应急卡/天气窗口 → 保存行程。
  - `views/RoutesView.tsx`：路线库筛选与详情（海拔剖面、轨迹示意、难点、补给/撤离线、来源）。
  - `views/GearView.tsx`：装备账本登记/列表（次均成本、每公里成本、健康提示）。
  - `views/InsoleView.tsx`：足垫数据页（模拟徒步/越野跑、平衡指数、压力分区、趋势提示、非医疗器械声明）。
  - `views/TripsView.tsx`：行程列表、补充实际数据/反馈、复盘报告与删除。
- 组件：`components/MiniMap.tsx`（坐标轨迹 SVG 示意，非导航）、`components/ElevationChart.tsx`（海拔剖面）。
- 接口：`src/api.ts` 统一带 `X-Client-Id` 请求头与错误提取；`src/types.ts` 与 OpenAPI 契约一一对应。
- 设计：`src/styles.css` 复用旧版徒步地球深色户外色板（`#01030a` / `#050c12` / `#b8f36b` / `#ffd166`）。

## 命令

```bash
npm --prefix 01-客户端多端/pc-web install
npm --prefix 01-客户端多端/pc-web run dev      # 开发 :5173，/api 代理到 :3000
npm --prefix 01-客户端多端/pc-web run build    # 类型检查 + 生产构建到 pc-web/dist
```

## 未建设（后续）

微信小程序、Android/iOS 原生端、桌面端、管理后台、数据大屏、IoT 设备端；均复用同一 API 契约与规则引擎，不在当前 MVP 范围。
