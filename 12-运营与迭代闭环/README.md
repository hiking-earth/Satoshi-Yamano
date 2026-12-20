# 12 · 运营与迭代闭环

- 版本规则：`v主.预发布.测试`；当前测试版 `v0.0.3`；文档 v0.3。
- 变更记录：[`CHANGELOG-v0.3.md`](CHANGELOG-v0.3.md)（v0.0.1 MVP、v0.0.2 uni-app/FastAPI 重构、v0.0.3 DSH SDK + 自定义 LLM + Tauri 桌面端 + 真实发信）。
- 发布流程：更新版本与文档 → `npm run check` → `npm run build:web && npm run build:mp-weixin` → `npm run build:desktop` → 推送 GitHub → 部署 → 验证 health/meta/发信/Agent/自定义模型 → 更新 HANDOFF/CHANGELOG。
- 成本与安全：DSH 调用使用平台 DeepSeek key，自定义模型费用由用户自担；DSH 工具禁用；服务器 `.env` 与用户密钥均不入库。

## 后续优先级

1. **v0.0.4**：微信小程序配置合法域名后真机验收与提审；DSH 评测集（摘要忠实度/回退率/耗时）；自定义模型兼容性提示。
2. **v0.0.5**：真实智能足垫 BLE/原始波形协议、标定参数与 App 端打包；路线库扩充与 GPX 解析。
3. **v0.1.0 预发布**：Windows/Linux 桌面端打包与自动更新、PostgreSQL 迁移、监控告警与备份演练。
