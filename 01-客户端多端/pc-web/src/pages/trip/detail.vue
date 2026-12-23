<!-- 行程复盘详情（pages/trip/detail.vue）
  职责：读取 /api/trips/{id} 展示单条行程的计划 vs 实际（里程/爬升/耗时）、舒适度与问题、对比条、
  改进建议与边界声明；支持编辑实际数据与反馈、删除行程（二次确认）；?id= 缺失或不存在给出明确空态/返回。
  边界：报告为个人复盘参考，不构成安全承诺或医疗建议。 -->
<template>
  <PageShell active="routes" :version="version">
    <PageHeader icon="flag" eyebrow="TRIP REVIEW" title="行程复盘" :desc="trip ? trip.title : '查看计划与实际的差异与建议。'">
      <template #actions>
        <AppButton variant="ghost" size="md" icon="back" @click="goBack">返回行程</AppButton>
      </template>
    </PageHeader>

    <AppSkeleton v-if="loading" variant="card" :loading="true" />
    <AppError v-else-if="error" :message="error" title="行程加载失败" @retry="load" />
    <AppEmpty v-else-if="!trip" title="行程不存在" desc="该行程可能已删除，返回路线页查看其它行程。" cta-text="去路线页" @cta="goList" />

    <template v-else>
      <AppCard class="trip-card">
        <view class="trip-top">
          <AppTag :tone="trip.status === 'completed' ? 'accent' : 'warn'" :label="trip.status === 'completed' ? '已完成' : '计划中'" />
          <text class="trip-date">{{ trip.date || '日期未定' }}</text>
          <text class="trip-route">{{ trip.routeName || '未关联路线' }}</text>
        </view>

        <text class="tp-title">计划 vs 实际</text>
        <view class="cmp-rows">
          <view v-for="row in compareRows" :key="row.key" class="cmp-row">
            <text class="cmp-label">{{ row.label }}</text>
            <view class="cmp-bars">
              <view class="cmp-track"><view class="cmp-fill plan" :style="{ width: row.planPct + '%' }" /><text class="cmp-cap">计划 {{ row.plan }}{{ row.unit }}</text></view>
              <view class="cmp-track"><view class="cmp-fill actual" :style="{ width: row.actualPct + '%' }" /><text class="cmp-cap">实际 {{ row.actual }}{{ row.unit }}</text></view>
            </view>
          </view>
        </view>

        <text class="tp-title">本次反馈</text>
        <view class="fb-grid">
          <view class="fb-item"><text class="fb-label">难度感受</text><text class="fb-val">{{ trip.feedback.difficulty ?? '未填' }}/5</text></view>
          <view class="fb-item"><text class="fb-label">足部舒适度</text><text class="fb-val">{{ trip.feedback.comfort ?? '未填' }}/5</text></view>
        </view>
        <text v-if="trip.feedback.issue" class="fb-line">遇到的问题：{{ trip.feedback.issue }}</text>
        <text v-if="trip.feedback.highlight" class="fb-line">本次亮点：{{ trip.feedback.highlight }}</text>

        <text class="tp-title">复盘要点</text>
        <text v-for="(line, i) in trip.report.lines" :key="'l' + i" class="tp-line">· {{ line }}</text>

        <text class="tp-title">改进建议</text>
        <text v-for="(line, i) in trip.report.suggestions" :key="'s' + i" class="tp-line">· {{ line }}</text>

        <AppNotice tone="info" :text="trip.report.boundary || '报告为个人复盘参考，不构成安全承诺或医疗建议。'" />
      </AppCard>

      <AppCard class="edit-card">
        <text class="tp-title">{{ editing ? '编辑实际数据与反馈' : '更新行程' }}</text>
        <template v-if="editing">
          <view class="edit-grid">
            <view class="field"><text class="field-label">实际里程（km）</text><input v-model="edit.actualKm" class="he-input" type="digit" aria-label="实际里程" /></view>
            <view class="field"><text class="field-label">实际爬升（m）</text><input v-model="edit.actualAscent" class="he-input" type="digit" aria-label="实际爬升" /></view>
            <view class="field"><text class="field-label">实际耗时（h）</text><input v-model="edit.actualHours" class="he-input" type="digit" aria-label="实际耗时" /></view>
            <view class="field"><text class="field-label">足部舒适度（1–5）</text><input v-model="edit.comfort" class="he-input" type="number" aria-label="足部舒适度" /></view>
          </view>
          <view class="field"><text class="field-label">遇到的问题（可选）</text><input v-model="edit.issue" class="he-input" maxlength="200" aria-label="遇到的问题" /></view>
          <view class="field"><text class="field-label">本次亮点（可选）</text><input v-model="edit.highlight" class="he-input" maxlength="200" aria-label="本次亮点" /></view>
          <view class="edit-actions">
            <AppButton variant="primary" size="md" icon="checkmarkempty" :loading="saving" @click="saveEdit">保存并重新生成建议</AppButton>
            <AppButton variant="ghost" size="md" @click="editing = false">取消</AppButton>
          </view>
        </template>
        <view v-else class="edit-actions">
          <AppButton variant="primary" size="md" icon="edit" @click="startEdit">编辑实际数据 / 标记完成</AppButton>
          <AppButton variant="ghost" size="md" icon="close" :loading="deleting" @click="removeTrip">删除行程</AppButton>
        </view>
        <text v-if="editError" class="field-error">{{ editError }}</text>
      </AppCard>
    </template>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue';
import { onLoad } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import AppNotice from '@/components/ui/AppNotice.vue';
import { showConfirm, showToast } from '@/components/ui/feedback';
import { deleteTrip, getMeta, getTrip, updateTrip } from '@/api';
import { navigateSafe } from '@/services/nav';
import type { Trip } from '@/types';

const version = ref('v0.0.3');
const tripId = ref('');
const trip = ref<Trip | null>(null);
const loading = ref(true);
const error = ref('');
const editing = ref(false);
const saving = ref(false);
const deleting = ref(false);
const editError = ref('');
const edit = reactive({ actualKm: '', actualAscent: '', actualHours: '', comfort: '', issue: '', highlight: '' });

const compareRows = computed(() => {
  const t = trip.value;
  if (!t) return [];
  const maxOf = (a: number, b: number) => Math.max(1, a, b);
  const rows = [
    { key: 'distance', label: '里程', plan: t.plan.distanceKm || 0, actual: t.actual.distanceKm || 0, unit: ' km' },
    { key: 'ascent', label: '爬升', plan: t.plan.ascentM || 0, actual: t.actual.ascentM || 0, unit: ' m' },
    { key: 'duration', label: '耗时', plan: t.plan.durationHours || 0, actual: t.actual.durationHours || 0, unit: ' h' },
  ];
  return rows.map((row) => {
    const max = maxOf(row.plan, row.actual);
    return { ...row, planPct: Math.round((row.plan / max) * 100), actualPct: Math.round((row.actual / max) * 100) };
  });
});

async function load(): Promise<void> {
  if (!tripId.value) {
    loading.value = false;
    trip.value = null;
    return;
  }
  loading.value = true;
  error.value = '';
  try {
    const data = await getTrip(tripId.value);
    trip.value = data.trip;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '行程加载失败';
  } finally {
    loading.value = false;
  }
}
function startEdit(): void {
  const t = trip.value;
  if (!t) return;
  edit.actualKm = String(t.actual.distanceKm ?? 0);
  edit.actualAscent = String(t.actual.ascentM ?? 0);
  edit.actualHours = String(t.actual.durationHours ?? 0);
  edit.comfort = t.feedback.comfort !== undefined ? String(t.feedback.comfort) : '';
  edit.issue = t.feedback.issue || '';
  edit.highlight = t.feedback.highlight || '';
  editError.value = '';
  editing.value = true;
}
async function saveEdit(): Promise<void> {
  if (!trip.value || saving.value) return;
  const km = Number(edit.actualKm); const ascent = Number(edit.actualAscent); const hours = Number(edit.actualHours);
  if (![km, ascent, hours].every((v) => Number.isFinite(v) && v >= 0)) {
    editError.value = '实际里程、爬升与耗时应为非负数字';
    return;
  }
  if (edit.comfort.trim() !== '' && !(Number(edit.comfort) >= 1 && Number(edit.comfort) <= 5)) {
    editError.value = '舒适度需为 1–5 的数字，或留空';
    return;
  }
  saving.value = true;
  editError.value = '';
  try {
    const feedback: Record<string, unknown> = { issue: edit.issue.trim(), highlight: edit.highlight.trim() };
    if (edit.comfort.trim() !== '') feedback.comfort = Number(edit.comfort);
    const updated = await updateTrip(trip.value.id, {
      status: 'completed',
      actual: { distanceKm: km, ascentM: ascent, durationHours: hours },
      feedback,
    });
    trip.value = updated.trip;
    editing.value = false;
    showToast('已更新复盘建议', 'success');
  } catch (err) {
    editError.value = err instanceof Error ? err.message : '保存失败，请稍后重试';
  } finally {
    saving.value = false;
  }
}
async function removeTrip(): Promise<void> {
  if (!trip.value || deleting.value) return;
  const ok = await showConfirm({ title: '删除行程', msg: `确定删除「${trip.value.title}」及其复盘记录吗？`, confirmButtonText: '删除' });
  if (!ok) return;
  deleting.value = true;
  try {
    await deleteTrip(trip.value.id);
    showToast('行程已删除', 'success');
    navigateSafe('/pages/routes/routes?tab=trips');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '删除失败，请稍后重试', 'error');
  } finally {
    deleting.value = false;
  }
}
function goList(): void {
  navigateSafe('/pages/routes/routes?tab=trips');
}
function goBack(): void {
  goList();
}

onLoad((options: Record<string, string> | undefined) => {
  tripId.value = options?.id || '';
  void load();
  void getMeta().then((meta) => { version.value = meta.version; }).catch(() => undefined);
});
</script>

<style scoped>
.trip-card, .edit-card { display: flex; flex-direction: column; gap: 8px; margin-bottom: 14px; }
.trip-top { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.trip-date { font-size: 12px; font-weight: 700; color: var(--he-color-muted); }
.trip-route { font-size: 12px; font-weight: 700; color: var(--he-color-text); }
.tp-title { font-size: 14px; font-weight: 800; color: var(--he-color-text); margin-top: 6px; }
.cmp-rows { display: flex; flex-direction: column; gap: 10px; }
.cmp-row { display: grid; grid-template-columns: 52px 1fr; gap: 8px; align-items: center; }
.cmp-label { font-size: 12px; font-weight: 800; color: var(--he-color-text); }
.cmp-bars { display: flex; flex-direction: column; gap: 4px; }
.cmp-track { position: relative; height: 26px; border-radius: 999px; background: var(--he-color-surface); overflow: hidden; border: 1.5px solid var(--he-color-border); }
.cmp-fill.plan { position: absolute; left: 0; top: 0; bottom: 0; background: var(--he-color-info); opacity: 0.5; }
.cmp-fill.actual { position: absolute; left: 0; top: 0; bottom: 0; background: var(--he-color-accent); }
.cmp-cap { position: absolute; left: 10px; top: 50%; transform: translateY(-50%); font-size: 11px; font-weight: 800; color: var(--he-color-text); z-index: 1; white-space: nowrap; }
.fb-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.fb-item { background: var(--he-color-surface); border: 1.5px solid var(--he-color-border); border-radius: 14px; padding: 8px 10px; display: flex; flex-direction: column; }
.fb-label { font-size: 11px; color: var(--he-color-muted); font-weight: 700; }
.fb-val { font-size: 16px; font-weight: 800; color: var(--he-color-text); font-family: var(--he-font-num); }
.fb-line, .tp-line { font-size: 13px; line-height: 1.7; color: var(--he-color-text); overflow-wrap: anywhere; }
.edit-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; }
.edit-actions { display: flex; gap: 8px; flex-wrap: wrap; }
@media (max-width: 560px) { .fb-grid { grid-template-columns: 1fr; } }
</style>
