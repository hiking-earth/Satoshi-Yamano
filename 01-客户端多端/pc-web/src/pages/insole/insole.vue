<!-- 足垫数据（pages/insole/insole.vue）
  职责：v4 足垫数据（I08）——顶部常驻非医疗器械/演示特征帧声明（取 meta.insoleDisclaimer）；
  模拟卡（wd-segmented 徒步/越野跑、时长档 300/600/900/1800 秒、seed 输入 + 换一组 + 生成单飞锁宽）；
  历史会话行高 ≥44 选中绿描边；详情 4 指标格 + BI 平衡条（左绿右蓝 ±0.1 阈值刻度）+ 四区压力左右两列条
  （顺序固定 足跟/足弓/前掌/趾区 kPa）+ 后半程步频变化告警 + 提示（全部由后端 metrics 驱动，不在前端改判）。 -->
<template>
  <PageShell active="insole" :version="version">
    <view class="atlas-analysis">
      <view class="atlas-aside">足底压力分析<text>洞察足底受力，优化行走表现</text></view>
      <view class="atlas-banner">足垫数据<text>足底压力分析 · 步频监测 · 徒步支撑评估</text></view>
      <template v-if="currentSession">
        <view class="atlas-pressure">
          <picker :range="sessions.map(s=>formatDate(s.createdAt)+' · '+activityLabel(s.activity))" :value="sessions.indexOf(currentSession)" @change="selectSession(sessions[$event.detail.value].id)">分析会话　{{ formatDate(currentSession.createdAt) }} ▾</picker>
          <view class="atlas-note">分区模拟示意 · 非医疗用途</view>
          <PressureMap :zones="currentSession.metrics.pressureByZone" />
          <view class="atlas-sub">左脚 {{ currentSession.metrics.loadShare.left }}%　｜　右脚 {{ currentSession.metrics.loadShare.right }}%</view>
        </view>
        <view class="atlas-cadence">
          平均步频 · 模拟
          <view class="atlas-number">{{ fmt(currentSession.metrics.avgCadence,1) }} <text>步/分</text></view>
          <view class="atlas-sub">步频趋势</view>
          <AtlasSeries v-if="['walk','run'].includes(currentSession.activity)" :key="currentSession.id" :cadence="currentSession.metrics.cadenceSeries" />
          <view v-else class="atlas-note">该运动不展示步行步频趋势</view>
          后半程变化 {{ fmtSigned(currentSession.metrics.cadenceChangePct,1) }}%
        </view>
      </template>
      <view v-else class="atlas-cadence">{{ loading ? '正在加载会话…' : '暂无会话，请在下方生成模拟会话' }}</view>
    </view>

    <AppNotice tone="warn" :text="disclaimer" />

    <!-- v0.9：5 种运动类型提升为全宽顶部条（桌面全部可见/可换行；移动端横向滑动 + 渐隐 + snap），下方再做参数/结果两栏 -->
    <AppCard class="sport-bar">
      <view class="sport-bar-head">
        <text class="sport-bar-title">活动类型</text>
        <text class="sport-bar-hint">5 种运动 · 横向滑动切换</text>
      </view>
      <view class="sport-scroll" role="tablist" aria-label="活动类型">
        <view class="sport-row">
          <view
            v-for="s in sportOptions" :key="s.key" class="sport-chip" :class="{ on: state.activity === s.key }"
            role="tab" tabindex="0" :aria-selected="state.activity === s.key ? 'true' : 'false'"
            @click="selectSport(s.key)" @keydown.enter.prevent="selectSport(s.key)"
          >{{ s.label }}</view>
        </view>
      </view>
      <text class="sport-note">{{ currentSport.note }}</text>
    </AppCard>

    <view class="insole-layout">
      <view class="insole-left">
        <AppCard>
          <SectionTitle icon="tune" title="模拟参数" size="sm" />
          <view class="field">
            <text class="field-label">模拟时长（秒，30–1800）</text>
            <view class="chip-row">
              <AppChip v-for="sec in durations" :key="sec" :label="`${sec}s`" :selected="state.durationSec === sec" @change="state.durationSec = sec" />
            </view>
          </view>
          <view class="field">
            <text class="field-label">模拟编号（相同编号可重现）</text>
            <view class="seed-row">
              <wd-input v-model="seedText" type="number" aria-label="随机种子（非负整数）" placeholder="如 42" clearable />
              <AppButton variant="ghost" size="md" icon="refresh" @click="randomSeed">换一组</AppButton>
            </view>
            <text v-if="paramError" class="field-error">{{ paramError }}</text>
          </view>
          <view class="gen-actions">
            <AppButton variant="primary" size="lg" block icon="paperplane" :loading="busy" loading-text="生成中…" @click="generate">生成模拟会话</AppButton>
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
                <text class="tiny muted">{{ activityLabel(s.activity) }} · {{ s.metrics.durationSec }}s · {{ s.metrics.steps }} 步</text>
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
                <text class="tiny muted">{{ activityLabel(currentSession.activity) }} · {{ currentSession.metrics.durationSec }} 秒</text>
              </view>
              <AppTag tone="info" label="模拟数据" />
            </view>

            <AppNotice v-if="currentSession.metrics.scenarioNote" tone="info" :text="currentSession.metrics.scenarioNote" />
            <view class="metric-grid">
              <MetricTile icon="navigate" label="步数" :value="currentSession.metrics.steps" unit="步" />
              <MetricTile icon="loop" :label="currentSession.activity === 'ride' ? '平均步频（示意值）' : '平均步频'" :value="fmt(currentSession.metrics.avgCadence, 1)" unit="步/分" />
              <MetricTile icon="calendar" :label="currentSession.activity === 'ride' ? '平均触地（示意值）' : '平均触地时间'" :value="fmt(currentSession.metrics.avgContactMs, 0)" unit="ms" />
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
            <SectionTitle icon="bars" title="足底四区平均压力" size="sm" />

          </AppCard>
          <AppCard>
            <SectionTitle icon="loop" title="左右负荷分布" size="sm" />
            <BalanceBar :left="currentSession.metrics.loadShare.left" :right="currentSession.metrics.loadShare.right" :threshold="0.1" />
            <text class="tiny muted balance-note">告警阈值 |BI| ≥ 0.1；BI=(L−R)/(L+R)，仅呈现趋势，不作诊断。</text>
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
import AtlasSeries from "@/components/ui/AtlasSeries.vue";
import { computed, nextTick, onMounted, ref } from 'vue';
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
import PressureMap from '@/components/ui/PressureMap.vue';
import BalanceBar from '@/components/ui/BalanceBar.vue';
import { getMeta, listInsole, simulateInsole } from '@/api';
import { showToast } from '@/components/ui/feedback';
import { consumeDirty, markDirty } from '@/store/dirty';
import { uiState } from '@/store/ui-state';
import type { InsoleActivity, InsoleSession } from '@/types';

const version = ref('v0.0.3');
const disclaimer = ref('模拟数据：智能足垫为运动辅助与安全提示硬件，不是医疗器械，不用于疾病的诊断、治疗、监护或预防；当前数据为确定性模拟的特征帧，用于产品展示与算法回归，不代表真实硬件实测。');
const sessions = ref<InsoleSession[]>([]);
const loading = ref(true);
const busy = ref(false);
const error = ref('');
const paramError = ref('');
const loadedOnce = ref(false);
const state = uiState.insoleState;
const durations = [300, 600, 900, 1800];
// v0.8：5 种运动横向滑动切换（walk/run 沿用既有模型；ski/climb/ride 为确定性示意模拟，非真实测量）
const sportOptions: Array<{ key: InsoleActivity; label: string; note: string }> = [
  { key: 'walk', label: '徒步 walk', note: '步态场景：步频、触地时间与四区压力按行走特征模拟。' },
  { key: 'run', label: '越野跑 run', note: '步态场景：较高步频与更高冲击峰值，后程步频下降需关注疲劳。' },
  { key: 'ski', label: '滑雪 ski', note: '非步态/低频大步幅场景的示意模拟：冲击峰值偏高、左右略不对称；不代表真实测量。' },
  { key: 'climb', label: '攀岩 climb', note: '极低频近静态受力场景的示意模拟：前掌与趾区压力偏高、左右不对称更明显；不代表真实测量。' },
  { key: 'ride', label: '骑行 ride', note: '非步态场景的示意模拟：步频/触地不适用（以低值示意）、低冲击坐姿受力；不代表真实测量。' },
];
const currentSport = computed(() => sportOptions.find((item) => item.key === state.activity) || sportOptions[0]);
function activityLabel(activity: string): string {
  return sportOptions.find((item) => item.key === activity)?.label.split(' ')[0] || '徒步';
}
function selectSport(next: InsoleActivity): void {
  state.activity = next;
}
const seedText = ref(String(state.seed ?? 42));
const currentId = computed(() => state.selectedId || '');

const currentSession = computed<InsoleSession | null>(() => sessions.value.find((s) => s.id === currentId.value) || sessions.value[0] || null);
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
    // 移动端生成后自动滚动到结果区顶部，避免用户停留在参数卡看不到新结果（不改变数据逻辑）
    // #ifdef H5
    if (typeof window !== 'undefined' && window.innerWidth <= 959) {
      nextTick(() => {
        const el = document.querySelector('.insole-right');
        if (el && typeof (el as HTMLElement).scrollIntoView === 'function') {
          (el as HTMLElement).scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    }
    // #endif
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
    if (meta.insoleDisclaimer) disclaimer.value = '模拟数据：' + meta.insoleDisclaimer;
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
.sport-bar { margin-bottom: 12px; display: flex; flex-direction: column; gap: 8px; }
.sport-bar-head { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.sport-bar-title { font-size: 13px; font-weight: 700; color: var(--he-color-text); }
.sport-bar-hint { font-size: 11px; font-weight: 500; color: var(--he-color-muted); }
.insole-layout { display: grid; grid-template-columns: 320px minmax(0, 1fr); gap: 24px; align-items: start; margin-top: 0; }
.insole-left { position: sticky; top: 88px; display: flex; flex-direction: column; gap: 12px; min-width: 0; }
.insole-right { min-width: 0; }
.field { display: flex; flex-direction: column; gap: 6px; margin-top: 10px; }
.field-label { font-size: 13px; font-weight: 700; color: var(--he-color-text); }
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
.hint-list { display: flex; flex-direction: column; gap: 6px; }
.disclaimer-text { display: block; font-size: var(--he-fs-11); line-height: 1.6; color: var(--he-color-muted); margin-top: 8px; }
@media (min-width: 960px) {
  /* 桌面：5 种运动全宽展示（允许换行，不截断、不依赖横滑） */
  .sport-scroll { overflow-x: visible; }
  .sport-row { flex-wrap: wrap; padding-right: 0; }
  .sport-bar-hint { display: none; }
}
@media (max-width: 1199px) and (min-width: 960px) {
  .insole-layout { grid-template-columns: 300px minmax(0, 1fr); gap: 16px; }
}
@media (max-width: 959px) {
  .insole-layout { grid-template-columns: minmax(0, 1fr); gap: 12px; }
  .insole-left { position: static; }
}
@media (max-width: 767px) {
  .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .secondary-metrics { grid-template-columns: minmax(0, 1fr); }
}
.detail-head { gap:12px; flex-wrap:wrap; }
.secondary-metrics .metric-sub { font-size: 12px; font-weight: 500; color: var(--he-color-body-soft, var(--he-color-muted)); }
.session-row { transition: background-color .2s; }
.session-row.on { background: var(--he-color-soft-accent, var(--he-color-surface)) !important; border-color: var(--he-color-border); }
/* 横向滑动容器：overflow-x auto + snap；左右渐隐由 hscroll 监听（仅在对应方向还有内容时显示） */
.sport-scroll { width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; scroll-snap-type: x proximity; scrollbar-width: none; }
.sport-row { display: flex; flex-wrap: nowrap; gap: 6px; padding: 2px 12px 4px 2px; }
.sport-chip { flex: none; scroll-snap-align: start; min-height: 44px; padding: 0 16px; display: inline-flex; align-items: center; border-radius: 999px; border: 2px solid var(--he-color-border); background: var(--he-color-panel); color: var(--he-color-text); font-size: 13px; font-weight: 600; cursor: pointer; white-space: nowrap; }
.sport-chip.on { background: var(--he-color-accent); color: var(--he-color-on-accent); box-shadow: 1.5px 1.5px 0 var(--pop-ink); font-weight: 700; }
.sport-note { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.55; display: block; margin-top: 2px; text-wrap: pretty; }
</style>
