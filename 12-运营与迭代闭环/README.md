# 12 · 运营与迭代闭环

- 版本规则：`v主.预发布.测试`；当前测试版 `v0.0.2`；文档 v0.2。
- 变更记录：[`CHANGELOG-v0.3.md`](CHANGELOG-v0.3.md)（包含 v0.0.2 技术栈重构与 v0.0.1 MVP）。
- 发布流程：更新版本与文档 → `npm run check` → `npm run build:web && npm run build:mp-weixin` → 部署 → 验证 `/api/health`、`/api/meta`、账号与 Agent → 更新 HANDOFF/CHANGELOG。
- 数据运营：示例路线替换为核验路线时附来源、核验日期、许可与不确定项；邮箱验证生产需配置 SMTP；LLM 密钥按需配置且不入库。

## 后续优先级

1. **v0.0.3**：微信小程序 AppID/上传验收；SMTP 正式发信配置；`DASHSCOPE_API_KEY` 启用通义千问摘要与评测集。
2. **v0.0.4**：真实足垫 BLE 特征帧/原始波形协议、标定参数、App 端打包；路线库扩充与 GPX 解析。
3. **v0.1.0 预发布**：Tauri 桌面端、团队协作与位置共享（单独同意）、PostgreSQL 迁移、监控告警与备份演练。

未建设：DAU/成本看板、工单与 NPS、badcase 池、A/B 实验平台、埋点 SDK。
