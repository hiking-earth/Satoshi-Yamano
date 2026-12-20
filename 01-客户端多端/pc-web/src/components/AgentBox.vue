<!-- Agent 对话组件（components/AgentBox.vue）
  职责：把用户自然语言发给 FastAPI 的 /api/agent/chat，展示 Agent 回复与工具执行轨迹；
  当 Agent 返回规划草稿时向父页面抛出 plan 事件，复用同一套规则引擎结果。 -->
<template>
  <view class="he-card">
    <view class="section-title">Agent 助手 · 可解释工具编排</view>
    <text class="small muted">
      由规则 Agent 调度「需求解析 / 路线检索 / 规划 / 天气 / 装备 / 足垫」工具，再由 DeepSeek Harness（DSH）Python SDK 做自然语言摘要；可在「账号与多端」页配置自己的 OpenAI 兼容模型（Base URL / API Key / 模型名），调用失败自动回退规则结论。
    </text>

    <view v-if="messages.length" class="agent-messages">
      <view v-for="(item, index) in messages" :key="index" class="agent-msg" :class="item.role">
        <text class="tiny muted">{{ item.role === 'user' ? '我' : `Agent（${item.mode || 'rule-agent'}）` }}</text>
        <text class="agent-text">{{ item.text }}</text>
        <view v-if="item.trace && item.trace.length" class="agent-trace">
          <text v-for="trace in item.trace" :key="trace.tool" class="tiny muted">· {{ trace.tool }}：{{ trace.summary }}</text>
        </view>
      </view>
    </view>

    <view v-if="error" class="notice danger" style="margin-top: 8px">{{ error }}</view>

    <view class="row" style="margin-top: 10px; align-items: flex-end">
      <textarea
        v-model="message"
        class="he-textarea"
        style="flex: 1; min-width: 220px"
        maxlength="500"
        placeholder="例如：周末想去嵩山徒步，我是新手，和朋友一起；或问“足垫平衡指数怎么看”“查一下武功山天气”"
      />
      <button class="he-btn" :disabled="busy || !message.trim()" @click="send">{{ busy ? '思考中…' : '问 Agent' }}</button>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { agentChat } from '@/api';
import type { AgentTraceItem, PlanResponse } from '@/types';

interface ChatItem { role: 'user' | 'assistant'; text: string; mode?: string; trace?: AgentTraceItem[] }

const props = defineProps<{ brief?: Record<string, unknown> }>();
const emit = defineEmits<{ (event: 'plan', plan: PlanResponse): void }>();

const message = ref('');
const busy = ref(false);
const error = ref('');
const messages = ref<ChatItem[]>([]);

async function send() {
  const text = message.value.trim();
  if (!text || busy.value) return;
  messages.value.push({ role: 'user', text });
  message.value = '';
  busy.value = true;
  error.value = '';
  try {
    const result = await agentChat(text, props.brief);
    messages.value.push({ role: 'assistant', text: result.reply, mode: result.mode, trace: result.trace });
    if (result.plan) emit('plan', result.plan as PlanResponse);
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Agent 请求失败';
  } finally {
    busy.value = false;
  }
}
</script>

<style scoped>
.agent-messages { display: flex; flex-direction: column; gap: 8px; margin-top: 10px; }
.agent-msg { padding: 9px 11px; border-radius: 12px; display: flex; flex-direction: column; gap: 4px; border: 1px solid #29323a; }
.agent-msg.user { background: rgba(101, 199, 255, 0.07); border-color: rgba(101, 199, 255, 0.25); }
.agent-msg.assistant { background: rgba(184, 243, 107, 0.05); border-color: rgba(184, 243, 107, 0.22); }
.agent-text { font-size: 13px; line-height: 1.65; color: #e6efe6; white-space: pre-wrap; }
.agent-trace { display: flex; flex-direction: column; gap: 2px; margin-top: 2px; padding-top: 4px; border-top: 1px dashed rgba(255, 255, 255, 0.08); }
</style>
