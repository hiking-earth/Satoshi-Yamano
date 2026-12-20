# 多端功能分类 · v0.2

> 一套 uni-app 代码（Vue 3 + TS + Vite）构建 H5、桌面端（后续 Tauri 壳）、移动 App（app-plus）、微信小程序。
> 权威矩阵由后端 `GET /api/meta.platforms` 返回，前端「账号与多端」页按当前端高亮展示；请求头 `X-Client-Platform` 记录到登录会话。

| 功能分类 | 功能 key | H5 / PC Web | 桌面端（规划） | 移动 App（规划） | 微信小程序（规划） |
| --- | --- | --- | --- | --- | --- |
| 核心探索 | `globe3d` 3D 地球 | 完整 Canvas 高清纹理 | 完整（H5） | 完整（WebView/Canvas） | 降采样 256px Canvas |
| 核心探索 | `routes` 路线库/详情 | ✓ | ✓ | ✓ | ✓ |
| 行前决策 | `planner` 可解释规划 | ✓ | ✓ | ✓ | ✓ |
| 行前决策 | `gear` 装备清单/缺口 | ✓ | ✓ | ✓ | ✓ |
| 行前决策 | `agent` Agent 对话 | ✓（规则/可选 LLM SDK） | ✓ | ✓ | ✓ |
| 行中 / 行后 | `insole` 足垫数据演示 | ✓ | ✓ | ✓ | ✓ |
| 行中 / 行后 | `trips` 行程与复盘 | ✓ | ✓ | ✓ | ✓ |
| 账号与同步 | `account` 账号/设备管理 | ✓ | ✓ | ✓ | ✓ |
| 账号与同步 | `emailAuth` 邮箱验证码 | ✓ | ✓ | ✓ | ✓ |
| 硬件扩展 | `bleInsole` 鞋垫 BLE | — | — | 后续（App 优先） | 后续评估 |

## 交互与平台适配

- **请求方法**：微信小程序 `wx.request` 不支持 PATCH → 更新接口统一 `PUT`，FastAPI 同时兼容 `PATCH`。
- **存储**：登录令牌与匿名客户端标识使用 `uni.getStorageSync`，三端一致；H5 无跨域（同源 Caddy 反代）。
- **3D 地球**：`ExploreGlobe.vue` 在 H5 用原生 Canvas2D 绘制锚点（延迟到 nextTick 后），App/小程序使用 uni Canvas 旧接口；小程序分辨率 256px，其余按设备自适应 512–1024px。
- **桌面端**：后续以 Tauri 包裹 `dist/build/h5`（`VITE_PUBLIC_BASE=./`），不单独维护前端代码。
- **构建命令**：`npm run build:web`（H5）、`npm run build:mp-weixin`、`npm run --prefix 01-客户端多端/pc-web build:app`。
