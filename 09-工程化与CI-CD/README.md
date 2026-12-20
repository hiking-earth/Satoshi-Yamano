# 09 · 工程化与 CI/CD

- 根 `package.json` 统一脚本：`dev:web / dev:api / dev:desktop / build:web / build:mp-weixin / build:desktop / type-check:web / test / check / build`。
- 前端依赖与锁文件：`01-客户端多端/pc-web/package.json`、`package-lock.json`；桌面端：`01-客户端多端/desktop/package.json`、`package-lock.json`、`src-tauri/Cargo.lock`。
- 后端依赖：`03-业务服务集群/backend/requirements.txt`（Python 3.12+，含 `cryptography`）；DSH 运行时：`03-业务服务集群/backend/dsh-package.json`（`@deepseek-ai/dsh@0.3.0-rc.4`）。
- CI：`.github/workflows/ci.yml`（setup-node 22 → npm ci → vue-tsc → setup-python 3.12 → pip install → pytest 25 项 → H5 构建 → 小程序构建）。
- 版本发布：更新 `VERSION`、根/前端/桌面 `package.json`、`manifest.json`、`src-tauri/tauri.conf.json`/`Cargo.toml` → 更新 CHANGELOG/HANDOFF/契约 → `npm run check` + 双端构建 + 桌面构建 → 部署 → 验证 `/api/health`、`/api/meta`、Agent、自定义 LLM、真实发信。
- 约定：代码文件中文概述注释、密钥只存服务器 `.env`、0–12 目录骨架只增不删、写接口用 PUT 兼容小程序、DSH 工具保持禁用。
