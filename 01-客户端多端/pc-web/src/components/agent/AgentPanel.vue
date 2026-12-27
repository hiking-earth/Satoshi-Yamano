<!-- Agent 对话面板（components/agent/AgentPanel.vue）
  职责：地球页「山野搭子 · AI 路线助手」：模式胶囊（规则引擎 / DSH / 自定义模型）、新对话与历史恢复、
  消息流（文本 / route-card / gear-card / plan-card / follow-up / gear-scan 卡片、三点打字气泡、失败重试）、
  输入行 [相机 AgentCamera] [输入框 ≤500 字] [麦克风 VoiceInput] [发送]。
  行为：POST /api/agent/chat；响应 recommendations 路线 → 通知父级地图打点与选中第一条；装备推荐可一键想买/忽略；
  对话历史读取 GET /api/agent/messages、新对话 DELETE /api/agent/messages；本地缓存最近 50 条。
  红线：Agent 结论来自规则引擎/后端摘要，本组件不改写安全提示；不展示任何模型密钥；识别结果需确认后入库。 -->
<template>
  <view class="agent-panel">
    <scroll-view scroll-y class="agent-scroll" :scroll-into-view="scrollTarget" :show-scrollbar="false">
      <view v-if="!messages.length" class="agent-empty">
        <text class="agent-empty-title">想去哪、走多久、带什么，直接问我</text>
        <view class="agent-prompts" :class="{compact:!expanded}">
          <view v-for="prompt in quickPrompts" :key="prompt" class="agent-prompt" role="button" tabindex="0" @click="usePrompt(prompt)" @keydown.enter.prevent="usePrompt(prompt)">{{ prompt }}</view>
          <button v-if="!expanded" class="examples" @click="emit('edit')">更多示例 ↓</button>
        </view>

      </view>

      <view v-for="msg in messages" :key="msg.id" :id="'msg-' + msg.id" class="agent-msg" :class="msg.role === 'user' ? 'is-user' : 'is-agent'">
        <view v-if="msg.role !== 'user'" class="agent-meta">
          <text class="agent-badge">{{ labelOfMode(msg.mode) }}</text>
          <text v-if="msg.model" class="agent-model">{{ msg.model }}</text>
        </view>

        <view v-if="msg.pending" class="agent-typing" aria-label="正在思考">
          <view class="typing-dot" /><view class="typing-dot" /><view class="typing-dot" /><text class="tiny muted">思考中…</text>
        </view>
        <view v-else-if="msg.scan" class="agent-card-wrap">
          <GearScanCard :card="msg.scan" />
        </view>
        <template v-else>
          <text v-if="msg.content" class="agent-text" selectable="true">{{ msg.content }}</text>
          <view v-if="msg.error && msg.retryMessage" class="agent-retry">
            <AppButton variant="ghost" size="sm" icon="refresh" :loading="busy" loading-text="重试中…" @click="retry(msg)">重试</AppButton>
          </view>

          <!-- 路线推荐卡 -->
          <view v-for="item in msg.routes || []" :key="'r-' + item.routeId" class="rec-card route">
            <view class="rec-head">
              <text class="rec-title">{{ item.name }}</text>
              <text class="rec-score">{{ item.score }} 分</text>
            </view>
            <text class="rec-meta">{{ [item.region, item.distanceKm ? item.distanceKm + ' km' : '', item.ascentM ? '爬升 ' + item.ascentM + ' m' : '', item.durationHours ? item.durationHours + ' h' : ''].filter(Boolean).join(' · ') }}</text>
            <text class="rec-reason">{{ item.reason }}</text>
            <text class="rec-source">{{ item.sourceLabel ? '来源：' + item.sourceLabel + ' · ' : '' }}{{ item.updatedAt ? '更新 ' + item.updatedAt : '示例路线' }} · 开放/天气请向官方复核</text>
            <text v-if="!item.inLibrary" class="rec-warn">示例库暂无此路线，无法在地球上打点</text>
            <text v-if="item.saved" class="rec-saved">已收录到我的路线 · 可在路线页「我的路线」查看</text>
            <view class="rec-actions">
              <AppButton variant="ghost" size="sm" icon="map-pin" @click="openRoute(item.routeId)">查看详情</AppButton>
              <AppButton v-if="item.inLibrary && item.lat !== null && item.lon !== null" variant="ghost" size="sm" icon="location" @click="emit('locate', item)">在地球上查看</AppButton>
              <AppButton v-if="item.saved" variant="ghost" size="sm" icon="list" @click="goMyRoutes">去我的路线</AppButton>
              <AppButton v-else-if="item.inLibrary" variant="primary" size="sm" icon="star" :loading="savingId === 'route:' + item.routeId" @click="saveRoute(item)">收录到我的路线</AppButton>
            </view>
          </view>

          <!-- 装备推荐卡 -->
          <view v-for="(item, gi) in msg.gear || []" :key="'g-' + (item.id || item.name) + gi" class="rec-card gear">
            <view class="rec-head">
              <text class="rec-title">{{ item.name }}</text>
              <text class="rec-badge" :class="item.sourceType">{{ gearSourceLabel(item.sourceType) }}</text>
            </view>
            <text class="rec-meta">{{ item.category }}{{ item.priceRange && item.priceRange.length >= 2 ? ' · 参考价 ¥' + item.priceRange[0] + '–' + item.priceRange[1] : ' · 参考价未核实' }}</text>
            <text class="rec-reason">{{ item.reason }}</text>
            <text v-if="item.retrievedAt" class="rec-source">抓取/收录：{{ item.retrievedAt }}{{ item.sourceTitle ? ' · ' + item.sourceTitle : '' }}</text>
            <text class="rec-warn">{{ item.uncertainty || '信息来自推荐来源，价格与库存请以商家页面为准。' }}</text>
            <text v-if="item.sourceUrl" class="rec-link" role="link" tabindex="0" @click="openExternal(item.sourceUrl)" @keydown.enter.prevent="openExternal(item.sourceUrl)">来源链接（外部页面，注意离开本站）</text>
            <text v-if="item.saved" class="rec-saved">已收录到推荐装备 · 可在装备页「推荐装备」查看</text>
            <view class="rec-actions">
              <AppButton variant="primary" size="sm" icon="plus" :loading="savingId === 'join:' + (item.id || item.name)" :disabled="gearJoined[gearKey(item)]" @click="joinGear(item)">{{ gearJoined[gearKey(item)] ? '已加入我的装备' : '加入我的装备' }}</AppButton>
              <AppButton variant="ghost" size="sm" icon="star" :loading="savingId === 'gear:' + (item.id || item.name)" @click="wantGear(item, msg)">{{ gearStatus(item.id) === 'wishlist' ? '已想买' : '想买' }}</AppButton>
              <AppButton variant="ghost" size="sm" icon="close" :loading="savingId === 'ignore:' + (item.id || item.name)" @click="ignoreGear(item, msg)">忽略</AppButton>
            </view>
          </view>

          <!-- 规划方案 mini 卡 -->
          <view v-if="msg.plan?.catalogMatches?.length && !msg.plan.options.length" class="plan-card">
            <AppButton v-for="row in msg.plan.catalogMatches" :key="row.id" size="sm" variant="ghost" @click="openRoute(row.id)">{{ row.name.slice(0,13) }} · {{ row.id.startsWith('ext-') ? row.id.slice(4).toUpperCase() : '资料' }} ›</AppButton>
          </view>
          <view v-if="msg.plan?.options?.length" class="plan-card">
            <text class="rec-title">已生成 {{ msg.plan.options.length }} 套方案</text>
            <view v-for="opt in msg.plan.options.slice(0, 3)" :key="opt.roleKey" class="plan-row">
              <text class="plan-role">{{ opt.role }}</text>
              <text class="plan-name">{{ opt.route.name }}</text>
              <text class="plan-score">{{ opt.score }}</text>
            </view>
            <view class="rec-actions">
              <AppButton variant="primary" size="sm" icon="paperplane" @click="goPlanWith(msg.plan)">查看完整方案</AppButton>
            </view>
          </view>

          <!-- 追问 chips -->
          <view v-if="msg.followUps?.length" class="follow-ups">
            <view v-for="chip in msg.followUps" :key="chip" class="follow-chip" role="button" tabindex="0" @click="usePrompt(chip)" @keydown.enter.prevent="usePrompt(chip)">{{ chip }}</view>
          </view>
        </template>
      </view>
    </scroll-view>

    <!-- 输入行：[相机] [输入框] [麦克风] [发送] -->
    <view class="agent-input-row">
      <button v-if="selection" class="route-binding" aria-label="解除指定资料" @click="selection=undefined">指定资料 {{selection.id.startsWith('ext-') ? selection.id.slice(4).toUpperCase() : selection.region}} {{selection.title}} ×</button>
      <text v-if="!messages.length" class="agent-empty-note">仅供行前参考，请向官方复核开放、预约与天气。平台不提供导航或救援。</text>
      <view class="agent-row-line">
        <AgentCamera :disabled="busy" @scanned="onScanned" @saved="onScanSaved" />
        <textarea auto-height @focus="emit('edit')"
          v-model="draft"
          class="agent-input"
          maxlength="500"
          aria-label="向山野搭子提问（1–500 字）"
          :placeholder="voicePlaceholder"
          :show-confirm-bar="false"
        />
        <VoiceInput :disabled="busy" :max-chars="500" @text="onVoiceText" />
        <view
          class="agent-send"
          :class="{ ready: canSend }"
          role="button"
          tabindex="0"
          :aria-disabled="!canSend"
          aria-label="发送"
          @click="send()"
          @keydown.enter.prevent="send()"
          @keydown.space.prevent="send()"
        >
          <UniIcons v-if="!pending" type="paperplane" size="18" color="currentColor" />
          <view v-else class="send-spinner" />
        </view>
      </view>
      <view class="agent-foot">
        <text class="tiny muted">{{ draft.trim().length }}/500</text>
        <text class="tiny muted" :title="modeTitle">{{ modeLabel }} · 语音转写后可编辑</text>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AgentCamera from './AgentCamera.vue';
import VoiceInput from './VoiceInput.vue';
import GearScanCard from './GearScanCard.vue';
import { showToast } from '@/components/ui/feedback';
import {
  agentChat, clearAgentMessages, createGear, createGearRecommendation, createMyRoute, listAgentMessages, updateGearRecommendationStatus,
} from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import type {
  AgentMapFocus, AgentMessageRecord, AgentRecommendationGear, AgentRecommendationRoute, AgentRecommendations,
  GearScanResult, PlanResponse,
} from '@/types';

const props = withDefaults(defineProps<{ expanded?: boolean; agentInfo?: Record<string, unknown>; initialDraft?: string }>(), { agentInfo: () => ({}), initialDraft: '' });
const emit = defineEmits<{
  (e: 'edit'): void;
  (e:'unavailable'):void
  (e: 'plan', plan:PlanResponse):void;
  (e: 'locate', route: AgentRecommendationRoute): void;
  (e: 'results', payload: { routes: AgentRecommendationRoute[]; mapFocus?: AgentMapFocus | null }): void;
}>();

interface ScanCardData {
  scanId: string; items: GearScanResult['items']; sceneNote: string; uncertain: string[];
  savedCount?: number; saved?: boolean; failed?: boolean;
}
interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  mode?: string;
  model?: string;
  pending?: boolean;
  error?: boolean;
  retryMessage?: string;
  retryRouteId?: string;
  routes?: AgentRecommendationRoute[];
  gear?: AgentRecommendationGear[];
  plan?: PlanResponse;
  followUps?: string[];
  scan?: ScanCardData;
  createdAt?: string;
}

const CACHE_KEY = 'syzt_agent_chat_v04';
const draft = ref('');
// 仅绑定本次明确选中的资料。删除标题或清空输入后，下一次提问按普通检索处理。
const selection=ref<{id:string;title:string;region?:string;prompt:string}>()
watch(draft,text=>{
  if(selection.value && !text.includes(selection.value.title)) selection.value=undefined
},{flush:'sync'})
const messages = ref<ChatMessage[]>([]);
const savingId = ref('');
const gearJoined = ref<Record<string, boolean>>({});
const LEDGER_MAP: Record<string, string> = { 背包: '背负', 安全: '急救', 护具: '其他', 配件: '其他', 饮水: '其他', 消耗品: '其他', 推荐: '其他' };
const LEDGER_CATS = ['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他'];
function gearKey(item: { id?: string; name: string }): string { return item.id || item.name; }
function ledgerCategoryOf(item: { category?: string; ledgerCategory?: string }): string {
  if (item.ledgerCategory && LEDGER_CATS.includes(item.ledgerCategory)) return item.ledgerCategory;
  const cat = item.category || '';
  if (LEDGER_CATS.includes(cat)) return cat;
  return LEDGER_MAP[cat] || '其他';
}
const loadingHistory = ref(false);
const scrollTarget = ref('');
const voicePlaceholder = '输入目的地或需求';
// 聊天记录仍接收回复，但用户另选路线后，晚到的消息不能抢占地图。
let mapRevision=0
function cancelMapUpdate(){mapRevision++}
const quickPrompts = [
  '推荐一条周末半日路线',
  '帮我列一份徒步装备清单',
  '路线和装备一起规划',
];
const busy = computed(() => messages.value.some((m) => m.pending));
const pending = computed(() => busy.value);
const canSend = computed(() => draft.value.trim().length >= 1 && draft.value.trim().length <= 500 && !busy.value);

const modeLabel = computed(() => {
  const info = props.agentInfo || {};
  if (info && (info as { available?: boolean }).available) {
    const model = (info as { model?: string }).model || 'deepseek-flash';
    return `DSH · ${model}`;
  }
  return '规则引擎';
});
const modeTitle = computed(() => '模式由后端配置决定：规则引擎兜底，配置 DeepSeek DSH 或账号自定义模型时由模型生成摘要');

function labelOfMode(mode?: string): string {
  const map: Record<string, string> = {
    'rule-agent': '规则引擎',
    'dsh-sdk': 'DSH · 摘要',
    'custom-openai-sdk': '我的模型',
    'dashscope-sdk': '通义千问',
    'openai-sdk': 'OpenAI 兼容',
  };
  return map[mode || ''] || '规则引擎';
}
function gearSourceLabel(source?: string): string {
  if (source === 'ai') return 'AI 联网检索 · 请以商家页面为准';
  if (source === 'forum') return '论坛收录';
  return '内置装备库';
}
function gearStatus(id?: string): string {
  const found = gearStatusMap.value[id || ''];
  return found || 'active';
}
const gearStatusMap = ref<Record<string, string>>({});

function newId(prefix: string): string {
  return `${prefix}_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`;
}
function scrollToBottom(): void {
  nextTick(() => {
    const last = messages.value[messages.value.length - 1];
    if (!last) return;
    // scroll-into-view 只有值变化才滚动：先清空再在下一 tick 设置目标，保证流式完成后仍滚到底部
    scrollTarget.value = '';
    nextTick(() => { scrollTarget.value = 'msg-' + last.id; });
  });
}
function cacheLocal(): void {
  try {
    uni.setStorageSync(CACHE_KEY, JSON.stringify(messages.value.filter((m) => !m.pending).slice(-50)));
  } catch { /* 存储满时忽略 */ }
}
function loadLocalCache(): void {
  try {
    const raw = String(uni.getStorageSync(CACHE_KEY) || '');
    if (!raw) return;
    const parsed = JSON.parse(raw) as ChatMessage[];
    if (Array.isArray(parsed) && parsed.length) messages.value = parsed;
  } catch { /* 缓存损坏忽略 */ }
}

function mapHistoryRecord(record: AgentMessageRecord): ChatMessage | null {
  const cards = (record.cards || {}) as { routes?: AgentRecommendationRoute[]; gear?: AgentRecommendationGear[]; plan?: PlanResponse; scan?: ScanCardData };
  const msg: ChatMessage = {
    id: record.id,
    role: record.role === 'user' ? 'user' : 'assistant',
    content: record.content || '',
    mode: record.mode,
    model: record.model,
    createdAt: record.generatedAt,
    routes: cards.routes || undefined,
    gear: cards.gear || undefined,
    plan: cards.plan || undefined,
  };
  if (cards.scan) msg.scan = cards.scan;
  return msg;
}

async function loadHistory(): Promise<void> {
  loadingHistory.value = true;
  try {
    const data = await listAgentMessages();
    if (data.items?.length) {
      messages.value = data.items.map(mapHistoryRecord).filter(Boolean) as ChatMessage[];
      cacheLocal();
      scrollToBottom();
    }
  } catch {
    // 历史接口失败不影响新对话；本地缓存已在 mounted 时恢复
  } finally {
    loadingHistory.value = false;
  }
}

async function newChat(): Promise<void> {
  if (busy.value) return;
  try {
    await clearAgentMessages();
  } catch {
    // 离线/未登录也可本地清空
  }
  messages.value = [];
  draft.value=''
  selection.value=undefined
  cacheLocal();
  showToast('已开启新对话', 'success');
}

function usePrompt(prompt: string): void {
  if (busy.value) return;
  selection.value=undefined
  draft.value = prompt.slice(0, 500);
  void send();
}

function onVoiceText(text: string): void {
  const current = draft.value;
  const next = (current ? current + text : text).slice(0, 500);
  draft.value = next;
  if ((current ? current.length : 0) + text.length > 500) showToast('达到 500 字上限，已截断', 'warning');
}

function onScanned(scan: GearScanResult): void {
  messages.value.push({
    id: newId('scan'),
    role: 'assistant',
    content: '',
    scan: { scanId: scan.scanId, items: scan.items, sceneNote: scan.sceneNote, uncertain: scan.uncertain },
  });
  cacheLocal();
  scrollToBottom();
}
function onScanSaved(payload: { scanId: string; count: number }): void {
  const target = messages.value.find((m) => m.scan && m.scan.scanId === payload.scanId);
  if (target?.scan) {
    target.scan = { ...target.scan, saved: true, savedCount: payload.count };
  }
  cacheLocal();
}

async function requestReply(message: string, existing?: ChatMessage, routeId?:string): Promise<void> {
  let target: ChatMessage;
  if (existing) {
    target = existing;
    target.pending = true;
    target.error = false;
    target.content = '';
  } else {
    const raw: ChatMessage = { id: newId('a'), role: 'assistant', content: '', pending: true, retryMessage: message, retryRouteId: routeId };
    messages.value.push(raw);
    // 取回数组内的响应式代理再修改，确保 pending/content 变化能触发视图更新（Vue 3 直接改原始对象不触发）
    target = messages.value[messages.value.length - 1];
  }
  scrollToBottom();
  try {
    const revision=mapRevision
    const result = await agentChat(message,undefined,routeId);
    target.pending = false;
    target.content = result.reply || '（无文本回复）';
    target.mode = result.mode;
    target.model = result.model;
    const routes = result.recommendations?.routes || [];
    const gear = result.recommendations?.gear || [];
    target.routes = routes.length ? routes : undefined;
    target.gear = gear.length ? gear : undefined;
    for (const item of gear) if (item.id) gearStatusMap.value[item.id] = 'active';
    target.plan = result.plan
    if(result.plan && !result.plan.options.length && revision===mapRevision) emit('unavailable')
    target.followUps = ['换个时间再推荐', '帮我看看装备'].slice(0, 0);
    cacheLocal();
    scrollToBottom();
    if (routes.length && revision===mapRevision) emit('results', { routes, mapFocus: result.mapFocus || null });
  } catch (error) {
    target.pending = false;
    target.error = true;
    target.retryMessage = message;
    target.content = error instanceof Error ? error.message : 'Agent 暂时不可用，请稍后重试';
    cacheLocal();
    scrollToBottom();
  }
}

async function send(): Promise<void> {
  if (!canSend.value) return;
  const message = draft.value.trim();
  const routeId=selection.value?.id;
  draft.value = '';
  messages.value.push({ id: newId('u'), role: 'user', content: message, createdAt: new Date().toISOString() });
  cacheLocal();
  await requestReply(message,undefined,routeId);
}
async function retry(item: ChatMessage): Promise<void> {
  if (busy.value || !item.retryMessage) return;
  await requestReply(item.retryMessage, item, item.retryRouteId);
}

async function saveRoute(item: AgentRecommendationRoute): Promise<void> {
  if (savingId.value) return;
  savingId.value = 'route:' + item.routeId;
  try {
    const created = await createMyRoute({
      source: 'ai', libraryRouteId: item.routeId, title: item.name, activity: item.activity || '',
      summary: item.reason, distanceKm: item.distanceKm || 0, ascentM: item.ascentM || 0,
      durationHours: item.durationHours || 0, difficulty: item.difficulty || '', score: item.score || 0,
      lat: item.lat, lon: item.lon, plan: {},
    });
    item.saved = true;
    item.savedRouteId = created.item.id;
    showToast('已收录到「我的路线」', 'success');
  } catch (error) {
    showToast(error instanceof Error ? error.message : '收录失败，请稍后重试', 'error');
  } finally {
    savingId.value = '';
  }
}
async function joinGear(item: AgentRecommendationGear): Promise<void> {
  if (savingId.value || gearJoined.value[gearKey(item)]) return;
  savingId.value = 'join:' + gearKey(item);
  try {
    const mid = item.priceRange && item.priceRange.length >= 2 ? Math.round((item.priceRange[0] + item.priceRange[1]) / 2) : 0;
    await createGear({
      name: item.name, category: ledgerCategoryOf(item), purchasePrice: mid,
      notes: `来自${gearSourceLabel(item.sourceType)}；${item.uncertainty || '参考价以商家页面为准'}`.slice(0, 300),
    });
    gearJoined.value[gearKey(item)] = true;
    showToast('已加入「我的装备」，可在装备页查看与编辑', 'success');
  } catch (error) {
    showToast(error instanceof Error ? error.message : '加入失败，请稍后重试', 'error');
  } finally {
    savingId.value = '';
  }
}
function goMyRoutes(): void {
  navigateSafe('/pages/routes/routes?tab=mine');
}

async function wantGear(item: AgentRecommendationGear, msg: ChatMessage): Promise<void> {
  if (savingId.value) return;
  savingId.value = 'gear:' + (item.id || item.name);
  try {
    if (item.id) {
      await updateGearRecommendationStatus(item.id, 'wishlist');
      gearStatusMap.value[item.id] = 'wishlist';
    } else {
      const created = await createGearRecommendation({
        name: item.name, category: item.category, priceRange: item.priceRange || [], reason: item.reason,
        sourceType: item.sourceType || 'ai', sourceUrl: item.sourceUrl || '', sourceTitle: item.sourceTitle || '',
        retrievedAt: item.retrievedAt || '', uncertainty: item.uncertainty || '',
      });
      item.id = created.item.id;
      gearStatusMap.value[item.id] = 'wishlist';
      await updateGearRecommendationStatus(item.id, 'wishlist');
    }
    void msg;
    showToast('已标记为想买，可在「装备 → 推荐装备库」查看', 'success');
  } catch (error) {
    showToast(error instanceof Error ? error.message : '操作失败，请稍后重试', 'error');
  } finally {
    savingId.value = '';
  }
}
async function ignoreGear(item: AgentRecommendationGear, msg: ChatMessage): Promise<void> {
  if (savingId.value) return;
  savingId.value = 'ignore:' + (item.id || item.name);
  try {
    if (item.id) {
      await updateGearRecommendationStatus(item.id, 'ignored');
      gearStatusMap.value[item.id] = 'ignored';
    } else {
      const created = await createGearRecommendation({
        name: item.name, category: item.category, priceRange: item.priceRange || [], reason: item.reason,
        sourceType: item.sourceType || 'ai', sourceUrl: item.sourceUrl || '', sourceTitle: item.sourceTitle || '',
        retrievedAt: item.retrievedAt || '', uncertainty: item.uncertainty || '',
      });
      item.id = created.item.id;
      await updateGearRecommendationStatus(item.id, 'ignored');
      gearStatusMap.value[item.id] = 'ignored';
    }
    const target = messages.value.find((m) => m.id === msg.id);
    if (target?.gear) target.gear = target.gear.filter((g) => g !== item);
    cacheLocal();
    showToast('已忽略该装备推荐', 'success');
  } catch (error) {
    showToast(error instanceof Error ? error.message : '操作失败，请稍后重试', 'error');
  } finally {
    savingId.value = '';
  }
}
function openRoute(routeId: string): void {
  if (!routeId) return;
  navigateSafe(withQuery('/pages/route/detail', { id: routeId }));
}
function goPlanWith(plan: PlanResponse): void {
  emit('plan',plan)
}
function openExternal(url: string): void {
  if (!url || !/^https?:\/\//i.test(url)) return;
  // #ifdef H5
  window.open(url, '_blank', 'noopener,noreferrer');
  // #endif
  // #ifndef H5
  uni.setClipboardData({ data: url, success: () => showToast('来源链接已复制，请在浏览器打开', 'success') });
  // #endif
}

watch(() => props.initialDraft, (value) => {
  // v0.8：从首页/路线卡带入的提示只预填输入框，不自动发送，用户可编辑后再发
  if (value) draft.value = String(value).slice(0, 500);
}, { immediate: true });

onMounted(() => {
  loadLocalCache();
  void loadHistory();
});
function prefill(text:string,id:string|undefined,title:string,region?:string){
  const previous=selection.value
  const extra=previous ? draft.value.replace(previous.prompt,'').trim() : draft.value.trim()
  selection.value=undefined
  draft.value=[text,extra===text?'':extra].filter(Boolean).join('\n').slice(0,500)
  if(id && draft.value.includes(title)) selection.value={id,title,region,prompt:text}
}
defineExpose({cancelMapUpdate,newChat,busy:computed(()=>busy.value || loadingHistory.value),prefill})
</script>

<style scoped>
.agent-panel {
  display: flex; flex-direction: column; height: 100%; min-height: 0;
  background: var(--he-color-panel); border: 2px solid var(--he-color-border);
  border-radius: 28px 28px 0 0; box-shadow: 0 -5px 0 var(--pop-ink);
  color: var(--he-color-text); overflow: hidden;
}
.agent-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 12px 14px 8px; border-bottom: 1px solid var(--he-line); }
.agent-head-main { display: flex; align-items: center; gap: 8px; min-width: 0; flex-wrap: wrap; }
.agent-brand { font-size: 15px; font-weight: 800; color: var(--he-color-text); }
.agent-mode { font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 999px; background: var(--he-color-accent); color: var(--he-color-on-accent); border: 1.5px solid var(--he-color-border); white-space: nowrap; }
.agent-head-actions { display: flex; align-items: center; gap: 4px; }
.agent-scroll { flex: 1; min-height: 0; padding: 10px 12px; box-sizing: border-box; }
/* 欢迎空态：在聊天区内垂直居中分布，避免内容只占顶部、底部留大片空白 */
.agent-empty { display: flex; flex-direction: column; justify-content: center; gap: 10px; padding: 12px 4px; min-height: 100%; box-sizing: border-box; }
.agent-empty-title { font-size: 14px; font-weight: 700; color: var(--he-color-text); }
.agent-prompts { display: flex; flex-direction: column; gap: 8px; }
.agent-prompt {
  display: flex; align-items: center; min-height: 44px; padding: 10px 12px; border-radius: 16px; border: 1.5px solid var(--he-color-border);
  background: var(--he-color-surface); color: var(--he-color-text); font-size: 13px; font-weight: 600;
  box-shadow: 2px 2px 0 var(--pop-ink); cursor: pointer; text-align: left; box-sizing: border-box;
}
.agent-prompt:active { transform: translate(1px, 1px); box-shadow: 1px 1px 0 var(--pop-ink); }
.route-binding{margin:0;align-self:flex-start;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12px;line-height:28px;background:var(--he-color-caution);color:var(--he-color-on-caution);border-radius:14px;padding:0 10px}
.agent-empty-note { font-size: 11px; font-weight: 500; color: var(--he-color-muted); line-height: 1.6; text-wrap: pretty; }
.agent-msg { display: flex; flex-direction: column; gap: 6px; margin-bottom: 12px; max-width: 100%; }
.agent-msg.is-user { align-items: flex-end; }
.agent-msg.is-user .agent-text {
  background: var(--he-color-accent); color: var(--he-color-on-accent); border: 2px solid var(--he-color-border);
  border-radius: 18px 18px 6px 18px; padding: 8px 12px; max-width: 86%; font-weight: 700;
  box-shadow: 2px 2px 0 var(--pop-ink);
}
.agent-msg.is-agent .agent-text {
  background: transparent; color: var(--he-color-text); font-size: 13.5px; line-height: 1.75; white-space: pre-wrap; overflow-wrap: anywhere;
}
.agent-meta { display: flex; align-items: center; gap: 6px; }
.agent-badge { font-size: 11px; font-weight: 600; color: var(--he-color-muted); border: 1.5px solid var(--he-color-border); border-radius: 999px; padding: 1px 8px; background: var(--he-color-surface); }
.agent-model { font-size: 11px; color: var(--he-color-muted); font-family: var(--he-font-mono); }
.agent-typing { display: flex; align-items: center; gap: 5px; padding: 6px 0; }
.typing-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--he-color-caution); animation: typing 1s ease-in-out infinite; }
.typing-dot:nth-child(2) { animation-delay: 0.15s; }
.typing-dot:nth-child(3) { animation-delay: 0.3s; }
.agent-retry { display: flex; gap: 6px; }
.agent-card-wrap { display: flex; flex-direction: column; gap: 8px; }
.rec-card {
  display: flex; flex-direction: column; gap: 4px; padding: 10px 12px; border-radius: 18px;
  background: var(--he-color-surface); border: 2px solid var(--he-color-border); box-shadow: 2px 2px 0 var(--pop-ink);
}
.rec-head { display: flex; align-items: center; justify-content: space-between; gap: 6px; }
.rec-title { font-size: 13.5px; font-weight: 700; color: var(--he-color-text); overflow-wrap: anywhere; }
.rec-score { font-size: 13px; font-weight: 700; color: var(--he-color-on-accent); background: var(--he-color-accent); border: 1.5px solid var(--he-color-border); border-radius: 999px; padding: 1px 8px; white-space: nowrap; }
.rec-meta { font-size: 12px; font-weight: 700; color: var(--he-color-text); opacity: 0.85; }
.rec-reason { font-size: 12px; color: var(--he-color-muted); line-height: 1.6; }
.rec-source { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.5; }
.rec-warn { font-size: 11.5px; font-weight: 500; color: var(--he-color-caution); line-height: 1.5; }
.rec-saved { font-size: 11.5px; color: var(--he-color-success, var(--he-color-info)); font-weight: 600; line-height: 1.5; }
.rec-link { font-size: 12px; font-weight: 600; color: var(--he-link); text-decoration: underline; cursor: pointer; min-height: 44px; display: inline-flex; align-items: center; }
.rec-badge { font-size: 11px; font-weight: 600; padding: 1px 7px; border-radius: 999px; border: 1.5px solid var(--he-color-border); background: var(--he-color-panel); color: var(--he-color-text); white-space: nowrap; max-width: 62%; text-align: right; }
.rec-badge.ai { background: var(--he-color-warning); color: var(--he-color-on-warning); }
.rec-actions { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 4px; }
.plan-card { display: flex; flex-direction: column; gap: 4px; padding: 10px 12px; border-radius: 18px; background: var(--he-color-surface); border: 2px solid var(--he-color-border); }
.plan-row { display: grid; grid-template-columns: 64px 1fr auto; gap: 6px; font-size: 12px; align-items: center; }
.plan-role { font-weight: 800; color: var(--he-color-text); }
.plan-name { color: var(--he-color-muted); overflow-wrap: anywhere; }
.plan-score { font-family: var(--he-font-num); font-weight: 800; color: var(--he-color-text); }
.follow-ups { display: flex; flex-wrap: wrap; gap: 6px; }
.follow-chip { font-size: 12px; font-weight: 600; min-height: 42px; display: inline-flex; align-items: center; padding: 5px 10px; border-radius: 999px; border: 1.5px solid var(--he-color-border); background: var(--he-color-surface); color: var(--he-color-text); cursor: pointer; }
.agent-input-row { padding: 8px 10px 12px; border-top: 1px solid var(--he-line); background: var(--he-color-panel); display: flex; flex-direction: column; gap: 4px; }
.agent-row-line { display: flex; align-items: center; gap: 6px; }
.agent-input {
  flex: 1; min-width: 0; height: 48px; border-radius: 999px; border: 2px solid var(--he-color-border);
  background: var(--he-color-panel); color: var(--he-color-text); padding: 0 14px; font-size: 14px; font-weight: 500; box-sizing: border-box;
}
.agent-input:focus { outline: 2px solid var(--he-color-caution); outline-offset: 1px; }
.agent-send {
  width: 48px; height: 48px; flex: none; border-radius: 50%; display: grid; place-items: center;
  background: var(--he-color-surface); color: var(--he-color-muted); border: 2px solid var(--he-color-border); box-shadow: 2px 2px 0 var(--pop-ink); cursor: pointer;
}
.agent-send.ready { background: var(--he-color-caution); color: var(--he-color-on-caution); }
/* 相机/语音与输入框、发送键同高 46px（触控 ≥44） */
.agent-row-line :deep(.cam-btn), .agent-row-line :deep(.voice-btn) { width: 48px !important; height: 48px !important; }
.agent-send:active { transform: translate(1px, 1px); box-shadow: 1px 1px 0 var(--pop-ink); }
.send-spinner { width: 16px; height: 16px; border-radius: 50%; border: 2.5px solid var(--he-color-border); border-top-color: transparent; animation: spin 0.8s linear infinite; }
.agent-foot { display: flex; justify-content: space-between; gap: 8px; padding: 0 4px; flex-wrap: wrap; }
@keyframes typing { 0%, 100% { opacity: 0.3; transform: translateY(0); } 50% { opacity: 1; transform: translateY(-3px); } }
@keyframes spin { to { transform: rotate(360deg); } }
@media (min-width: 901px) {
  .agent-panel { border-radius: 26px; box-shadow: 5px 5px 0 var(--pop-ink); height: 100%; }
  .agent-scroll { padding: 12px 14px; }
}
@media (max-width: 900px) {
  /* 移动端面板是独立卡片（下方还有悬浮导航），保持四边圆角与投影，避免与地球舞台硬投影粘连成粗黑缝 */
  .agent-panel { border-radius: 24px; border-bottom: 2px solid var(--he-color-border); box-shadow: 4px 4px 0 var(--pop-ink); }
  .agent-head { padding: 10px 12px 7px; }
  .agent-scroll { padding: 8px 10px; }
  .agent-empty { gap: 8px; padding: 6px 2px 4px; }
  .agent-empty-title { font-size: 13px; }
  .agent-prompts { gap: 6px; }
  .agent-prompt { padding: 8px 11px; font-size: 12.5px; box-shadow: 1.5px 1.5px 0 var(--pop-ink); }
  .agent-empty-note { font-size: 11px; line-height: 1.5; }
  .agent-empty { min-height: calc(100dvh - 520px); }
  .follow-chip { min-height: 44px; }
}
/* 超窄屏（≤360，如 320×640）：相机与语音移到上方辅助行，输入框与发送键同行，保证文字/光标/计数可见 */
@media (max-width: 360px) {
  .agent-row-line {
    display: grid; grid-template-columns: 48px minmax(0, 1fr) 48px;
    grid-template-areas: "cam . voice" "input input send"; row-gap: 6px; align-items: center;
  }
  .agent-row-line > :deep(.cam-wrap) { grid-area: cam; }
  .agent-row-line > :deep(.voice-wrap) { grid-area: voice; justify-self: end; }
  .agent-row-line > .agent-input { grid-area: input; width: 100%; }
  .agent-row-line > .agent-send { grid-area: send; }
}
@media (prefers-reduced-motion: reduce) {
  .typing-dot, .send-spinner { animation: none !important; }
}

.agent-panel.agent-panel{height:100%;border:0;box-shadow:none;border-radius:0;box-sizing:border-box}
.agent-panel .agent-scroll{height:0;min-height:0}
.agent-panel .agent-empty{min-height:0;gap:12px}
.agent-panel .agent-prompts{display:grid;grid-template-columns:minmax(0,1fr)}
.agent-panel .agent-prompt{padding:13px 14px;line-height:1.45}
.agent-panel .agent-row-line{display:grid;grid-template-columns:48px 1fr 48px 48px;grid-template-areas:"text text text text" "cam . voice send";gap:7px}
.agent-panel .agent-row-line>.agent-input{grid-area:text;box-sizing:border-box;width:100%;height:68px;line-height:21px;padding:12px;border-radius:16px;font-size:14px}
.agent-panel .agent-row-line>:deep(.cam-wrap){grid-area:cam}
.agent-panel .agent-row-line>:deep(.voice-wrap){grid-area:voice}
.agent-panel .agent-send{grid-area:send}
.agent-panel .agent-input-row{position:relative;padding:10px 14px}
.agent-panel .agent-foot{position:absolute;bottom:15px;left:70px;right:124px;gap:0;font-size:11px;pointer-events:none}
@media(max-width:900px){
 .agent-panel .agent-input-row{padding:6px 10px}
 .agent-panel .agent-foot{bottom:18px;left:62px}
 .agent-panel .agent-foot :last-child{display:none}
 .agent-panel .agent-empty{gap:7px;padding:0}
 .agent-panel .agent-prompt{padding:9px 11px}
 .agent-panel .agent-prompts{gap:6px}
 .agent-panel .agent-row-line>.agent-input{height:58px;padding:7px 12px}
}
.agent-panel .agent-empty{min-height:100%;align-items:stretch}
.agent-panel .agent-scroll :deep(.uni-scroll-view-content){min-height:100%}
.agent-panel .agent-prompt{border:1px solid var(--he-line);border-radius:12px;box-shadow:none;min-height:44px;box-sizing:border-box;display:flex;align-items:center;font-size:14px}
.agent-panel .agent-row-line>.agent-input{height:auto;min-height:44px;max-height:112px;overflow:auto;padding:10px;border-width:1px;box-shadow:none}
.agent-panel .agent-empty-note{font-size:12px;line-height:1.5}
.agent-panel .agent-empty-title{font-size:16px;line-height:1.5}
.examples{display:none}
@media(max-width:900px){
 .agent-panel .agent-prompts.compact{grid-template-columns:minmax(0,1fr) auto;align-items:center}
 .agent-panel .agent-input :deep(.uni-textarea-wrapper){min-height:22px!important}
 .agent-panel .agent-input :deep(.uni-textarea-textarea),.agent-panel .agent-input :deep(.uni-textarea-placeholder){min-height:21px!important;line-height:21px!important;padding:0!important;font-size:14px!important}
 .agent-panel .agent-prompts.compact .agent-prompt:not(:first-child),.agent-panel .agent-foot{display:none}
 .agent-panel .examples{display:block;color:var(--he-link);background:transparent;line-height:44px;text-align:left;margin:0;font-size:13px;padding:0 4px}
 .examples:after{border:0}
 .agent-panel .agent-row-line{grid-template-areas:"cam text voice send";grid-template-columns:48px minmax(0,1fr) 48px 48px;gap:4px}
 .agent-panel .agent-empty-title{font-size:14px}
 .agent-panel .agent-scroll{padding:4px 8px}
 .agent-panel .agent-empty{gap:4px}
 .agent-panel .agent-input-row{padding:6px 8px}
}
</style>
