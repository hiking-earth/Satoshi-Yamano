/**
 * AI 编排适配层（ai.mjs）
 * 职责：为规划结果提供可选的“自然语言解释增强”。未配置 LLM_API_KEY 时完全由规则引擎生成，
 * 配置后仅允许模型对已有规则结论做摘要，不得新增路线、改变安全必需项或绕过规则校验；
 * 调用失败/超时静默回退到规则摘要，保证核心链路离线可用。
 */
export async function enrichPlanWithAI(plan) {
  const apiKey = process.env.LLM_API_KEY;
  if (!apiKey) {
    return { ...plan, ai: { mode: 'rule-engine', enabled: false, note: '未配置 LLM_API_KEY：由可解释规则引擎生成结论（默认离线可用）。' } };
  }
  const baseUrl = (process.env.LLM_BASE_URL || 'https://api.openai.com/v1').replace(/\/$/, '');
  const model = process.env.LLM_MODEL || 'gpt-4o-mini';
  const prompt = [
    '你是山野智途行前规划助手，只能对给定规则引擎结果做中文摘要，不得编造路线、天气或安全结论，不得改变装备必需项与风险提示。',
    `规则引擎结论：${plan.summary?.text || ''}`,
    `可选方案：${(plan.options || []).map((o) => `${o.role}：${o.route.name}（匹配分 ${o.score}）`).join('；')}`,
    '请用不超过 120 字、语气克制地总结建议与不确定项，结尾提醒用户出发前核验官方信息。',
  ].join('\n');
  try {
    const response = await fetch(`${baseUrl}/chat/completions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${apiKey}` },
      signal: AbortSignal.timeout(6000),
      body: JSON.stringify({
        model,
        temperature: 0.2,
        max_tokens: 220,
        messages: [
          { role: 'system', content: '只做规则结论摘要，不提供医疗诊断、不替代官方信息。' },
          { role: 'user', content: prompt },
        ],
      }),
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    const summary = data?.choices?.[0]?.message?.content?.trim();
    if (!summary) throw new Error('empty completion');
    return { ...plan, ai: { mode: 'llm-plus-rules', enabled: true, model, summary, note: 'AI 仅润色表达，安全与必需项由规则引擎校验。' } };
  } catch (error) {
    return { ...plan, ai: { mode: 'rule-engine', enabled: false, note: `LLM 调用失败，已回退规则引擎：${String(error?.message || error).slice(0, 80)}` } };
  }
}
