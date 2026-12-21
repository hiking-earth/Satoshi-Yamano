<!-- 足垫数据（pages/insole/insole.vue）
  职责：v4 足垫数据（I08）——顶部常驻非医疗器械/演示特征帧声明（取 meta.insoleDisclaimer）；
  模拟卡（wd-segmented 徒步/越野跑、时长档 300/600/900/1800 秒、seed 输入 + 换种子 + 生成单飞锁宽）；
  历史会话行高 ≥44 选中绿描边；详情 4 指标格 + BI 平衡条（左绿右蓝 ±0.1 阈值刻度）+ 四区压力左右两列条
  （顺序固定 足跟/足弓/前掌/趾区 kPa）+ 后半程步频变化告警 + 提示（全部由后端 metrics 驱动，不在前端改判）。 -->
<template>
  <PageShell active="insole" :version="version">
    <PageHeader icon="heart" eyebrow="INSOLE TELEMETRY" title="足垫数据 · 特征帧演示" desc="按「鞋垫采集与缓存 — BLE 传输 — 端侧解算」分体式思路，当前先打通 insole-feature-frame-v1 特征帧协议与指标解算，后续接入真实硬件即可复用同一数据管线。" />

    <AppNotice tone="warn" :text="disclaimer" />

    <view class="insole-layout">
      <view class="insole-left">
        <AppCard>
          <SectionTitle icon="tune" title="模拟参数" size="sm" />
          <view class="field">
            <text class="field-label">活动类型</text>
            <view role="group" aria-label="活动类型">
              <wd-segmented
                :value="state.activity === 'run' ? '越野跑 run' : '徒步 walk'"
                :options="['徒步 walk', '越野跑 run']"
                @change="onActivityChange"
              />
            </view>
          </view>
          <view class="field">
            <text class="field-label">模拟时长（秒，30–1800）</text>
            <view class="chip-row">
              <AppChip v-for="sec in durations" :key="sec" :label="`${sec}s`" :selected="state.durationSec === sec" @change="state.durationSec = sec" />
            </view>
          </view>
          <view class="field">
            <text class="field-label">随机种子（非负整数，同 seed 结果可复现）</text>
            <view class="seed-row">
              <wd-input v-model="seedText" type="number" aria-label="随机种子（非负整数）" placeholder="如 42" clearable />
              <AppButton variant="ghost" size="md" icon="refresh" @click="randomSeed">换种子</AppButton>
            </view>
            <text v-if="paramError" class="field-error">{{ paramError }}</text>
          </view>
          <view class="gen-actions">
            <AppButton variant="primary" size="lg" block icon="paperplane" :loading="busy" loading-text="解算中…" @click="generate">生成模拟会话</AppButton>
            <AppNotice v-if="error" tone="danger" :text="error" />
            <AppButton v-if="error" variant="ghost" size="sm" icon="loop" :disabled="busy" @click="generate">重试</AppButton>
          </view>
        </AppCard>

        <AppCard>
          <SectionTitle icon="list" title="历史会话" size="sm" />
          <AppSkeleton v-if="loading" variant="list" :rows="3" :loading="true" />
          <AppEmpty v-else-if="!sessions.length" title="还没有足垫会话" desc="点击上方生成模拟会话，查看指标与提示。" />
          <view v-else class="session-list">
            <view v-for="s in sessions" :key="s.id" class="session-row" :class="{ on: s.id === currentId }" role="button" tabindex="0" :aria-current="s.id === currentId ? 'true' : undefined" :aria-label="s.name" @click="selectSession(s.id)">
              <view class="session-main">
                <text class="session-name">{{ s.name }}</text>
                <text class="tiny muted">{{ s.activity === 'run' ? '越野跑' : '徒步' }} · {{ s.metrics.durationSec }}s · {{ s.metrics.steps }} 步</text>
              </view>
              <text class="session-date">{{ formatDate(s.createdAt) }}</text>
            </view>
          </view>
        </AppCard>
      </view>

      <view class="insole-right">
        <AppSkeleton v-if="loading && !currentSession" variant="detail" :loading="true" />
        <AppEmpty v-else-if="!currentSession" title="选择或生成一条足垫记录" desc="生成模拟会话后，这里会展示步数、步频、左右平衡、四区压力与冲击指标。" />
        <view v-else class="detail-flow">
          <AppCard>
            <view class="detail-head">
              <view class="detail-title-wrap">
                <text class="detail-title">{{ currentSession.name }}</text>
                <text class="tiny muted">{{ currentSession.activity === 'run' ? '越野跑' : '徒步' }} · 特征帧 {{ currentSession.metrics.frames }} 帧 / {{ currentSession.metrics.durationSec }} 秒</text>
              </view>
              <AppTag tone="info" :label="currentSession.metrics.protocol" />
            </view>

            <view class="metric-grid">
              <MetricTile icon="navigate" label="步数" :value="currentSession.metrics.steps" unit="步" />
              <MetricTile icon="loop" label="平均步频" :value="fmt(currentSession.metrics.avgCadence, 1)" unit="步/分" />
              <MetricTile icon="calendar" label="平均触地时间" :value="fmt(currentSession.metrics.avgContactMs, 0)" unit="ms" />
              <MetricTile icon="fire" label="峰值冲击" :value="fmt(currentSession.metrics.peakImpactG, 2)" unit="g" :alert="currentSession.metrics.peakImpactG >= 5.5" />
            </view>

            <view class="secondary-metrics">
              <MetricTile icon="loop" label="左右平衡指数 BI" :value="fmtSigned(currentSession.metrics.balanceIndex, 3)" :alert="Math.abs(currentSession.metrics.balanceIndex) >= 0.1">
                <text class="metric-sub">左 {{ currentSession.metrics.loadShare.left }}% / 右 {{ currentSession.metrics.loadShare.right }}%</text>
              </MetricTile>
              <MetricTile icon="refresh" label="后半程步频变化" :value="fmtSigned(currentSession.metrics.cadenceChangePct, 1)" unit="%" :alert="currentSession.metrics.cadenceChangePct <= -5">
                <text class="metric-sub">告警阈值 ≤ −5%（后程节奏下降）</text>
              </MetricTile>
            </view>
          </AppCard>

          <AppCard>
            <SectionTitle icon="loop" title="左右平衡指数（BI）" size="sm" />
            <BalanceBar :left="currentSession.metrics.loadShare.left" :right="currentSession.metrics.loadShare.right" :threshold="0.1" />
            <text class="tiny muted balance-note">告警阈值 |BI| ≥ 0.1；BI=(L−R)/(L+R)，仅呈现趋势，不作诊断。</text>
          </AppCard>

          <AppCard>
            <SectionTitle icon="bars" title="足底四区平均压力" size="sm" />
            <view class="zone-head">
              <text class="zone-col-title">左足 kPa</text>
              <text class="zone-col-title">右足 kPa</text>
            </view>
            <view v-for="zone in currentSession.metrics.pressureByZone" :key="zone.zone" class="zone-row">
              <view class="zone-col">
                <ProgressBar :value="zone.leftAvg" :max="zoneMax" tone="green" :height="8" :label="zone.label">
                  <template #right><text class="zone-val">{{ fmt(zone.leftAvg, 1) }}</text></template>
                </ProgressBar>
              </view>
              <view class="zone-col">
                <ProgressBar :value="zone.rightAvg" :max="zoneMax" tone="blue" :height="8" label="右足">
                  <template #right><text class="zone-val">{{ fmt(zone.rightAvg, 1) }}</text></template>
                </ProgressBar>
              </view>
            </view>
            <text class="tiny muted">四区顺序固定：[足跟, 足弓, 前掌, 趾区]；单位 kPa，当前为模拟特征帧演示值。</text>
          </AppCard>

          <AppCard>
            <SectionTitle icon="info" title="指标提示与边界" size="sm" />
            <view class="hint-list">
              <AppNotice v-for="(hint, hi) in currentSession.metrics.hints" :key="hi" :tone="hintTone(hint)" :text="hint" />
            </view>
            <text class="disclaimer-text">{{ currentSession.metrics.disclaimer }}</text>
          </AppCard>
        </view>
      </view>
    </view>
    <view style="height: 24px" />
  </PageShell>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import SectionTitle from '@/components/ui/SectionTitle.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppNotice from '@/components/ui/AppNotice.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import MetricTile from '@/components/ui/MetricTile.vue';
import ProgressBar from '@/components/ui/ProgressBar.vue';
import BalanceBar from '@/components/ui/BalanceBar.vue';
import { getMeta, listInsole, simulateInsole } from '@/api';
import { showToast } from '@/components/ui/feedback';
import { consumeDirty, markDirty } from '@/store/dirty';
import { uiState } from '@/store/ui-state';
import type { InsoleSession } from '@/types';

const version = ref('v0.0.3');
const disclaimer = ref('演示特征帧：智能足垫为运动辅助与安全提示硬件，不是医疗器械，不用于疾病的诊断、治疗、监护或预防；当前数据为确定性模拟的特征帧，用于产品展示与算法回归，不代表真实硬件实测。');
const sessions = ref<InsoleSession[]>([]);
const loading = ref(true);
const busy = ref(false);
const error = ref('');
const paramError = ref('');
const loadedOnce = ref(false);
const state = uiState.insoleState;
const durations = [300, 600, 900, 1800];
const seedText = ref(String(state.seed ?? 42));
const currentId = computed(() => state.selectedId || '');

const currentSession = computed<InsoleSession | null>(() => sessions.value.find((s) => s.id === currentId.value) || sessions.value[0] || null);
const zoneMax = computed(() => {
  const zones = currentSession.value?.metrics.pressureByZone || [];
  const max = Math.max(0, ...zones.map((z) => Math.max(z.leftAvg, z.rightAvg)));
  return max > 0 ? Math.ceil(max * 1.2) : 100;
});

function fmt(value: number, digits: number): string {
  return Number.isFinite(Number(value)) ? Number(value).toFixed(digits) : '—';
}
function fmtSigned(value: number, digits: number): string {
  if (!Number.isFinite(Number(value))) return '—';
  const num = Number(value);
  return `${num > 0 ? '+' : ''}${num.toFixed(digits)}`;
}
function formatDate(iso: string): string {
  if (!iso) return '';
  return iso.replace('T', ' ').slice(5, 16);
}
function hintTone(hint: string): 'ok' | 'info' | 'warn' | 'danger' {
  if (/超过|高于|偏低|偏左|偏右|注意|建议|下降|峰值/.test(hint)) return 'warn';
  if (/正常|平稳|平衡|良好/.test(hint)) return 'ok';
  return 'info';
}

function onActivityChange(event: { value: string }): void {
  state.activity = event.value.includes('run') ? 'run' : 'walk';
}
function randomSeed(): void {
  const next = Math.floor(Math.random() * 100000);
  state.seed = next;
  seedText.value = String(next);
  paramError.value = '';
}
function selectSession(id: string): void {
  state.selectedId = id;
}

async function generate(): Promise<void> {
  if (busy.value) return;
  const rawSeed = String(seedText.value ?? '').trim();
  if (rawSeed !== '' && (!/^\d+$/.test(rawSeed) || Number(rawSeed) < 0)) {
    paramError.value = '种子需为不小于 0 的整数';
    return;
  }
  const duration = Math.max(30, Math.min(1800, Math.round(Number(state.durationSec) || 600)));
  if (duration !== state.durationSec) { state.durationSec = duration; showToast('时长已夹取到 30–1800 秒', 'info'); }
  const seed = rawSeed === '' ? undefined : Number(rawSeed);
  state.seed = seed ?? 42;
  paramError.value = '';
  error.value = '';
  busy.value = true;
  try {
    const res = await simulateInsole(state.activity, duration, seed);
    sessions.value.unshift(res.session);
    state.selectedId = res.session.id;
    markDirty('insole');
    showToast('模拟会话已生成', 'success');
  } catch (err) {
    error.value = err instanceof Error ? err.message : '模拟生成失败，请重试';
  } finally {
    busy.value = false;
  }
}

async function load(): Promise<void> {
  loading.value = true;
  try {
    const [meta, res] = await Promise.all([getMeta(), listInsole()]);
    version.value = meta.version;
    if (meta.insoleDisclaimer) disclaimer.value = '演示特征帧：' + meta.insoleDisclaimer;
    sessions.value = res.items || [];
    if (!state.selectedId || !sessions.value.some((s) => s.id === state.selectedId)) {
      state.selectedId = sessions.value[0]?.id || '';
    }
    loadedOnce.value = true;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '足垫数据加载失败';
  } finally {
    loading.value = false;
  }
}

onMounted(() => { void load(); });
onShow(() => {
  if (!loadedOnce.value) void load();
  else if (consumeDirty('insole')) void load();
});
</script>

<style scoped>
.insole-layout { display: grid; grid-template-columns: 360px minmax(0, 1fr); gap: 24px; align-items: start; margin-top: 12px; }
.insole-left { position: sticky; top: 88px; display: flex; flex-direction: column; gap: 12px; min-width: 0; }
.insole-right { min-width: 0; }
.field { display: flex; flex-direction: column; gap: 5px; margin-top: 10px; }
.field-label { font-size: var(--he-fs-12); color: var(--he-color-muted); }
.chip-row { display: flex; flex-wrap: wrap; gap: 6px; }
.seed-row { display: flex; gap: 8px; align-items: center; }
.seed-row :deep(.wd-input) { flex: 1; }
.field-error { font-size: var(--he-fs-12); color: var(--he-color-danger); }
.gen-actions { display: flex; flex-direction: column; gap: 8px; margin-top: 12px; align-items: flex-start; }
.gen-actions :deep(.app-btn-wrap) { width: 100%; }
.session-list { display: flex; flex-direction: column; gap: 6px; margin-top: 4px; max-height: 320px; overflow-y: auto; }
.session-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; min-height: 44px; padding: 7px 10px; border-radius: 12px; border: 1px solid rgba(255, 255, 255, 0.06); background: rgba(255, 255, 255, 0.02); }
.session-row.on { border-color: rgba(var(--he-color-accent-rgb), 0.5); background: rgba(var(--he-color-accent-rgb), 0.06); }
.session-main { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.session-name { font-size: var(--he-fs-13); font-weight: 600; color: var(--he-color-text); }
.session-date { font-family: var(--he-font-mono); font-size: var(--he-fs-11); color: var(--he-color-muted); white-space: nowrap; }
.detail-flow { display: flex; flex-direction: column; gap: 12px; }
.detail-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
.detail-title-wrap { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.detail-title { font-size: var(--he-fs-16); font-weight: 700; color: var(--he-color-text); }
.metric-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
.secondary-metrics { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin-top: 12px; padding-top: 12px; border-top: 1px solid rgba(255, 255, 255, 0.06); }
.metric-sub { display: block; font-size: var(--he-fs-11); color: var(--he-color-muted); line-height: 1.45; margin-top: 2px; }
.balance-note { display: block; margin-top: 6px; }
.zone-head { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 4px; }
.zone-col-title { font-size: var(--he-fs-11); color: var(--he-color-muted); flex: 1; }
.zone-row { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; padding: 5px 0; border-bottom: 1px dashed rgba(255, 255, 255, 0.06); }
.zone-col { min-width: 0; }
.zone-val { font-family: var(--he-font-mono); font-size: var(--he-fs-11); color: var(--he-color-muted); }
.hint-list { display: flex; flex-direction: column; gap: 6px; }
.disclaimer-text { display: block; font-size: var(--he-fs-11); line-height: 1.6; color: var(--he-color-muted); margin-top: 8px; }
@media (max-width: 1199px) and (min-width: 960px) {
  .insole-layout { grid-template-columns: 320px minmax(0, 1fr); gap: 16px; }
}
@media (max-width: 959px) {
  .insole-layout { grid-template-columns: minmax(0, 1fr); gap: 12px; }
  .insole-left { position: static; }
}
@media (max-width: 767px) {
  .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .secondary-metrics { grid-template-columns: minmax(0, 1fr); }
  .zone-row { grid-template-columns: minmax(0, 1fr); gap: 6px; }
  .zone-head { display: none; }
}
</style>
