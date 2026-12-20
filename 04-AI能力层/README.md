# 04 · AI 能力层

## 当前实现（可解释规则引擎 + 可选 LLM 摘要）

| 能力 | 位置 | 说明 |
| --- | --- | --- |
| 需求理解（规则解析） | `backend/src/planner.mjs` `parseBriefText` | 从一句话中识别运动类型、时长、体能、同行、预算、日期、目的地关键词 |
| 路线匹配与评分 | `planner.mjs` `scoreRoute` / `recommendRoutes` | 五维打分（体能 25 / 时间 25 / 季节 15 / 风险 20 / 补给 15），角色分配与依据输出 |
| 装备匹配规则 | `backend/src/gear.mjs` | 场景—能力—装备规则，缺口优先级与预算 |
| 足垫指标解算 | `backend/src/insole.mjs` | 特征帧协议 `insole-feature-frame-v1`，BI/压力/触地/冲击/趋势提示 |
| LLM 摘要增强（可选） | `backend/src/ai.mjs` | 仅当环境变量 `LLM_API_KEY` 存在时调用 OpenAI 兼容接口；只摘要规则结论，超时 6s，失败回退规则引擎 |

## 编排原则（来自商业企划案 8.3）

1. 规则引擎回答“能不能、是否超限、缺什么”；检索与评分回答“依据是什么、哪个更合适”；LLM 只负责“把结论说清楚”。
2. 天气预警、风险提示、装备必需项与应急信息必须经规则校验后输出，LLM 不得绕过或改写判定。
3. 信息不足或冲突时输出追问与不确定项，而不是勉强给结论。
4. 所有对外结论附来源、更新时间、置信度与不确定项。

## 未建设（后续）

模型网关（多厂商路由/配额/计费）、Prompt 模板与版本管理、RAG 流水线（解析/切分/Embedding/混合检索/Rerank/评测）、Agent 编排（工具调用/MCP/多 Agent/Human-in-the-loop）、多模态（ASR/TTS/图像生成）、训练与微调（LoRA/DPO）、推理服务化（vLLM/Ollama）与 AI 评测治理（LLM-as-judge、红队）。
