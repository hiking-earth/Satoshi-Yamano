# 04 · AI 能力层

## Agent 编排（`backend/app/services/agent.py`）

- 单一智能体：意图识别 → 工具调度（`parse_brief / search_routes / build_plan / fetch_weather / gear_advice / build_checklist / insole_simulate / gear_ledger`）→ 确定性草稿 → 可选 LLM 摘要；`/api/agent/chat` 返回 `reply / mode / trace / plan?`。
- **SDK 接入**：优先 `DASHSCOPE_API_KEY` 使用 `dashscope.Generation.call`（通义千问 `qwen-plus`）；否则 `LLM_API_KEY` 使用 `openai` SDK（OpenAI 兼容）；9 秒超时保护；失败/未配置回退规则 Agent（`mode=rule-agent`）。
- **安全边界**：LLM 只做规则工具结果的摘要，不得新增路线/天气、改判必需装备或给出医疗诊断；规则引擎兜底。

## 规则能力

- 需求解析与规范化（`planner.py`）、五维可解释评分与三角色方案、装备清单缺口（`gear.py`）、足垫特征帧解算与 BI（`insole.py`）、账本与复盘（`ledger.py`）、Open-Meteo 天气窗口（`weather.py`）。

## 未建设（后续）

RAG（文档解析/切分/Embedding/混合检索/Rerank/评测）、知识库（路线与装备引用溯源）、多 Agent 协作、多模态生成/语音、模型微调与推理服务化、LLM-as-judge 评测集。
