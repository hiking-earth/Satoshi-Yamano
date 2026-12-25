<!-- 行程与复盘（pages/trips/trips.vue · v0.8 独立页面）
  职责：从路线页三段（路线库/我的路线/推荐路线）移出的「行程」入口：行程列表（计划中/已完成）、
  新建行程（标题必填、可选关联路线与日期）、点击进入 pages/trip/detail 查看计划 vs 实际复盘。
  说明：旧链接 /pages/trips/trips 与 /pages/routes/routes?tab=trips 均到达本页；不改行程数据结构与复盘算法。 -->
<template>
  <PageShell :active="from === 'mine' ? 'account' : 'routes'" :version="version">
    <PageHeader icon="flag" eyebrow="TRIPS & REVIEW" title="行程与复盘" desc="计划 vs 实际用于个人复盘；记录实际里程、爬升、耗时与感受，生成改进建议。">
      <template #actions>
        <AppButton variant="ghost" size="md" icon="back" @click="goBack">{{ from === 'mine' ? '返回我的' : '返回路线' }}</AppButton>
        <AppButton variant="primary" size="md" icon="plus" @click="tripFormOpen = !tripFormOpen">{{ tripFormOpen ? '收起' : '新建行程' }}</AppButton>
      </template>
    </PageHeader>

    <AppCard v-if="tripFormOpen" class="trip-form">
      <view class="field">
        <text class="field-label">行程标题 <text class="required">*</text></text>
        <input v-model="tripDraft.title" class="he-input" maxlength="100" placeholder="例如：周末半日轻徒步" aria-label="行程标题" />
      </view>
      <view class="trip-form-row">
        <view class="field">
          <text class="field-label">关联路线（可选）</text>
          <picker :range="routePickerLabels" :value="tripDraft.routeIndex" @change="onTripRoutePick">
            <view class="he-input trip-picker">{{ routePickerLabels[tripDraft.routeIndex] || '不关联路线' }} ▾</view>
          </picker>
        </view>
        <view class="field">
          <text class="field-label">出发日期</text>
          <picker mode="date" :value="tripDraft.date" @change="onTripDatePick">
            <view class="he-input trip-picker">{{ tripDraft.date || '选择日期' }} ▾</view>
          </picker>
        </view>
      </view>
      <text v-if="tripError" class="field-error">{{ tripError }}</text>
      <view class="trip-form-actions">
        <AppButton variant="primary" size="sm" icon="checkmarkempty" :loading="tripSaving" :disabled="!tripDraft.title.trim()" @click="submitTrip">创建行程</AppButton>
        <AppButton variant="ghost" size="sm" @click="tripFormOpen = false">取消</AppButton>
      </view>
    </AppCard>

    <text class="trip-count">共 {{ trips.length }} 条行程 · 计划 vs 实际用于个人复盘</text>
    <AppSkeleton v-if="loadingTrips" variant="card" :loading="true" />
    <AppError v-else-if="errorTrips" :message="errorTrips" title="行程加载失败" @retry="loadTrips" />
    <AppEmpty v-else-if="!trips.length" title="还没有行程" desc="创建一条计划行程，完成后记录实际数据并查看复盘建议。" cta-text="新建行程" @cta="tripFormOpen = true" />
    <view v-else class="trip-list">
      <AppCard v-for="trip in trips" :key="trip.id" padding="sm" class="trip-card" hoverable clickable @click="openTrip(trip.id)">
        <view class="trip-head-row">
          <AppTag :tone="trip.status === 'completed' ? 'accent' : 'warn'" :label="trip.status === 'completed' ? '已完成' : '计划中'" />
          <text class="trip-time">{{ trip.date || '日期未定' }}</text>
        </view>
        <text class="trip-title">{{ trip.title }}</text>
        <text class="trip-meta">{{ trip.routeName || '未关联路线' }} · 计划 {{ trip.plan.distanceKm }} km / {{ trip.plan.ascentM }} m / {{ trip.plan.durationHours }} h<template v-if="trip.status === 'completed'"> · 实际 {{ trip.actual.distanceKm }} km / {{ trip.actual.ascentM }} m / {{ trip.actual.durationHours }} h</template></text>
        <text class="trip-go">查看复盘对比与建议 →</text>
      </AppCard>
    </view>
    <view style="height: 20px" />
  </PageShell>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { showToast } from '@/components/ui/feedback';
import { createTrip, getMeta, listRoutes, listTrips } from '@/api';
import { navigateBackSafe, navigateSafe, withQuery } from '@/services/nav';
import type { Route, Trip } from '@/types';

const version = ref('v0.0.3');
/** 来源语义：mine=我的页进入（高亮「我的」/返回我的）；routes=路线页「我的路线」进入（高亮「路线」/返回路线）；缺失或非法回退 routes */
const from = ref<'mine' | 'routes'>('routes');

function normalizeFrom(raw: string | undefined | null): 'mine' | 'routes' {
  return raw === 'mine' ? 'mine' : 'routes';
}
/** onLoad / SPA 复用同页 hash 变化时都按最新 from 同步，不新增历史 */
function syncFromHash(): void {
  // #ifndef H5
  return;
  // #endif
  // #ifdef H5
  if (typeof window === 'undefined') return;
  const hash = window.location.hash || '';
  const qIndex = hash.indexOf('?');
  from.value = qIndex >= 0 ? normalizeFrom(new URLSearchParams(hash.slice(qIndex + 1)).get('from')) : 'routes';
  // #endif
}
onLoad((options: Record<string, string> | undefined) => {
  from.value = normalizeFrom(options?.from);
});
onShow(() => { syncFromHash(); });

const trips = ref<Trip[]>([]);
const loadingTrips = ref(true);
const errorTrips = ref('');
const library = ref<Route[]>([]);
const tripFormOpen = ref(false);
const tripSaving = ref(false);
const tripError = ref('');
const tripDraft = reactive({ title: '', routeIndex: 0, date: '' });
const routePickerLabels = computed(() => ['不关联路线', ...library.value.map((route) => route.name)]);

async function loadTrips(): Promise<void> {
  loadingTrips.value = true;
  errorTrips.value = '';
  try {
    const data = await listTrips();
    trips.value = data.items || [];
  } catch (error) {
    errorTrips.value = error instanceof Error ? error.message : '行程加载失败';
  } finally {
    loadingTrips.value = false;
  }
}
function onTripRoutePick(e: { detail: { value: number | string } }): void {
  tripDraft.routeIndex = Number(e.detail.value) || 0;
}
function onTripDatePick(e: { detail: { value: string } }): void {
  tripDraft.date = e.detail.value || '';
}
async function submitTrip(): Promise<void> {
  const title = tripDraft.title.trim();
  if (!title) { tripError.value = '请填写行程标题'; return; }
  tripError.value = '';
  tripSaving.value = true;
  try {
    const route = tripDraft.routeIndex > 0 ? library.value[tripDraft.routeIndex - 1] : undefined;
    await createTrip({
      title, routeId: route?.id || '', routeName: route?.name || '', date: tripDraft.date, status: 'planned',
      plan: route ? { distanceKm: route.distanceKm, ascentM: route.ascentM, durationHours: route.durationHours, difficulty: route.difficulty } : {},
    });
    tripDraft.title = ''; tripDraft.date = ''; tripDraft.routeIndex = 0;
    tripFormOpen.value = false;
    showToast('行程已创建', 'success');
    await loadTrips();
  } catch (error) {
    tripError.value = error instanceof Error ? error.message : '创建行程失败';
  } finally {
    tripSaving.value = false;
  }
}
function openTrip(id: string): void {
  navigateSafe(withQuery('/pages/trip/detail', { id }));
}
function goBack(): void {
  if (from.value === 'mine') {
    navigateBackSafe('/pages/account/account');
    return;
  }
  // 从「我的路线」进入时恢复到该分段（而非默认路线库）
  navigateBackSafe('/pages/routes/routes?tab=mine');
}
let onHash: (() => void) | null = null;
onMounted(async () => {
  try {
    const [meta, routes] = await Promise.all([getMeta(), listRoutes()]);
    version.value = meta.version;
    library.value = routes.routes || [];
  } catch { /* 路线选择非阻塞 */ }
  await loadTrips();
  // #ifdef H5
  onHash = () => syncFromHash();
  window.addEventListener('hashchange', onHash);
  // #endif
});
onUnmounted(() => {
  // #ifdef H5
  if (onHash) window.removeEventListener('hashchange', onHash);
  // #endif
});
</script>

<style scoped>
.trip-form { display: flex; flex-direction: column; gap: 10px; margin-bottom: 14px; }
.trip-form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.trip-picker { display: flex; align-items: center; min-height: 42px; }
.trip-form-actions { display: flex; gap: 6px; flex-wrap: wrap; }
.field { display: flex; flex-direction: column; gap: 5px; min-width: 0; }
.field-label { font-size: 12px; color: var(--he-color-muted); }
.required { color: var(--he-color-danger); }
.field-error { font-size: 12px; color: var(--he-color-danger); }
.trip-count { display: block; font-size: 12px; color: var(--he-color-muted); margin-bottom: 10px; }
.trip-list { display: flex; flex-direction: column; gap: 10px; }
.trip-card { display: flex; flex-direction: column; gap: 5px; cursor: pointer; }
.trip-head-row { display: flex; align-items: center; gap: 8px; }
.trip-time { font-size: 11px; color: var(--he-color-muted); margin-left: auto; }
.trip-title { font-size: 15px; font-weight: 800; color: var(--he-color-text); overflow-wrap: anywhere; }
.trip-meta { font-size: 12px; color: var(--he-color-muted); line-height: 1.6; }
.trip-go { font-size: 12.5px; color: var(--he-color-body-soft, var(--he-color-text)); line-height: 1.6; }
@media (max-width: 560px) { .trip-form-row { grid-template-columns: 1fr; } }
</style>
