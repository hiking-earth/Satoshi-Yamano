# 04 · AI 能力层

## Agent 编排（`backend/app/services/agent.py`）

- 单一智能体：意图识别 → 规则工具调度（`parse_brief / search_routes / build_plan / fetch_weather / gear_advice / build_checklist / insole_simulate / gear_ledger`）→ 确定性草稿 → LLM 摘要层。
- 响应：`/api/agent/chat` 返回 `reply / mode / model / llmNote / trace / plan?`；`/api/plan` 返回 `ai:{mode,enabled,model?,summary?,note?}`。

### LLM 摘要层优先级

1. **用户自定义 OpenAI 兼容模型**（`mode=custom-openai-sdk`）：账号页配置 `baseUrl` + `apiKey` + `model`，`openai` SDK 调用（`max_tokens=1024`、超时 30s）；失败直接回退规则 Agent，不改用平台密钥。
2. **DeepSeek Harness Python SDK**（`mode=dsh-sdk`）：`app/services/dsh_runtime.py` + `app/vendor/deepseek_harness`（上游 `python/sdk` 提交 `9e7a0955`）+ `@deepseek-ai/dsh@0.3.0-rc.4` 运行时；`--profile sdk-minimal --patch app/dsh_patch.yml` 禁用全部工具；独立 `DSH_HOME` 与临时空工作区；`DEEPSEEK_API_KEY` / `DEEPSEEK_BASE_URL` 通过最小环境变量注入；`reasoning_effort=low`、`max_tokens=1536`、超时 45s、并发上限 2；失败回退。
3. **DashScope SDK / OpenAI 环境变量**兜底（`dashscope-sdk` / `openai-sdk`）。
4. **规则 Agent**（`mode=rule-agent`）：离线可用，永远兜底。

### 适配与安全要点

- vendored `client.py` 仅向 DSH 子进程继承 PATH/HOME/TMPDIR/代理等安全变量，不泄露 SMTP/JWT 等密钥。
- `dsh_patch.yml` 禁用 `persistent-bash`、`persistent-pwsh`、`tool-fs`、`terminal-bash/pwsh`、`subprocess`、`pty`、`jobs`、`mcp-resources`。
- LLM 只做规则结论摘要，不得新增路线/天气、改判必需装备或给出医疗诊断；`trace.llm_summarize` 标注模式与回退原因。
- 自定义模型配置：`llm_config.py`（Fernet 加密、掩码、HTTPS/SSRF 校验、测试连接）。

## 规则能力

需求解析与规范化、五维可解释评分与三角色方案（`planner.py`）、装备清单缺口（`gear.py`）、足垫特征帧解算与 BI（`insole.py`）、账本与复盘（`ledger.py`）、Open-Meteo 天气窗口（`weather.py`）、多端矩阵（`platforms.py`）。

## 未建设（后续）

RAG（解析/切分/Embedding/混合检索/Rerank/评测）、知识库引用溯源、多 Agent 协作、多模态/语音、模型微调与推理服务化、LLM-as-judge 评测集。
