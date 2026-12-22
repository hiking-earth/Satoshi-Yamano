<!-- 行程与复盘（pages/trips/trips.vue）
  职责：v4 行程与复盘（I09）——PageHeader + 行程卡（标题/路线/日期/角色/状态，展开状态按 id 保留在 uiState）；
  展开显示计划 vs 实际对比表（DataTable，语义色：优于计划=绿、低于计划=黄、显著偏差=橙，配「超出/不足」文字）
  与后端 report 结论/建议/boundary；补充/编辑实际数据走 AppModal（<768 自动 sheet），PUT 单飞，成功用返回 trip
  就地替换并重算报告；删除二次确认（取消 0 DELETE）；空态 CTA 去规划页。 -->
<template>
  <PageShell active="trips" :version="version">
    <PageHeader icon="flag" eyebrow="TRIP REVIEW" title="行程与复盘" desc="保存计划，回来后对比实际里程、爬升和耗时。复盘仅供个人参考。">
      <template #actions>
        <AppButton variant="primary" size="md" icon="paperplane" @click="goPlan">去规划新行程</AppButton>
      </template>
    </PageHeader>

    <AppSkeleton v-if="loading" variant="card" :loading="true" />
    <AppError v-else-if="error && !items.length" :message="error" title="行程加载失败" @retry="load" />
    <AppEmpty v-else-if="!items.length" title="还没有行程" desc="先在规划页生成方案并保存，回来补充实际数据即可生成复盘报告。" cta-text="去规划新行程" @cta="goPlan" />

    <view v-else class="trip-grid">
      <view class="trip-count">已保存 <AnimatedNumber :value="items.length" /> · 已完成 <AnimatedNumber :value="finished" /></view>
      <AppCard v-for="trip in items" :key="trip.id" class="trip-card" :class="{ finished: trip.status==='completed' }" padding="sm">
        <view class="trip-head" role="button" tabindex="0" :aria-expanded="isExpanded(trip.id) ? 'true' : 'false'" @click="toggle(trip.id)">
          <view class="trip-head-main">
            <view class="chip-row">
              <AppTag :tone="roleTone(trip.role)" :label="trip.role || '未标注角色'" />
              <AppTag :tone="trip.status === 'completed' ? 'accent' : 'warn'" :label="trip.status === 'completed' ? '已完成' : '计划中'" />
            </view>
            <text class="trip-title">{{ trip.title }}</text>
            <text class="trip-route">{{ trip.routeName || '未关联路线' }} · {{ trip.date || '日期待定' }}</text>
          </view>
          <text class="expand-arrow" aria-hidden="true">{{ isExpanded(trip.id) ? '收起' : '展开' }}</text>
        </view>

        <view v-if="isExpanded(trip.id)" class="trip-body">
          <view v-if="trip.report" class="report-block">
            <view v-if="bands(trip).length" class="bars">
              <text class="tiny">计划（灰）与实际（绿）· 按项对比</text>
              <view class="band" v-for="pair in bands(trip)" :key="pair.label">
                <text>{{ pair.label }}</text>
                <view class="pair"><view :style="{width:pair.plan+'%'}" /><view :style="{width:pair.actual+'%'}" /></view>
              </view>
            </view>
            <DataTable :columns="columns" :rows="rowsOf(trip)">
              <template #cell="{ row, column, value }">
                <text v-if="column.key === 'diff'" class="diff-text" :class="'tone-' + row.tone">{{ value }}</text>
                <text v-else :class="{ mini: column.key !== 'metric' }">{{ value }}</text>
              </template>
            </DataTable>

            <view class="report-box">
              <text class="report-label">复盘结论</text>
              <text v-for="line in trip.report.lines" :key="line" class="report-line">· {{ line }}</text>
              <text v-if="trip.report.suggestions?.length" class="report-label" style="margin-top: 6px">下一步建议</text>
              <text v-for="s in trip.report.suggestions" :key="s" class="suggest-line">· {{ s }}</text>
              <text class="report-boundary">{{ trip.report.boundary }}</text>
            </view>
          </view>
          <view v-else class="tiny muted">保存计划后尚未生成复盘报告，可先编辑实际数据。</view>

          <view class="trip-actions">
            <AppButton variant="ghost" size="sm" icon="compose" @click.stop="openEdit(trip)">补充 / 编辑实际数据</AppButton>
            <AppButton variant="danger" size="sm" icon="trash" @click.stop="remove(trip)">删除行程</AppButton>
          </view>
        </view>
        <text v-else class="trip-hint">点击展开：计划 vs 实际对比与复盘建议</text>
      </AppCard>
    </view>
    <view v-if="error && items.length" class="inline-error">{{ error }}</view>

    <AppModal
      v-model="formOpen"
      :title="'补充 / 编辑实际数据 · ' + (editing?.title || '')"
      confirm-text="保存并重算复盘"
      :confirm-loading="busy"
      :dirty="formDirty"
      :adaptive="true"
      @confirm="submit"
    >
      <view class="form-grid">
        <view class="field">
          <text class="field-label">实际里程（km）</text>
          <wd-input v-model="form.distanceKm" type="digit" placeholder="00" />
          <text v-if="errors.distanceKm" class="field-error">{{ errors.distanceKm }}</text>
        </view>
        <view class="field">
          <text class="field-label">实际累计爬升（m）</text>
          <wd-input v-model="form.ascentM" type="digit" placeholder="0" />
          <text v-if="errors.ascentM" class="field-error">{{ errors.ascentM }}</text>
        </view>
        <view class="field">
          <text class="field-label">实际耗时（h）</text>
          <wd-input v-model="form.durationHours" type="digit" placeholder="0" />
          <text v-if="errors.durationHours" class="field-error">{{ errors.durationHours }}</text>
        </view>
        <view class="field">
          <text class="field-label">足部舒适度（1–5）</text>
          <wd-input v-model="form.comfort" type="digit" placeholder="如 4" />
          <text v-if="errors.comfort" class="field-error">{{ errors.comfort }}</text>
        </view>
        <view class="field span-2">
          <text class="field-label">天气与路况备注</text>
          <wd-input v-model="form.weatherNote" aria-label="天气与路况备注" placeholder="如：午后阵雨，山脊风大" :maxlength="120" clearable />
        </view>
        <view class="field span-2">
          <text class="field-label">遇到的问题</text>
          <wd-input v-model="form.issue" aria-label="遇到的问题" placeholder="如：鞋底打滑 / 水带不足 / 无" :maxlength="160" clearable />
        </view>
        <view class="field span-2">
          <text class="field-label">本次亮点</text>
          <wd-input v-model="form.highlight" aria-label="本次亮点" placeholder="可选：值得记录的感受或发现" :maxlength="160" clearable />
        </view>
      </view>
      <text v-if="formError" class="field-error">{{ formError }}</text>
    </AppModal>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import AnimatedNumber from '@/components/ui/AnimatedNumber.vue';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppModal from '@/components/ui/AppModal.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import DataTable from '@/components/ui/DataTable.vue';
import { deleteTrip, getMeta, listTrips, updateTrip } from '@/api';
import { showConfirm, showToast } from '@/components/ui/feedback';
import { navigateSafe } from '@/services/nav';
import { consumeDirty, markDirty } from '@/store/dirty';
import { uiState } from '@/store/ui-state';
import type { Trip } from '@/types';

const version = ref('v0.0.3');
const items = ref<Trip[]>([]);
const finished = computed(() => items.value.filter(item => item.status === 'completed').length);
const measures = ['distanceKm','ascentM','durationHours'] as const;
function bands(trip:Trip) {
  return measures.map((key,i) => {
    const planned = trip.plan?.[key], actual = trip.actual?.[key];
    const top = Math.max(Number(planned)||0, Number(actual)||0, 0.01);
    return { label:['里程','爬升','耗时'][i], plan:Number(planned)/top*100, actual:Number(actual)/top*100, ready:planned!=null && actual!=null };
  }).filter(row=>row.ready);
}
const loading = ref(true);
const error = ref('');
const loadedOnce = ref(false);
const expanded = uiState.tripsExpanded;
const formOpen = ref(false);
const editing = ref<Trip | null>(null);
const busy = ref(false);
const formError = ref('');
const errors = reactive<Record<string, string>>({});
const form = reactive({ distanceKm: '', ascentM: '', durationHours: '', comfort: '', weatherNote: '', issue: '', highlight: '' });
const snapshot = ref('');
const formDirty = computed(() => JSON.stringify(form) !== snapshot.value);

const columns = [
  { key: 'metric', label: '指标' },
  { key: 'plan', label: '计划', align: 'right' as const },
  { key: 'actual', label: '实际', align: 'right' as const },
  { key: 'diff', label: '差值', align: 'right' as const },
];

function roleTone(role: string): 'accent' | 'caution' | 'info' {
  return role.includes('挑战') ? 'caution' : role.includes('保底') ? 'info' : 'accent';
}
function isExpanded(id: string): boolean {
  return expanded.includes(id);
}
function toggle(id: string): void {
  const index = expanded.indexOf(id);
  if (index >= 0) expanded.splice(index, 1);
  else expanded.push(id);
}

interface CompareRow { metric: string; plan: string; actual: string; diff: string; tone: 'ok' | 'warn' | 'caution' | 'neutral'; [key: string]: string }

function rowsOf(trip: Trip): CompareRow[] {
  const plan = trip.plan || ({} as Trip['plan']);
  const actual = trip.actual || ({} as Trip['actual']);
  const pDist = Number(plan.distanceKm) || 0;
  const aDist = Number(actual.distanceKm) || 0;
  const pAsc = Number(plan.ascentM) || 0;
  const aAsc = Number(actual.ascentM) || 0;
  const pDur = Number(plan.durationHours) || 0;
  const aDur = Number(actual.durationHours) || 0;
  const diffDist = aDist - pDist;
  const diffAsc = aAsc - pAsc;
  const diffDur = aDur - pDur;
  const distTone = diffDist >= 0 ? 'ok' : diffDist >= -pDist * 0.1 ? 'warn' : 'caution';
  const ascTone = diffAsc >= 0 ? 'ok' : diffAsc >= -pAsc * 0.1 ? 'warn' : 'caution';
  const durTone = diffDur <= 0 ? 'ok' : diffDur <= pDur * 0.25 ? 'warn' : 'caution';
  const sign = (n: number, digits = 1) => `${n > 0 ? '+' : ''}${n.toFixed(digits)}`;
  return [
    { metric: '里程（km）', plan: pDist.toFixed(1), actual: aDist ? aDist.toFixed(1) : '—', diff: diffDist >= 0 ? `${sign(diffDist)} 超出` : `${sign(diffDist)} 不足`, tone: distTone },
    { metric: '累计爬升（m）', plan: String(pAsc), actual: aAsc ? String(aAsc) : '—', diff: diffAsc >= 0 ? `${diffAsc >= 0 ? '+' : ''}${diffAsc} 超出` : `${diffAsc} 不足`, tone: ascTone },
    { metric: '耗时（h）', plan: pDur.toFixed(1), actual: aDur ? aDur.toFixed(1) : '—', diff: diffDur <= 0 ? `${sign(diffDur)} 节省` : `${sign(diffDur)} 超出`, tone: durTone },
    { metric: '舒适度（1–5）', plan: '—', actual: trip.feedback?.comfort ? `${trip.feedback.comfort}/5` : '未填写', diff: '—', tone: 'neutral' },
    { metric: '问题反馈', plan: '—', actual: trip.feedback?.issue || '无', diff: '—', tone: 'neutral' },
  ];
}

function clearErrors(): void {
  Object.keys(errors).forEach((k) => delete errors[k]);
  formError.value = '';
}
function openEdit(trip: Trip): void {
  editing.value = trip;
  const actual = trip.actual || ({} as Trip['actual']);
  Object.assign(form, {
    distanceKm: actual.distanceKm !== undefined && actual.distanceKm !== null ? String(actual.distanceKm) : '',
    ascentM: actual.ascentM !== undefined && actual.ascentM !== null ? String(actual.ascentM) : '',
    durationHours: actual.durationHours !== undefined && actual.durationHours !== null ? String(actual.durationHours) : '',
    comfort: trip.feedback?.comfort ? String(trip.feedback.comfort) : '',
    weatherNote: actual.weatherNote || '',
    issue: trip.feedback?.issue || '',
    highlight: trip.feedback?.highlight || '',
  });
  snapshot.value = JSON.stringify(form);
  clearErrors();
  formOpen.value = true;
}

function validate(): boolean {
  clearErrors();
  let ok = true;
  const checkNum = (key: 'distanceKm' | 'ascentM' | 'durationHours', label: string) => {
    const raw = String(form[key] ?? '').trim();
    if (raw === '') return;
    const n = Number(raw);
    if (!Number.isFinite(n) || n < 0) { errors[key] = `${label}需为不小于 0 的数字`; ok = false; }
  };
  checkNum('distanceKm', '实际里程');
  checkNum('ascentM', '实际累计爬升');
  checkNum('durationHours', '实际耗时');
  const comfortRaw = String(form.comfort || '').trim();
  if (comfortRaw !== '') {
    const c = Number(comfortRaw);
    if (!Number.isInteger(c) || c < 1 || c > 5) { errors.comfort = '舒适度需为 1–5 的整数'; ok = false; }
  }
  return ok;
}

async function submit(): Promise<void> {
  const trip = editing.value;
  if (!trip || busy.value) return;
  if (!validate()) return;
  busy.value = true;
  try {
    const actual: Record<string, unknown> = {
      distanceKm: Number(form.distanceKm) || 0,
      ascentM: Number(form.ascentM) || 0,
      durationHours: Number(form.durationHours) || 0,
      weatherNote: form.weatherNote.trim(),
    };
    const feedback: Record<string, unknown> = {};
    if (String(form.comfort).trim() !== '') feedback.comfort = Number(form.comfort);
    if (form.issue.trim()) feedback.issue = form.issue.trim();
    if (form.highlight.trim()) feedback.highlight = form.highlight.trim();
    const res = await updateTrip(trip.id, { actual, feedback, status: trip.status === 'planned' && (actual.distanceKm || actual.durationHours) ? 'completed' : trip.status });
    const index = items.value.findIndex((t) => t.id === trip.id);
    if (index >= 0) items.value.splice(index, 1, res.trip);
    formOpen.value = false;
    markDirty('trips');
    showToast('已更新复盘报告', 'success');
  } catch (err) {
    formError.value = err instanceof Error ? err.message : '保存实际数据失败，请重试';
  } finally {
    busy.value = false;
  }
}

async function remove(trip: Trip): Promise<void> {
  const ok = await showConfirm({
    title: '删除行程',
    msg: `确定删除「${trip.title}」吗？行程与复盘报告将一并移除，且无法恢复。`,
    confirmButtonText: '删除',
    cancelButtonText: '取消',
  });
  if (!ok) return;
  try {
    await deleteTrip(trip.id);
    items.value = items.value.filter((t) => t.id !== trip.id);
    const idx = expanded.indexOf(trip.id);
    if (idx >= 0) expanded.splice(idx, 1);
    markDirty('trips');
    showToast('行程已删除', 'success');
  } catch (err) {
    error.value = err instanceof Error ? err.message : '删除行程失败';
    showToast(error.value, 'error');
  }
}

function goPlan(): void {
  navigateSafe('/pages/plan/plan');
}

async function load(): Promise<void> {
  loading.value = true;
  error.value = '';
  try {
    const [meta, res] = await Promise.all([getMeta(), listTrips()]);
    version.value = meta.version;
    items.value = res.items || [];
    loadedOnce.value = true;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '行程加载失败';
  } finally {
    loading.value = false;
  }
}

onMounted(() => { void load(); });
onShow(() => {
  if (!loadedOnce.value) void load();
  else if (consumeDirty('trips')) void load();
});
</script>

<style scoped>
.trip-grid { display: grid; grid-template-columns:minmax(0,1fr); gap:16px; align-items:start; }
.trip-card { min-width: 0; }
.trip-head { display: flex; justify-content: space-between; gap: 8px; align-items: flex-start; cursor: pointer; }
.trip-head-main { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.chip-row { display: flex; flex-wrap: wrap; gap: 6px; }
.trip-title { font-size: var(--he-fs-16); font-weight: 700; line-height: var(--he-leading-title); color: var(--he-color-text); word-break: break-word; }
.trip-route { font-size: var(--he-fs-13); color: var(--he-color-muted); }
.expand-arrow { font-size: var(--he-fs-12); color: var(--he-color-info); white-space: nowrap; min-height: 32px; display: flex; align-items: center; }
.trip-hint { display: block; font-size: var(--he-fs-11); color: var(--he-color-muted); margin-top: 8px; }
.trip-body { margin-top: 10px; border-top: 1px solid rgba(255, 255, 255, 0.07); padding-top: 10px; display: flex; flex-direction: column; gap: 10px; }
.report-block { display: flex; flex-direction: column; gap: 8px; }
.diff-text { font-family: var(--he-font-mono); font-variant-numeric: tabular-nums; font-size: var(--he-fs-12); font-weight: 600; }
.diff-text.tone-ok { color: #21623A; }
.diff-text.tone-warn { color: #865012; }
.diff-text.tone-caution { color: #A43817; }
.diff-text.tone-neutral, .mini { color: var(--he-color-muted); }
.report-box { padding: 10px 12px; border-radius: 12px; border: 1px solid rgba(var(--he-color-info-rgb), 0.28); background: rgba(var(--he-color-info-rgb), 0.06); display: flex; flex-direction: column; gap: 3px; }
.report-label { font-size: var(--he-fs-11); font-weight: 700; color: var(--he-color-info); letter-spacing: 0.02em; }
.report-line { font-size: var(--he-fs-13); line-height: var(--he-leading-zh); color: var(--he-color-body-soft); }
.suggest-line { font-size: var(--he-fs-13); line-height: var(--he-leading-zh); color: #21623A; }
.report-boundary { font-size: var(--he-fs-11); line-height: 1.55; color: var(--he-color-muted); margin-top: 4px; }
.trip-actions { display: flex; justify-content: flex-end; gap: 6px; flex-wrap: wrap; }
.inline-error { margin-top: 10px; font-size: var(--he-fs-12); color: var(--he-color-danger); }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.field { display: flex; flex-direction: column; gap: 5px; min-width: 0; }
.field-label { font-size: var(--he-fs-12); color: var(--he-color-muted); }
.span-2 { grid-column: span 2; }
.field-error { font-size: var(--he-fs-12); color: var(--he-color-danger); display: block; margin-top: 2px; }
@media (max-width: 959px) {
  .trip-grid { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 767px) {
  .form-grid { grid-template-columns: minmax(0, 1fr); }
  .span-2 { grid-column: span 1; }
}
.trip-grid { max-width:940px; margin:auto; padding-left:20px; border-left:2px dashed #89A28A; }
.trip-count { font-weight:700; }
.trip-card { position:relative; }
.trip-card::before { content:""; position:absolute; top:24px; left:-30px; width:12px; height:12px; background:#FFD43B; border:2px solid #14261C; border-radius:50%; }
.trip-card.finished::before { background:#91D46A; }
.band { display:flex; align-items:center; gap:12px; font-size:13px; margin:12px 0; }
.pair { flex:1; }
.pair > view { background:#C7CDC2; height:7px; border-radius:7px; transform-origin:left; animation:trail-width .72s var(--pop-enter); }
.pair > view + view { background:#278158; margin-top:3px; }
.report-block { min-width:0; }
@media(max-width:560px){.trip-grid {padding-left:12px;} .trip-card::before{left:-21px;} }
</style>
