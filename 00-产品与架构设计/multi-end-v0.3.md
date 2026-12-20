# 多端功能分类 · v0.3

> 一套 uni-app 代码（Vue 3 + TS + Vite）构建 H5、桌面端（Tauri 2 壳）、移动 App（app-plus）、微信小程序。
> 权威矩阵由后端 `GET /api/meta.platforms` 返回，前端「账号与多端」页按当前端高亮展示；请求头 `X-Client-Platform` 记录到登录会话。

| 功能分类 | 功能 key | H5 / PC Web（已上线） | 桌面端（Tauri 2，已构建） | 移动 App（构建配置就绪） | 微信小程序（已构建，待真机验收） |
| --- | --- | --- | --- | --- | --- |
| 核心探索 | `globe3d` 3D 地球 | 完整 Canvas 高清纹理 | 完整（加载 H5） | 完整（WebView/Canvas） | 降采样 256px Canvas |
| 核心探索 | `routes` 路线库/详情 | ✓ | ✓ | ✓ | ✓ |
| 行前决策 | `planner` 可解释规划 | ✓ | ✓ | ✓ | ✓ |
| 行前决策 | `gear` 装备清单/缺口 | ✓ | ✓ | ✓ | ✓ |
| 行前决策 | `agent` Agent 对话 | ✓（DSH SDK + 自定义 OpenAI 模型） | ✓ | ✓ | ✓ |
| 行中 / 行后 | `insole` 足垫数据演示 | ✓ | ✓ | ✓ | ✓ |
| 行中 / 行后 | `trips` 行程与复盘 | ✓ | ✓ | ✓ | ✓ |
| 账号与同步 | `account` 账号/设备管理 | ✓ | ✓ | ✓ | ✓ |
| 账号与同步 | `emailAuth` 邮箱验证码（真实 SMTP） | ✓ | ✓ | ✓ | ✓ |
| 账号与同步 | `customLlm` 自定义 OpenAI 兼容模型 | ✓ | ✓ | ✓ | ✓ |
| 硬件扩展 | `bleInsole` 鞋垫 BLE | — | — | 后续（App 优先） | 后续评估 |

## 交互与平台适配

- **请求方法**：微信小程序 `wx.request` 不支持 PATCH → 更新接口统一 `PUT`，FastAPI 同时兼容 `PATCH`。
- **API 基址**：`src/api/http.ts` 在 H5 同源页面使用相对路径；Tauri 桌面端（`tauri://localhost` / `http://tauri.localhost`）、App 与微信小程序默认访问 `https://shanyezhitu.nanyuai.top`，可用 `VITE_API_BASE` 覆盖；请求超时 90 秒以覆盖 DSH/自定义模型推理耗时。
- **3D 地球**：`ExploreGlobe.vue` 在 H5 用原生 Canvas2D 绘制锚点（延迟到 nextTick 后），App/小程序使用 uni Canvas 旧接口；小程序分辨率 256px，其余按设备自适应 512–1024px。
- **桌面端**：`01-客户端多端/desktop/` Tauri 2 包裹 `pc-web/dist/build/h5`，窗口标题「山野智途 · 3D 地球路线规划」，identifier `top.nanyuai.shanyezhitu`；CORS 放行 Tauri 两个源。
- **微信小程序**：`manifest.json` 正式 AppID 为 `wx73248e013d48b534`（沿用徒步地球）；上线前需在微信公众平台配置 request 合法域名与隐私协议。
- **构建命令**：`npm run build:web`（H5）、`npm run build:mp-weixin`、`npm run --prefix 01-客户端多端/pc-web build:app`、`npm run build:desktop`（Tauri）。
