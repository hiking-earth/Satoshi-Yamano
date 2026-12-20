# 09 · 工程化与 CI/CD

- 根 `package.json` 统一脚本：`dev:web / dev:api / build:web / build:mp-weixin / type-check:web / test / check / build`。
- 前端依赖与锁文件：`01-客户端多端/pc-web/package.json`、`package-lock.json`（uni-app 3.0 + Vue 3.4 + Vite 5.2 + uni-ui）。
- 后端依赖：`03-业务服务集群/backend/requirements.txt`（FastAPI/Pydantic/httpx/PyJWT/openai/dashscope 等，Python 3.12+）。
- CI：`.github/workflows/ci.yml`（GitHub 要求根路径）：setup-node 22 + cache npm → `npm --prefix ... ci` → `npm run type-check:web` → setup-python 3.12 + `pip install -r requirements.txt` → `npm test` → `npm run build:web` → `npm run build:mp-weixin`。
- 版本发布：更新 `VERSION`、根/前端 `package.json`、`manifest.json` → 更新 CHANGELOG/HANDOFF/契约 → `npm run check` → 部署 → 验证 `/api/health`。
- 约定：代码文件中文概述注释、密钥不入库、0–12 目录骨架只增不删、写接口用 PUT 兼容小程序。
