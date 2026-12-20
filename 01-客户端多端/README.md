# 01 · 客户端多端（uni-app 一套代码 + Tauri 2 桌面壳）

目录：[`pc-web/`](pc-web/)（uni-app 多端前端）、[`desktop/`](desktop/)（Tauri 2 桌面端）；其余旧命名子目录保留骨架（空目录 `.gitkeep`）。

## 技术栈与端

| 端 | 状态 | 实现 |
| --- | --- | --- |
| H5 / PC Web | 已上线（`https://shanyezhitu.nanyuai.top`） | uni-app 3.0 + Vue 3.4 + TypeScript + Vite 5.2 + `@dcloudio/uni-ui` |
| 桌面端 macOS | 已构建 `.app` + dmg | `desktop/src-tauri/` Tauri 2 壳加载 `pc-web/dist/build/h5`；Tauri 源自动使用线上 API |
| 微信小程序 | 已构建，待真机验收 | `uni build -p mp-weixin`；正式 AppID `wx73248e013d48b534`（沿用徒步地球） |
| 移动 App | 构建配置就绪 | `uni build -p app`（`manifest.json` app-plus） |

## 页面与模块

| 页面 | 路径 | 功能 |
| --- | --- | --- |
| 3D 地球首页 | `src/pages/index/index.vue` | 沿用徒步地球风格 3D 地球（`src/components/globe/ExploreGlobe.vue`）+ 路线锚点 + 路线面板 + 快捷入口 |
| 规划 | `src/pages/plan/plan.vue` | 追问表单 + AgentBox + 三套可解释方案 + 装备/检查单/应急卡/天气 + 保存行程 |
| 路线库 / 详情 | `src/pages/routes/routes.vue`、`src/pages/route/detail.vue` | 七类运动筛选、海拔剖面、风险/补给/撤离线/来源 |
| 装备账本 | `src/pages/gear/gear.vue` | 登记、成本指标、健康更换提示、删除 |
| 足垫数据 | `src/pages/insole/insole.vue` | 特征帧模拟、BI/压力分区/触地/冲击/提示 |
| 行程与报告 | `src/pages/trips/trips.vue` | 实际数据与反馈、复盘报告 |
| 账号与多端 | `src/pages/account/account.vue` | 真实邮箱验证码注册/登录/重置、设备下线、多端矩阵、**AI 模型配置（平台 DSH / 自定义 OpenAI 兼容接口）**、注销 |

## 请求层与多端适配

- `src/api/http.ts`：H5 同源使用相对路径；Tauri（`tauri://localhost` / `http://tauri.localhost`）、App、微信小程序默认请求 `https://shanyezhitu.nanyuai.top`，可用 `VITE_API_BASE` 覆盖；超时 60 秒；写接口使用 `PUT`（后端兼容 `PATCH`）。
- 3D 地球：`src/components/globe/` 复用 `ExploreGlobe.vue`、`earth-texture-renderer.ts`、`earth-texture.json`、`globe-projection.ts`、`globe-input.ts`；`src/services/globe-control.ts`；H5 锚点用原生 Canvas2D 在 `nextTick` 后绘制。
- 色板：`shared/design/palette.{json,css}` → `src/theme/palette.ts`。

## 命令

```bash
npm --prefix 01-客户端多端/pc-web install
npm run dev:web          # H5 开发
npm run build:web        # H5 → dist/build/h5
npm run build:mp-weixin  # 微信小程序 → dist/build/mp-weixin
npm run type-check:web   # vue-tsc
npm --prefix 01-客户端多端/desktop install
npm run build:desktop    # Tauri 2 桌面端（.app / dmg / 平台安装包）
```
