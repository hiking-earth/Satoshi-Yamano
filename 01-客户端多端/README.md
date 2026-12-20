# 01 · 客户端多端（uni-app 一套代码）

目录：[`pc-web/`](pc-web/)（保留原命名；代码已迁移为 uni-app 多端工程，其余旧子目录保留骨架）。

## 技术栈

- **uni-app**（`3.0.0-5020620260917001`）+ **Vue 3.4** + **TypeScript** + **Vite 5.2** + **@dcloudio/uni-ui** 组件库（`uni-icons`）。
- 一套代码构建：**H5 / PC Web**（主入口，已上线）、**微信小程序**（构建验证通过，3D 地球自动降采样）、**移动 App**（app-plus 构建配置就绪）、**桌面端**（后续 Tauri 包裹 H5）。

## 页面与模块

| 页面 | 路径 | 功能 |
| --- | --- | --- |
| 3D 地球首页 | `src/pages/index/index.vue` | 沿用徒步地球风格的 3D 地球（`src/components/globe/ExploreGlobe.vue`）+ 路线锚点 + 路线面板 + 快捷入口 |
| 规划 | `src/pages/plan/plan.vue` | 追问表单 + AgentBox + 三套可解释方案 + 装备/检查单/应急卡/天气 + 保存行程 |
| 路线库 / 详情 | `src/pages/routes/routes.vue`、`src/pages/route/detail.vue` | 七类运动筛选、海拔剖面、风险/补给/撤离线/来源 |
| 装备账本 | `src/pages/gear/gear.vue` | 登记、成本指标、健康更换提示、删除 |
| 足垫数据 | `src/pages/insole/insole.vue` | 特征帧模拟、BI/压力分区/触地/冲击/提示 |
| 行程与报告 | `src/pages/trips/trips.vue` | 实际数据与反馈、复盘报告 |
| 账号与多端 | `src/pages/account/account.vue` | 邮箱验证码注册/登录/重置、设备下线、多端功能矩阵、注销 |

## 3D 地球复用

`src/components/globe/` 复用旧版徒步地球代码并适配：`ExploreGlobe.vue`、`earth-texture-renderer.ts`、`earth-texture.json`、`globe-projection.ts`、`globe-input.ts`；`src/services/globe-control.ts`；色板 `shared/design/palette.{json,css}` 与 `src/theme/palette.ts`。H5 路线锚点改用原生 Canvas2D 在 `nextTick` 后绘制，避免 uni-canvas 清空。

## 命令

```bash
npm --prefix 01-客户端多端/pc-web install
npm run dev:web          # H5 开发 :5173（/api 代理 :8000）
npm run build:web        # H5 → dist/build/h5
npm run build:mp-weixin  # 微信小程序 → dist/build/mp-weixin
npm run type-check:web   # vue-tsc
```
