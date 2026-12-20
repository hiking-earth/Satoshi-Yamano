# 09 · 工程化与 CI/CD

## 目录与脚本

| 资源 | 位置 | 说明 |
| --- | --- | --- |
| 根 `package.json` | 根目录 | 统一脚本入口：`build`、`check`、`test`、`dev:web`、`dev:api`、`start` |
| 前端清单与锁文件 | `01-客户端多端/pc-web/package.json`、`package-lock.json` | React 19、Vite 7、TypeScript 5.9 |
| 后端清单 | `03-业务服务集群/backend/package.json` | 零依赖，仅声明 ESM 与脚本 |
| 版本号 | 根 `VERSION` | `v0.0.1`（当前测试版），由前后端共同读取/同步 |
| 代码规范 | `.gitattributes`、`.gitignore`、`.nvmrc`、`.dockerignore` | LF 换行、忽略密钥/产物、Node 22 |
| CI 工作流 | `.github/workflows/ci.yml` | GitHub 强制根路径；步骤见下 |
| 部署脚本 | `10-部署上架/deploy.sh` | 构建 → 测试 → 上传 → compose 重建 |

## 常用命令

```bash
npm --prefix 01-客户端多端/pc-web install   # 安装前端依赖
npm run build       # 构建前端（tsc --noEmit + vite build → pc-web/dist）
npm run check       # 前端类型检查 + 后端 23 项测试
npm test            # 仅后端测试（node --test）
npm run dev:api     # 后端开发 :3000
npm run dev:web     # 前端开发 :5173（/api 代理到 :3000）
bash 10-部署上架/deploy.sh   # 本地构建并部署到香港 ECS
```

## 工程约定

- 后端零第三方运行时依赖；新增依赖必须说明理由并更新文档。
- 所有代码文件以中文概述注释开头；重要规则/阈值写中文注释。
- 提交前运行 `npm run check && npm run build`；CI 在 `main` 推送与 PR 时自动复验。
- 不提交 `node_modules/`、`dist/`、`06-存储层/runtime/`、`10-部署上架/data/` 与任何密钥。
- 版本发布流程：更新 `VERSION` + 三个 `package.json` → 更新 `CHANGELOG-v0.1.md` 与接口契约（如有变更）→ 测试 → 部署 → 验证线上 `/api/health`。

## 未建设

Docker 镜像仓库/签名、多环境（dev/staging/prod）隔离、GitHub Actions 自动部署（当前为本地 `deploy.sh` 手动触发）、自动化回滚脚本、依赖与镜像安全扫描。
