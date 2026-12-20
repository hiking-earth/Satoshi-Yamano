# 交接文档（HANDOFF）· v0.1

> 软件版本：`v0.0.1`（测试版）｜文档版本：`v0.1`｜日期：2026-12-20

## 1. 本次交付内容

- 依据《山野智途——AI 路线规划与智能足垫感知平台商业企划案》重建最小 MVP（前后端 + 文档 + 部署）。
- 仓库按 0–12 层组织，旧版「徒步地球」代码已从 `main` 移除（仅复用色板与装备规则思路）；旧版完整代码留存于远端标签 `archive/pre-rebuild-20261220`。
- 前端：`01-客户端多端/pc-web`（React 19 + TS + Vite，5 个视图：规划 / 路线库 / 装备账本 / 足垫数据 / 行程报告）。
- 后端：`03-业务服务集群/backend`（Node 22 零依赖；规划/装备/天气/足垫/账本/AI 摘要/JSON 存储）。
- 文档：PRD、架构、边界、版本规范、API 契约（Markdown + OpenAPI 3.1）、隐私说明、各层 README（均为 v0.1；代码/文档版本规范见 `versioning-v0.1.md`）。
- 部署：Docker Compose（app + caddy）上线香港 ECS，域名 `https://shanyezhitu.nanyuai.top`。

## 2. 环境与访问信息（不含任何密钥）

| 项 | 值 |
| --- | --- |
| 仓库 | `https://github.com/hiking-earth/Satoshi-Yamano`（唯一分支 `main`） |
| 香港服务器 | 阿里云 ECS `i-j6c4tjbs3135xvk28jmt`，Ubuntu 22.04，2C2G，公网 IP `47.238.214.62` |
| 部署目录 | `/opt/shanyezhitu`（`git clone` 或 `deploy.sh` 上传） |
| 域名解析 | 阿里云云解析账号下 `nanyuai.top` → A 记录 `shanyezhitu` → `47.238.214.62`（TTL 600） |
| 安全组 | 入方向 TCP 80 / 443 / 22 / ICMP 放行 |
| SSH | 已将本机公钥写入服务器 `/root/.ssh/authorized_keys`（密钥仅存本机，不写入仓库） |
| 云主机运维 | 阿里云 ECS 云助手（RunCommand）已可用；AccessKey 仅保存本机临时文件，不入库 |
| 运行方式 | Docker Compose：`10-部署上架/docker-compose.yml`（app + caddy，数据卷 `10-部署上架/data`） |

## 3. 部署与更新方式

```bash
# 本地一键发布（需 SSH 可达 47.238.214.62；若校园网络到 HK 22 端口不稳定，改用下方云助手/git 方式）
bash 10-部署上架/deploy.sh

# 云助手 / 服务器本机（从 GitHub 拉取最新 main 并重建）
cd /opt && rm -rf shanyezhitu.new \
  && git clone --depth 1 https://github.com/hiking-earth/Satoshi-Yamano.git shanyezhitu.new \
  && (test -d shanyezhitu/10-部署上架/data && cp -a shanyezhitu/10-部署上架/data /opt/syz-data-backup || true) \
  && (test -d shanyezhitu && mv shanyezhitu "shanyezhitu.old.$(date +%s)" || true) \
  && mv shanyezhitu.new shanyezhitu \
  && (test -d /opt/syz-data-backup && cp -a /opt/syz-data-backup shanyezhitu/10-部署上架/data || true) \
  && cd shanyezhitu && docker compose -f 10-部署上架/docker-compose.yml up -d --build
```

> 注意：替换 `/opt/shanyezhitu` 前务必备份 `10-部署上架/data`（存放 `store.json`）。

## 4. 验证证据（2026-12-20 已实测）

- [x] 本地 `npm run check`：前端 `tsc --noEmit` 通过 + 后端 23 项测试全部通过（规划 8、指标/账本 7、接口冒烟 8）
- [x] 前端生产构建成功：`vite build` 输出 `dist/index.html`、`assets/index-*.css`（11.5 kB）、`assets/index-*.js`（274 kB）
- [x] `curl https://shanyezhitu.nanyuai.top/api/health` → `{"status":"ok","name":"山野智途","version":"v0.0.1","stage":"test",...}`，HTTP 200，TLS 校验通过
- [x] 首页 `https://shanyezhitu.nanyuai.top/` 返回 200（746 bytes），`<title>山野智途 · 路线与装备智能决策</title>`；JS 资源 `/assets/index-Bhz-2NRF.js` 返回 200
- [x] `POST /api/plan`（徒步登山/8h/进阶/2026-12-21/朋友）返回 3 套方案：稳妥「香山—植物园轻徒步」100、挑战「麦理浩径第二段」94、保底「莫干山古道环线」91；`weather.available=true`（Open-Meteo，目标日「晴」）
- [x] `GET /api/meta` → `山野智途 v0.0.1 test`、11 条路线、5 条边界声明；`POST /api/gear` 鞋靴 680 km 返回健康等级「建议更换」、次均成本 50、每公里成本 0.88
- [x] 香港 ECS 容器运行：`10--app-1`（Node 22 后端 + 前端静态）与 `10--caddy-1`（80/443）均 `Up`；部署目录 `/opt/shanyezhitu`（由 GitHub `main` 克隆构建）
- [x] 阿里云基础设施：云解析 `nanyuai.top` 新增 `shanyezhitu` A → `47.238.214.62`（TTL 600）；安全组放行 TCP 80/443；SSH 公钥已写入服务器 `authorized_keys`

> 备注：首次访问时 Caddy 正在签发 Let's Encrypt 证书，前 2 次请求返回 TLS 握手错误，约 5 秒后恢复正常；后续自动续期。校园网络经代理访问偶发 502，重试即恢复，不影响线上。

## 5. 已知限制与待办

- 路线库为 11 条演示档案，开放状态/预约/天气需对接官方来源并人工复核；后续需补齐数据来源页与更新流程。
- 存储为单文件 JSON（单实例），并发与多实例需迁移 SQLite/PostgreSQL。
- 足垫为模拟特征帧演示，真实 BLE 硬件、原始波形与标定参数尚未接入。
- 未做登录与账号体系，数据按浏览器 `X-Client-Id` 隔离；换浏览器/清缓存会看不到旧数据。
- LLM 摘要需配置 `LLM_API_KEY` 才启用，当前默认规则引擎；未接入 RAG/Agent。
- 无障碍、E2E 浏览器自动化、压测、监控告警、自动备份未建设。
- 若 `shanyezhitu.nanyuai.top` 需在中国大陆访问优化，后续评估备案与国内 CDN/服务器。

## 6. 关键文件索引

- 版本号：`VERSION`（`v0.0.1`）
- 规划规则：`03-业务服务集群/backend/src/planner.mjs`
- 装备规则：`03-业务服务集群/backend/src/gear.mjs`
- 足垫解算：`03-业务服务集群/backend/src/insole.mjs`
- 接口入口：`03-业务服务集群/backend/src/server.mjs`
- 前端入口：`01-客户端多端/pc-web/src/App.tsx`
- 契约：`02-接入与安全层/contracts/openapi-v0.1.yaml`、`00-产品与架构设计/API-CONTRACTS-v0.1.md`
- 边界：`00-产品与架构设计/boundaries-v0.1.md`、`AGENTS.md`
- 部署：`10-部署上架/Dockerfile`、`docker-compose.yml`、`Caddyfile`、`deploy.sh`
