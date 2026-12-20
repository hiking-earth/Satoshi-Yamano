# 山野智途桌面端（Tauri 2）

位置：`01-客户端多端/desktop/`。职责：用 Tauri 2 壳加载 `../pc-web/dist/build/h5`（uni-app 构建产物），保持与 H5 / 微信小程序同一套界面与后端 API。

- 技术栈：Tauri 2（Rust）+ 系统 WebView；前端复用 `../pc-web`（uni-app + Vue 3 + TS + Vite），不重复写业务代码。
- 后端地址：Tauri 源（`tauri://localhost` / `http://tauri.localhost`）下 `src/api/http.ts` 自动指向 `https://shanyezhitu.nanyuai.top`；本地 dev 走 Vite 代理 `http://localhost:8000`。后端 CORS 已允许两个 Tauri 源。
- 安全：`capabilities/default.json` 仅授予 `core:default`，不引入 Shell / FS / HTTP 插件；`agent` 的 DSH SDK 工具在服务端已全部禁用。

## 命令

```bash
npm --prefix 01-客户端多端/desktop install
npm --prefix 01-客户端多端/desktop run dev     # 开发：先启动 FastAPI :8000，再起 uni-app dev + Tauri 窗口
npm --prefix 01-客户端多端/desktop run build   # 生产：构建 H5 → 编译 Tauri → 生成 .app / .dmg（macOS）
```

产物：`01-客户端多端/desktop/src-tauri/target/release/bundle/`（macOS 为 `macos/山野智途.app` 与 `dmg/山野智途_0.0.3_*.dmg`）。
Windows 需在 Windows 运行 `npm run build` 生成 `.msi` / `.exe`；Linux 生成 `.deb` / `.AppImage`。
