<!-- Agent 对话组件（components/AgentBox.vue）
  职责：v4 规划页 Agent 卡（I05）：气泡对话 + 模式徽标（规则引擎/DSH/自定义模型等）+ 可展开 trace 时间线 +
  「应用该方案」二次确认。消息存 uiState.agentChat，切页保留；输入 1–500 字计数，单飞发送，
  失败在对话内显示错误气泡与重试（不重复插用户气泡），全程不展示任何 API Key。 -->
<template>
  <view class="agent-box">
    <view class="agent-head">
      <view class="agent-head-title">
        <!-- #ifndef APP-NVUE -->
        <UniIcons type="chat" :size="16" color="#b8f36b" />
        <!-- #endif -->
        <text class="agent-title">Agent 助手</text>
      </view>
      <text class="agent-sub">规则工具编排 · LLM 仅作摘要</text>
    </view>

    <view v-if="chat.messages.length" class="agent-messages">
      <view v-for="item in chat.messages" :key="item.id" class="agent-msg" :class="item.role === 'user' ? 'is-user' : 'is-agent'">
        <view v-if="item.role === 'agent'" class="agent-meta">
          <text class="agent-badge">{{ modeLabel(item.mode) }}</text>
          <text v-if="item.model" class="agent-model">{{ item.model }}</text>
        </view>
        <view v-if="item.pending" class="agent-pending">
          <view class="pending-dot" /><view class="pending-dot" /><view class="pending-dot" />
          <text class="tiny muted">思考中…</text>
        </view>
        <text v-else class="agent-text">{{ item.content }}</text>
        <view v-if="item.trace && item.trace.length" class="agent-trace-wrap">
          <view class="trace-toggle" role="button" tabindex="0" :aria-expanded="expanded[item.id] ? 'true' : 'false'" @click="expanded[item.id] = !expanded[item.id]">
            <text class="tiny muted">{{ expanded[item.id] ? '收起' : '查看' }}工具轨迹（{{ item.trace.length }}）</text>
          </view>
          <view v-if="expanded[item.id]" class="agent-trace">
            <view v-for="(trace, ti) in item.trace" :key="ti" class="trace-row">
              <text class="trace-tool">{{ trace.tool }}</text>
              <text class="trace-summary">{{ trace.summary }}</text>
            </view>
          </view>
        </view>
        <view v-if="item.error && item.retryMessage" class="agent-err-actions">
          <AppButton variant="ghost" size="sm" icon="loop" :loading="busy" loading-text="重试中…" @click="retry(item)">重试</AppButton>
        </view>
        <view v-if="item.plan" class="agent-plan-action">
          <AppButton variant="ghost" size="sm" icon="checkmarkempty" :disabled="busy" @click="applyPlan(item)">应用该方案</AppButton>
        </view>
      </view>
    </view>

    <view class="agent-input-row">
      <textarea
        v-model="chat.draft"
        class="he-textarea agent-textarea"
        aria-label="向 Agent 提问（1–500 字）"
        :maxlength="500"
        placeholder="例如：周末想去嵩山徒步，我是新手，和朋友一起"
        @keydown="onKeydown"
      />
      <view class="agent-submit">
        <text class="tiny muted">{{ chat.draft.trim().length }}/500</text>
        <AppButton variant="primary" size="md" icon="paperplane" :disabled="!canSend" :loading="busy" loading-text="思考中…" @click="send()">问 Agent</AppButton>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, reactive } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import AppButton from '@/components/ui/AppButton.vue';
import { showConfirm, showToast } from '@/components/ui/feedback';
import { agentChat } from '@/api';
import { uiState } from '@/store/ui-state';
import type { AgentChatMessage } from '@/store/ui-state';
import type { AgentResponse, PlanResponse } from '@/types';

const props = defineProps<{ brief?: Record<string, unknown> }>();
const emit = defineEmits<{ (e: 'plan', plan: PlanResponse, messageId: string): void }>();

const chat = uiState.agentChat;
const busy = computed(() => chat.messages.some((m) => m.pending));
const expanded = reactive<Record<string, boolean>>({});
const canSend = computed(() => chat.draft.trim().length >= 1 && chat.draft.trim().length <= 500 && !busy.value);

function modeLabel(mode?: string): string {
  const map: Record<string, string> = {
    'rule-agent': '规则引擎',
    'dsh-sdk': 'DSH · deepseek-flash',
    'custom-openai-sdk': '我的模型',
    'dashscope-sdk': '通义千问',
    'openai-sdk': 'OpenAI 兼容',
  };
  return map[mode || ''] || '规则引擎';
}

function onKeydown(event: KeyboardEvent): void {
  // #ifdef H5
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    if (canSend.value) void send();
  }
  // #endif
}

async function requestReply(message: string, existing?: AgentChatMessage): Promise<void> {
  let target: AgentChatMessage;
  if (existing) {
    target = existing;
    target.pending = true;
    target.error = false;
    target.content = '';
  } else {
    target = { id: `a_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`, role: 'agent', content: '', pending: true, retryMessage: message };
    chat.messages.push(target);
  }
  try {
    const result: AgentResponse = await agentChat(message, props.brief);
    target.pending = false;
    target.content = result.reply || '（无文本回复）';
    target.mode = result.mode;
    target.model = result.model;
    target.trace = result.trace || [];
    if (result.plan) target.plan = result.plan as PlanResponse;
    expanded[target.id] = false;
  } catch (err) {
    target.pending = false;
    target.error = true;
    target.retryMessage = message;
    target.content = err instanceof Error ? err.message : 'Agent 暂时不可用，请稍后重试';
  }
}

async function send(): Promise<void> {
  if (!canSend.value) return;
  const message = chat.draft.trim();
  chat.draft = '';
  chat.messages.push({ id: `u_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`, role: 'user', content: message });
  await requestReply(message);
}

async function retry(item: AgentChatMessage): Promise<void> {
  if (busy.value || !item.retryMessage) return;
  await requestReply(item.retryMessage, item);
}

async function applyPlan(item: AgentChatMessage): Promise<void> {
  if (!item.plan) return;
  const ok = await showConfirm({
    title: '应用该方案',
    msg: '将用 Agent 返回的方案替换当前结果，检查单勾选会重置。确定应用吗？',
    confirmButtonText: '应用方案',
  });
  if (!ok) return;
  emit('plan', item.plan, item.id);
  showToast('已应用 Agent 方案', 'success');
}
</script>

<style scoped>
.agent-box { display: flex; flex-direction: column; gap: 10px; }
.agent-head { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.agent-title { font-size: var(--he-fs-16); font-weight: 700; color: var(--he-color-text); }
.agent-sub { font-size: var(--he-fs-11); color: var(--he-color-muted); }
.agent-messages { display: flex; flex-direction: column; gap: 8px; max-height: 360px; overflow-y: auto; }
.agent-msg { display: flex; flex-direction: column; gap: 4px; padding: 10px 12px; border-radius: 12px; border: 1px solid var(--he-color-border); max-width: 100%; min-width: 0; }
.agent-msg.is-user { background: rgba(var(--he-color-info-rgb), 0.07); border-color: rgba(var(--he-color-info-rgb), 0.28); align-self: flex-end; }
.agent-msg.is-agent { background: rgba(var(--he-color-accent-rgb), 0.05); border-color: rgba(var(--he-color-accent-rgb), 0.22); align-self: flex-start; }
.agent-meta { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.agent-badge { font-size: var(--he-fs-11); color: var(--he-color-accent); border: 1px solid rgba(var(--he-color-accent-rgb), 0.36); background: rgba(var(--he-color-accent-rgb), 0.08); border-radius: 999px; padding: 1px 8px; }
.agent-model { font-size: var(--he-fs-11); color: var(--he-color-muted); font-family: var(--he-font-mono); }
.agent-text { font-size: var(--he-fs-13); line-height: var(--he-leading-zh); color: var(--he-color-text); white-space: pre-wrap; word-break: break-word; }
.agent-pending { display: flex; align-items: center; gap: 4px; min-height: 20px; }
.pending-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--he-color-accent); opacity: 0.35; animation: pendingPulse 1.2s ease-in-out infinite; }
.pending-dot:nth-child(2) { animation-delay: 0.15s; }
.pending-dot:nth-child(3) { animation-delay: 0.3s; }
@keyframes pendingPulse { 0%, 100% { opacity: 0.25; } 50% { opacity: 0.95; } }
.agent-trace-wrap { margin-top: 2px; }
.trace-toggle { min-height: 28px; display: flex; align-items: center; }
.agent-trace { display: flex; flex-direction: column; gap: 3px; border-top: 1px dashed rgba(255, 255, 255, 0.1); padding-top: 5px; }
.trace-row { display: flex; gap: 6px; align-items: baseline; flex-wrap: wrap; }
.trace-tool { font-family: var(--he-font-mono); font-size: var(--he-fs-11); color: var(--he-color-info); }
.trace-summary { font-size: var(--he-fs-11); color: var(--he-color-muted); line-height: 1.5; flex: 1 1 140px; }
.agent-err-actions, .agent-plan-action { display: flex; margin-top: 2px; }
.agent-input-row { display: flex; flex-direction: column; gap: 6px; }
.agent-textarea { min-height: 64px !important; }
.agent-submit { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.field-error { font-size: var(--he-fs-12); color: var(--he-color-danger); }
.agent-head-title { display: flex; align-items: center; gap: 6px; }
</style>
