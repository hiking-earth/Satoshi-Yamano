# 08 · 测试与质量

| 类型 | 位置 | 命令 |
| --- | --- | --- |
| 规划/装备规则（8 项） | `backend/tests/test_planner.py` | `npm run test` |
| 足垫/账本（7 项） | `backend/tests/test_metrics.py` | 同上 |
| 账号/验证码/多端设备（3 项） | `backend/tests/test_auth.py` | 同上 |
| 接口与 Agent（4 项） | `backend/tests/test_api.py` | 同上 |
| 前端类型检查 | `pc-web/src/**`（vue-tsc） | `npm run type-check:web` |
| 双端构建 | H5 / 微信小程序 | `npm run build:web`、`npm run build:mp-weixin` |
| 视觉冒烟 | 无头 Chromium 截图 | 手动/发布前检查 3D 地球与锚点 |

当前结果：pytest **22 passed**；vue-tsc 0 错；H5 与微信小程序构建成功。CI：`.github/workflows/ci.yml`（npm ci → vue-tsc → pip install → pytest → H5 构建 → 小程序构建）。

未建设：E2E 浏览器自动化、压测、兼容性矩阵、SAST/DAST、依赖漏洞扫描。
