# 08 · 测试与质量

| 类型 | 位置 | 命令 |
| --- | --- | --- |
| 规划/装备规则（8 项） | `backend/tests/test_planner.py` | `npm run test` |
| 足垫/账本（7 项） | `backend/tests/test_metrics.py` | 同上 |
| 账号/验证码/多端设备（3 项） | `backend/tests/test_auth.py` | 同上 |
| 接口与 Agent（4 项） | `backend/tests/test_api.py` | 同上 |
| 自定义 LLM 配置/加密/SSRF/Agent 生效（3 项） | `backend/tests/test_llm_config.py` | 同上 |
| 前端类型检查 | `pc-web/src/**`（vue-tsc） | `npm run type-check:web` |
| 双端构建 | H5 / 微信小程序 | `npm run build:web`、`npm run build:mp-weixin` |
| 桌面端构建 | Tauri 2（macOS `.app` + dmg） | `npm run build:desktop` |
| 真实 DSH 集成 | 本地 `DSH_BIN` + `DEEPSEEK_API_KEY` 实测 `/api/agent/chat` → `mode=dsh-sdk` | 发布前手工验证 |

当前结果：pytest **25 passed**；vue-tsc 0 错；H5、微信小程序（appid `wx73248e013d48b534`）构建成功；Tauri `.app`（4.7MB）与 dmg（2.5MB，CRC 校验通过）构建成功。CI：`.github/workflows/ci.yml`。

未建设：E2E 浏览器自动化、压测、兼容性矩阵、SAST/DAST、依赖漏洞扫描、DSH 结果评测集。
