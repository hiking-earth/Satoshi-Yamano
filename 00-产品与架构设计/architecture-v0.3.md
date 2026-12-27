# 山野智途总体架构 · v0.3

> 对应软件版本：v0.0.3（测试版）。本版按商业企划案后期与智能足垫硬件融合的方向重构：
> 前端改为 uni-app 多端（以 3D 地球为核心，沿用徒步地球视觉与技术实现），后端改为 FastAPI + Agent，
> Cloudflare / CloudBase 不再使用，账号与邮箱验证码一并迁移到阿里云香港服务器。

## 界面渲染与数据边界（2026-12-22）

ExploreGlobe 共享地球投影与点选算法。H5 将画布缓冲尺寸与容器对齐，像素比上限为 2。低配设备和交互过程降低纹理采样，静止后恢复清晰度。小程序用 uni Canvas。页面动效由 services/motion.ts 与公共样式控制。

TrailProfile 按连续经差展开短线，局部等距投影绘制档案轨迹。按里程比例联动海拔，位置仅为估算。PressureMap 映射左右足四区均值，图例最大值取同一会话的最大压力。两者均复用旧接口，缺数据时不补造。

## 1. 总体架构

```text
┌──────────────────────────── 01 客户端多端（uni-app 一套代码）────────────────────────────┐
│  H5 / PC Web     桌面端（后续 Tauri 包裹 H5）     移动 App（app-plus）     微信小程序         │
│  Vue 3 + TypeScript + Vite + uni-ui                                                    │
│  ├─ 首页：3D 地球（ExploreGlobe.vue + earth-texture-renderer.ts，NASA Blue Marble 纹理）   │
│  ├─ 规划：追问表单 + AgentBox + 最多三套匹配方案 + 装备/检查单/应急卡/天气 + 保存行程          │
│  ├─ 路线库/详情、装备账本、足垫数据（特征帧演示）、行程与复盘、账号与多端                   │
│  └─ 统一请求层：X-Client-Id / X-Client-Platform / Bearer Token；H5 专属代码条件编译          │
└──────────────────────────────────────┬──────────────────────────────────────────────────┘
                                       │ HTTPS（Caddy 自动证书 / gzip / 反代 :3000）
                                       ▼
┌──────────────────────────── 03 业务服务集群（FastAPI 单体）──────────────────────────────┐
│ app/main.py：安全响应头、CORS、统一错误、静态托管 H5（/）与路由                            │
│ app/routers/  system(health/meta/platforms) · routes(list/detail/parse/plan) · weather     │
│               gear · trips · insole · account · agent                                     │
│ app/services/ planner（五维评分/三角色/检查单/应急卡） · gear（清单缺口） · insole（BI 等）   │
│               ledger（账本/复盘） · weather（Open-Meteo/降级） · auth（验证码/JWT/设备）     │
│               mailer（smtplib） · agent（工具编排 + DashScope/OpenAI SDK 摘要）             │
│ app/data/seed_routes.json（11 条示例路线）                                                 │
└──────────────────────────────────────┬──────────────────────────────────────────────────┘
                                       ▼
┌──────────────── 06 存储层 / 外部依赖 ────────────────┐  ┌──── 账号发信 / Agent SDK ────┐
│ SQLite（DATA_DIR/shanyezhitu.db）：users / codes /   │  │ SMTP（阿里云邮件推送等，env） │
│ sessions / records(gear, trips, insole)              │  │ DashScope SDK（通义千问）     │
│ Docker 数据卷：/opt/shanyezhitu/10-部署上架/data     │  │ OpenAI SDK（兼容接口）        │
└──────────────────────────────────────────────────────┘  └───────────────────────────────┘
```

## 2. 0–12 层映射

| 层 | 目录 | v0.0.2 实物 |
| --- | --- | --- |
| 0 产品与架构设计 | `00-产品与架构设计/` | PRD/架构/边界/版本/接口契约/多端矩阵/交接（v0.2）+ 历史 docs、handover |
| 1 客户端多端 | `01-客户端多端/pc-web/` | uni-app 多端工程：8 个页面 + ExploreGlobe 3D 地球 + uni-ui；保留旧子目录骨架 |
| 2 接入与安全层 | `02-接入与安全层/` | `contracts/openapi-v0.3.yaml`；安全头/CORS/校验由 FastAPI 中间件与 Pydantic 实现 |
| 3 业务服务集群 | `03-业务服务集群/backend/` | FastAPI 应用（routers/services/data/tests），账号/规划/装备/行程/足垫/Agent |
| 4 AI 能力层 | `04-AI能力层/` + `backend/app/services/agent.py` | 规则 Agent 工具编排 + DashScope/OpenAI SDK 可选摘要（失败回退） |
| 5 中间件层 | `05-中间件层/` | 无自建中间件；Caddy + 单进程 FastAPI + SQLite WAL |
| 6 存储层 | `06-存储层/` + `backend/app/services/store.py` | SQLite（用户、验证码、会话、业务记录）；生产数据卷持久化 |
| 7 安全与合规 | `07-安全与合规/` | 隐私说明 v0.2、密码 scrypt、验证码 HMAC、JWT 会话、设备下线、注销清理 |
| 8 测试与质量 | `08-测试与质量/` | pytest 22 项（规划/指标/账号/接口/Agent）+ vue-tsc + H5/小程序构建 |
| 9 工程化与 CI/CD | `09-工程化与CI-CD/` + `.github/workflows/ci.yml` | CI：npm ci → vue-tsc → pip install → pytest → H5 构建 → 小程序构建 |
| 10 部署上架 | `10-部署上架/` | Dockerfile 多阶段（Node 构建 H5 → Python 运行）、compose、Caddyfile、deploy.sh |
| 11 可观测与运维 | `11-可观测与运维/` | `/api/health`、`/api/docs`、访问日志与 X-Request-Id、Docker 日志 |
| 12 运营与迭代闭环 | `12-运营与迭代闭环/` | CHANGELOG v0.2、版本节奏、后续硬件/多端迭代清单 |

## 3. 复用自旧版「徒步地球」

| 资产 | 处理 |
| --- | --- |
| `ExploreGlobe.vue`、`earth-texture-renderer.ts`、`globe-projection.ts`、`globe-input.ts`、`globe-control.ts`、`earth-texture.json` | 迁入 `pc-web/src/components/globe/` 与 `src/services/`；3D 地球纹理投影与交互直接复用（H5 锚点改用原生 Canvas2D 绘制并延迟到 DOM 更新后，避免 uni-canvas 清空） |
| `shared/design/palette.json` / `palette.css` | 保持原路径，并由 `pc-web/src/theme/palette.ts` 与 `styles/index.css` 读取，保证深空/强调绿/玻璃面板风格一致 |
| 规划与装备规则思路 | 重写为 Python 纯函数（planner/gear/insole/ledger），五维评分、装备三级清单、BI 公式与阈值保持一致 |
| 历史文档与安全说明 | 保留在 `00-产品与架构设计/docs`、`handover`、`01-客户端多端/docs`、`.github/SECURITY.md` |

## 4. 多端策略

- 一套 uni-app 代码：H5 为当前主入口与线上交付；微信小程序已通过编译验证（3D 地球自动降采样至 256px）；App 端通过 `uni build -p app` 构建；桌面端后续用 Tauri 包裹 H5 产物。
- 功能按端分类由后端 `/api/meta.platforms` 维护（见 `00-产品与架构设计/multi-end-v0.3.md`），前端「账号与多端」页按当前端高亮展示。
- 平台差异：`X-Client-Platform` 随每个请求上报并写入登录会话，用于设备管理与后续按端能力开关；写接口使用 `PUT`（后端兼容 `PATCH`）以适配微信小程序请求限制。

## 5. 账号与验证码流程

1. `POST /api/account/verification-code`：校验邮箱与用途（register/login/reset）→ 60 秒冷却 → 生成 6 位验证码（只存 HMAC 摘要，10 分钟有效）→ SMTP 发信（`smtplib`）；未配置 SMTP 且 `AUTH_DEV_MODE=1` 时返回 `devCode` 供演示联调。
2. `POST /api/account/register`：校验验证码 → scrypt 哈希密码 → 创建用户 → 签发 JWT（HS256，含 `jti`）并写入 `sessions` 表。
3. `POST /api/account/login`：支持密码或邮箱验证码登录；失败统一 `INVALID_CREDENTIALS`。
4. 登录后请求携带 `Authorization: Bearer <token>`，`get_owner` 将数据归属从 `anon:<clientId>` 切换为 `user:<id>`；设备页支持查看/下线其他端会话。
5. 重置密码/注销：验证码重置后吊销全部会话；注销需当前密码并删除该用户全部业务记录。

## 6. Agent 编排与 SDK

- 流程：意图识别 → 工具调度（parse_brief / search_routes / build_plan / fetch_weather / gear_advice / build_checklist / insole_simulate / gear_ledger）→ 形成确定性草稿 → 可选 LLM 摘要。
- LLM 适配：优先 `DASHSCOPE_API_KEY` 走 `dashscope.Generation.call`（通义千问）；否则 `LLM_API_KEY` 走 `openai.OpenAI().chat.completions`；均超时保护，失败自动回退规则 Agent（`mode: rule-agent`）。
- 安全：LLM 只能基于工具结果做摘要，不得新增路线/天气、改判必需装备或给出医疗诊断；返回 `trace` 让每次工具调用可追溯。

## 7. 演进路线（与硬件融合）

1. 接入真实智能足垫：BLE 特征帧/事件帧/原始波形协议、标定参数版本管理（复用 `insole-feature-frame-v1` 解算管线与 App 端）。
2. 多端完善：微信小程序 BLE/登录完善、Tauri 桌面端离线缓存、App 打包与推送。
3. 知识增强：路线/装备 RAG（DashScope Embedding + 引用溯源）、评测集与 badcase 闭环。
4. 规模与合规：PostgreSQL 迁移、对象存储、SMTP 独立域名配置、备案与隐私政策定稿。

## 8. v0.3 增补（软件 v0.0.3）

### 8.1 Agent 摘要层：DeepSeek Harness（DSH）Python SDK

```text
用户消息 → 规则意图路由 → 规则工具链（parse_brief/search_routes/build_plan/weather/gear/checklist/insole/ledger）
        → 确定性草稿（规则引擎，安全与必需项权威）
        → LLM 摘要层（按优先级）：
           ① 用户自定义 OpenAI 兼容接口（账号页配置；openai SDK；失败直接回退规则，不改用平台密钥）
           ② DSH Python SDK（app/vendor/deepseek_harness + npm @deepseek-ai/dsh@0.3.0-rc.4；DeepSeek key）
           ③ DashScope SDK / OpenAI 环境变量兜底
           ④ 规则 Agent（rule-agent，默认离线可用）
        → reply + mode + trace + plan?
```

- **适配层**：`backend/app/services/dsh_runtime.py` 使用独立 `DSH_HOME`（`DATA_DIR/dsh-home`）与临时空工作区，启动 `dsh --profile sdk-minimal --patch app/dsh_patch.yml`；`dsh_patch.yml` 禁用 `persistent-bash / persistent-pwsh / tool-fs / terminal-* / subprocess / pty / jobs / mcp-resources`，DSH 只接收拼好的规则摘要提示词，无工具调用能力。
- **密钥隔离**：vendored `deepseek_harness/client.py` 改为只继承 PATH/HOME/TMPDIR/代理等最小环境变量，再注入 `DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`DSH_HOME`，不向 DSH 子进程传递 SMTP/JWT 等后端密钥；DSH 子进程仍使用 Node 22 运行（`@deepseek-ai/dsh` 需 Node 22/24）。
- **并发与超时**：后端线程信号量并发上限 2，异步 `wait_for` 超时 `DSH_TIMEOUT_SECONDS=45`；DSH 摘要使用 `reasoning_effort=low` + `max_tokens=1536`（避免推理模型把输出预算耗在 reasoning 上导致 max-tokens）；自定义 OpenAI 模型使用 `max_tokens=1024`、超时 30 秒；前端 `uni.request` 超时 90 秒；失败/超时在 `trace.llm_summarize` 标注并回退规则 Agent。
- **运行时体积**：Docker 构建阶段 `npm install @deepseek-ai/dsh@0.3.0-rc.4` 约 930MB，镜像包含 Node 二进制 + `/opt/dsh`；服务器配置 2GB swap 保障构建。

### 8.2 用户自定义 OpenAI 兼容模型

- 表 `user_llm_configs(user_id, mode, base_url, model, api_key_enc, api_key_last4, updated_at)`；`api_key_enc` 为 Fernet 密文（密钥由 JWT secret 派生），接口只回传 `sk-…末4位`。
- `validate_base_url`：仅 HTTPS（`LLM_ALLOW_PRIVATE_BASE_URL=1` 仅测试允许本机 HTTP）；拒绝 localhost/内网/链路本地/保留 IP 与解析到非公网 IP 的域名，防 SSRF。
- 自定义配置优先于平台默认；`PUT /api/account/llm` 保存（省略 apiKey 时复用已存密文）、`POST /api/account/llm/test` 测试连接、`DELETE /api/account/llm` 恢复默认。
- 模型摘要仍只能改写规则结论的表达，不得新增事实；`/api/plan` 的 `ai.mode` 同步反映 `custom-openai-sdk / dsh-sdk / rule-engine`。

### 8.3 桌面端（Tauri 2）

- `01-客户端多端/desktop/src-tauri/`：`tauri.conf.json` 前端产物指向 `../../pc-web/dist/build/h5`；窗口 1280×860（最小 980×640）；identifier `top.nanyuai.shanyezhitu`；capabilities 仅 `core:default`。
- 桌面端加载 `tauri://localhost` 或 `http://tauri.localhost` 时，`pc-web/src/api/http.ts` 自动把 API 基址切到 `https://shanyezhitu.nanyuai.top`；后端 CORS 已允许两个 Tauri 源。可用 `VITE_API_BASE` 覆盖。
- 本机 macOS arm64 构建产物：`山野智途.app`（4.7MB）与 `山野智途_0.0.3_aarch64.dmg`（2.5MB，CRC 校验通过）；Tauri 自带 dmg 脚本受本机 grep 兼容问题影响，dmg 用 `hdiutil create` 生成并验证。

### 8.4 发信与多端

- 阿里云邮件推送 DirectMail：平台主发信域名 `shanyezhitu.nanyuai.top`（已验证 DomainStatus=0，MX/SPF/DKIM/DMARC 全部验证通过），发信地址 `verify@shanyezhitu.nanyuai.top`（MailAddressId 551688），SMTP `smtpdm.aliyun.com:465` SSL。`mail.yipu.nanyuai.top`（DomainId 595886）与发信地址 `noreply@mail.yipu.nanyuai.top`（551687）已恢复，重新生成 DKIM 并补齐 MX/SPF/DKIM/DMARC；`mail.nanyuai.top` 与 `verify@mail.nanyuai.top` 保持原样。
- 线上 `AUTH_DEV_MODE=0`，`verification-code` 不再返回 `devCode`，真实验证码通过 SMTP 发送。
- 微信小程序正式 AppID `wx73248e013d48b534`（沿用徒步地球 ID），写入 `pc-web/src/manifest.json` 并重新构建 `dist/build/mp-weixin`。


## 首页与规划页交互（2026-12-22 本地修订）

首页展示路线档案、数据来源与更新时间。档案顺序不代表适合程度，评分和天气只使用规划结果中的数据。
用户主动提交文字后，首页通过内存传递一次需求。规划页先解析条件，再请求方案。刷新页面或打开带参数的路线链接只预填，不自动提交。移动端在 900px 及以下使用七个短标签，详情操作区独立位于导航上方。

## 路线与地点目录 · 20261226

目录服务从只读快照与独立修订库组装资料。检索、视口聚合、地图线形与规划资格分别处理。评分与对话共享候选校验，未核验的外部记录仅可查阅。见[数据对照与验收记录](目录接入与验收-v0.3.md)。

## 路线库运动项目筛选

后端统一派生运动项目并按全库过滤。列表统计先于分页，地图在相同条件下按视口聚合。目录摘要与原始详情分开传输。我的路线和推荐路线在各自授权结果内统计。见[改动与验收清单](运动项目筛选验收-v0.3.md)。

## 20261227 潜点替换

20261227 增量接入使用 active_catalog 作为当前工作目录。来源和修订按批次隔离。非潜水记录保留旧审核，潜点整批替换。历史来源只用于校验和回滚。见[更新与验收记录](潜点替换与增量验收-v0.3.md)。

## 路线审查后台 v0.3

审查页复用账号会话，FastAPI 每次校验服务端角色。任务、草稿、变更和日志共用目录 SQLite 事务。公开目录、人工规划与 AI 规划只使用生效资料。详见 [路线审查后台](路线审查后台-v0.3.md)。
