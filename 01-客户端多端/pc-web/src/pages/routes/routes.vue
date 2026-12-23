<!-- 路线页（pages/routes/routes.vue · v0.4 核心合并）
  职责：路线库 / 我的路线 / 行程 三段合一 + 防抖搜索；详见页面内脚本常量。
  说明：本文件由 v0.3 路线库升级而来，收藏/规划/AI 推荐进入「我的路线」，行程并入第三段。 -->
<template>
  <PageShell active="routes" :version="version">
    <PageHeader icon="map-pin" eyebrow="ROUTES · LIBRARY" title="路线" desc="路线库、我的路线与行程集中在这里；示例路线出发前请向官方复核开放、预约与天气。" />

    <view class="rt-toolbar">
      <view class="rt-search">
        <input v-model="keyword" class="rt-input" maxlength="60" placeholder="搜索路线名 / 地区 / 关键词" aria-label="搜索路线" confirm-type="search" @input="onSearchInput" @confirm="applySearch" />
        <view v-if="keyword" class="rt-clear" role="button" tabindex="0" aria-label="清空搜索" @click="clearSearch" @keydown.enter.prevent="clearSearch">清空</view>
      </view>
      <view class="rt-tabs" role="tablist" aria-label="路线模块">
        <view v-for="item in tabItems" :key="item.key" class="rt-tab" :class="{ on: tab === item.key }" role="tab" tabindex="0" :aria-selected="tab === item.key ? 'true' : 'false'" @click="switchTab(item.key)" @keydown.enter.prevent="switchTab(item.key)">{{ item.label }}</view>
      </view>
    </view>

    <!-- ============ 路线库 ============ -->
    <view v-if="tab === 'library'">
      <view class="filter-bar">
        <view class="filter-row">
          <text class="filter-label">运动类型</text>
          <view class="chip-row">
            <AppChip label="全部" :selected="filters.activity === ''" @change="filters.activity = ''" />
            <AppChip v-for="a in activityOptions" :key="a" :label="a" :selected="filters.activity === a" @change="filters.activity = a" />
          </view>
        </view>
        <view class="filter-row">
          <text class="filter-label">难度</text>
          <view class="chip-row">
            <AppChip label="全部" :selected="filters.difficulty === ''" @change="filters.difficulty = ''" />
            <AppChip v-for="d in difficultyOptions" :key="d" :label="d" :selected="filters.difficulty === d" @change="filters.difficulty = d" />
          </view>
          <text class="filter-label">地区</text>
          <view class="chip-row">
            <AppChip label="全部" :selected="filters.region === ''" @change="filters.region = ''" />
            <AppChip v-for="r in regionOptions" :key="r" :label="r" :selected="filters.region === r" @change="filters.region = r" />
          </view>
        </view>
      </view>

      <text class="rt-count" aria-live="polite">{{ filteredLibrary.length }} / {{ library.length }} 条路线 · 示例档案，出发前请核对官方公告</text>
      <AppSkeleton v-if="loadingLibrary" variant="card" :loading="true" />
      <AppError v-else-if="errorLibrary" :message="errorLibrary" title="路线库加载失败" @retry="loadLibrary" />
      <AppEmpty v-else-if="!filteredLibrary.length" title="暂无匹配路线" desc="换个关键词或清除筛选查看全部路线。" cta-text="清除筛选" @cta="clearLibraryFilters" />
      <view v-else class="route-grid">
        <AppCard v-for="route in filteredLibrary" :key="route.id" hoverable clickable class="route-card" @click="openDetail(route.id)">
          <view class="ap-cover" aria-hidden="true">
            <svg viewBox="0 0 320 120" preserveAspectRatio="xMidYMid slice">
              <rect width="320" height="120" fill="#BFE9F7" />
              <circle cx="62" cy="26" r="17" fill="#FFD43B" stroke="#14261C" stroke-width="3" />
              <path d="M60 34c6-8 20-8 24 0 8-2 14 4 14 9H52c0-6 6-10 12-9Z" fill="#FFFDF7" stroke="#14261C" stroke-width="2.5" />
              <path d="M0 98 66 40l30 30 38-42 54 54 32-24v62H0Z" fill="#6FD084" stroke="#14261C" stroke-width="3" stroke-linejoin="round" />
              <path d="M0 112 60 82l46 18 52-14 62 20 100-12v26H0Z" fill="#2F9E57" stroke="#14261C" stroke-width="3" stroke-linejoin="round" />
              <path d="M28 116c30-20 58-8 84-26s52-12 92-6 56 4 88-6" fill="none" stroke="#FFFDF7" stroke-width="4" stroke-dasharray="3 9" stroke-linecap="round" />
            </svg>
          </view>
          <view class="route-card-head">
            <view class="chip-row">
              <AppTag tone="accent" :label="route.type" />
              <AppTag tone="neutral" :label="route.region" />
              <AppTag :tone="route.riskLevel === '高' ? 'danger' : route.riskLevel === '中' ? 'warn' : 'accent'" :label="'风险 ' + route.riskLevel" />
              <AppTag tone="info" :label="route.difficulty" />
            </view>
            <view
              class="fav-btn" :class="{ on: isFavorite(route.id) }" role="button" data-kbd-own="true" tabindex="0"
              :aria-label="isFavorite(route.id) ? '已在我的路线' : '收藏到我的路线'"
              @click.stop="toggleFavorite(route)" @keydown.enter.stop.prevent="toggleFavorite(route)"
            >
              <UniIcons type="star" size="16" :color="isFavorite(route.id) ? '#14261C' : '#58695D'" /><text>{{ isFavorite(route.id) ? '已收藏' : '收藏' }}</text>
            </view>
          </view>
          <text class="route-name">{{ route.name }}</text>
          <view class="route-metrics">
            <view class="rm-item"><text class="rm-label">里程</text><text class="rm-val">{{ route.distanceKm }}<text class="rm-unit"> km</text></text></view>
            <view class="rm-item"><text class="rm-label">爬升</text><text class="rm-val">{{ route.ascentM }}<text class="rm-unit"> m</text></text></view>
            <view class="rm-item"><text class="rm-label">耗时</text><text class="rm-val">{{ route.durationHours }}<text class="rm-unit"> h</text></text></view>
          </view>
          <text class="route-summary">{{ route.summary }}</text>
          <text class="route-source">来源：{{ route.source.label }} · 更新 {{ route.updatedAt }} · 置信度 {{ route.confidence }}</text>
        </AppCard>
      </view>
    </view>

    <!-- ============ 我的路线 ============ -->
    <view v-else-if="tab === 'mine'">
      <view class="chip-row mine-sources">
        <AppChip v-for="item in sourceFilters" :key="item.value" :label="item.label" :selected="mineSource === item.value" @change="setMineSource(item.value)" />
      </view>
      <AppSkeleton v-if="loadingMine" variant="card" :loading="true" />
      <AppError v-else-if="errorMine" :message="errorMine" title="我的路线加载失败" @retry="loadMine" />
      <AppEmpty v-else-if="!filteredMine.length" title="还没有我的路线" desc="在地球页问问搭子，或到规划页手动生成方案；也可以在路线库点「收藏」。" cta-text="去手动规划" @cta="goPlan" />
      <view v-else class="mine-list">
        <AppCard v-for="item in filteredMine" :key="item.id" padding="sm" class="mine-card">
          <view class="mine-head">
            <AppTag :tone="sourceTone(item.source)" :label="sourceLabel(item.source)" />
            <text class="mine-score" v-if="item.score">{{ item.score }} 分</text>
            <text class="mine-time">创建 {{ formatTime(item.createdAt) }}</text>
          </view>
          <text class="mine-title">{{ item.title }}</text>
          <text class="mine-meta">{{ [item.activity, item.distanceKm ? item.distanceKm + ' km' : '', item.ascentM ? '爬升 ' + item.ascentM + ' m' : '', item.durationHours ? item.durationHours + ' h' : '', item.difficulty].filter(Boolean).join(' · ') || '条件待补充' }}</text>
          <text v-if="item.summary" class="mine-summary">{{ item.summary }}</text>
          <view class="mine-actions">
            <AppButton v-if="item.libraryRouteId" variant="ghost" size="sm" icon="map-pin" @click="openDetail(item.libraryRouteId)">查看详情</AppButton>
            <AppButton variant="ghost" size="sm" icon="paperplane" @click="replan(item)">再次规划</AppButton>
            <AppButton v-if="item.libraryRouteId && item.lat !== null && item.lon !== null" variant="ghost" size="sm" icon="location" @click="viewOnGlobe(item.libraryRouteId)">在地球上查看</AppButton>
            <AppButton variant="ghost" size="sm" icon="close" :loading="deletingId === item.id" @click="removeMine(item)">删除</AppButton>
          </view>
        </AppCard>
      </view>
    </view>

    <!-- ============ 行程 ============ -->
    <view v-else>
      <view class="trip-head">
        <text class="rt-count">共 {{ trips.length }} 条行程 · 计划 vs 实际用于个人复盘</text>
        <AppButton variant="primary" size="sm" icon="plus" @click="tripFormOpen = !tripFormOpen">{{ tripFormOpen ? '收起' : '新建行程' }}</AppButton>
      </view>
      <AppCard v-if="tripFormOpen" class="trip-form">
        <view class="field">
          <text class="field-label">行程标题</text>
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

      <AppSkeleton v-if="loadingTrips" variant="card" :loading="true" />
      <AppError v-else-if="errorTrips" :message="errorTrips" title="行程加载失败" @retry="loadTrips" />
      <AppEmpty v-else-if="!trips.length" title="还没有行程" desc="创建一条计划行程，完成后记录实际数据并查看复盘建议。" cta-text="新建行程" @cta="tripFormOpen = true" />
      <view v-else class="trip-list">
        <AppCard v-for="trip in trips" :key="trip.id" padding="sm" class="trip-card" hoverable clickable @click="openTrip(trip.id)">
          <view class="mine-head">
            <AppTag :tone="trip.status === 'completed' ? 'accent' : 'warn'" :label="trip.status === 'completed' ? '已完成' : '计划中'" />
            <text class="mine-time">{{ trip.date || '日期未定' }}</text>
          </view>
          <text class="mine-title">{{ trip.title }}</text>
          <text class="mine-meta">{{ trip.routeName || '未关联路线' }} · 计划 {{ trip.plan.distanceKm }} km / {{ trip.plan.ascentM }} m / {{ trip.plan.durationHours }} h<template v-if="trip.status === 'completed'"> · 实际 {{ trip.actual.distanceKm }} km / {{ trip.actual.ascentM }} m / {{ trip.actual.durationHours }} h</template></text>
          <text class="mine-summary">查看复盘对比与建议 →</text>
        </AppCard>
      </view>
    </view>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { showConfirm, showToast } from '@/components/ui/feedback';
import { createMyRoute, createTrip, deleteMyRoute, getMeta, listMyRoutes, listRoutes, listTrips } from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import type { Route, Trip, UserRoute } from '@/types';

const version = ref('v0.0.3');
type TabKey = 'library' | 'mine' | 'trips';
const tabItems: Array<{ key: TabKey; label: string }> = [
  { key: 'library', label: '路线库' },
  { key: 'mine', label: '我的路线' },
  { key: 'trips', label: '行程' },
];
const tab = ref<TabKey>('library');
const keyword = ref('');
const appliedKeyword = ref('');
let searchTimer: ReturnType<typeof setTimeout> | undefined;

// —— 路线库 ——
const library = ref<Route[]>([]);
const loadingLibrary = ref(true);
const errorLibrary = ref('');
const filters = reactive({ activity: '', difficulty: '', region: '' });
const activityOptions = computed(() => Array.from(new Set(library.value.map((r) => r.type))).filter(Boolean));
const difficultyOptions = computed(() => Array.from(new Set(library.value.map((r) => r.difficulty))).filter(Boolean));
const regionOptions = computed(() => Array.from(new Set(library.value.map((r) => r.region))).filter(Boolean));
const filteredLibrary = computed(() => {
  const kw = appliedKeyword.value.trim().toLowerCase();
  return library.value.filter((route) => {
    if (filters.activity && route.type !== filters.activity) return false;
    if (filters.difficulty && route.difficulty !== filters.difficulty) return false;
    if (filters.region && route.region !== filters.region) return false;
    if (kw && !`${route.name}${route.region}${route.summary}${route.type}${route.difficulty}`.toLowerCase().includes(kw)) return false;
    return true;
  });
});

// —— 我的路线 ——
const mine = ref<UserRoute[]>([]);
const loadingMine = ref(false);
const errorMine = ref('');
const mineSource = ref('');
const deletingId = ref('');
const sourceFilters = [
  { value: '', label: '全部' },
  { value: 'favorite', label: '收藏' },
  { value: 'ai', label: 'AI 推荐' },
  { value: 'manual', label: '手动规划' },
];
const filteredMine = computed(() => {
  const kw = appliedKeyword.value.trim().toLowerCase();
  return mine.value.filter((item) => {
    if (mineSource.value && item.source !== mineSource.value) return false;
    if (kw && !`${item.title}${item.activity}${item.summary}${item.difficulty}`.toLowerCase().includes(kw)) return false;
    return true;
  });
});

// —— 行程 ——
const trips = ref<Trip[]>([]);
const loadingTrips = ref(false);
const errorTrips = ref('');
const tripFormOpen = ref(false);
const tripSaving = ref(false);
const tripError = ref('');
const tripDraft = reactive({ title: '', routeIndex: 0, date: '' });
const routePickerLabels = computed(() => ['不关联路线', ...library.value.map((route) => route.name)]);

function sourceLabel(source: string): string {
  return ({ favorite: '收藏', ai: 'AI 推荐', manual: '手动规划' } as Record<string, string>)[source] || source;
}
function sourceTone(source: string): 'accent' | 'warn' | 'info' {
  return source === 'ai' ? 'info' : source === 'manual' ? 'warn' : 'accent';
}
function formatTime(value: string): string {
  return (value || '').slice(0, 10);
}
function isFavorite(routeId: string): boolean {
  return mine.value.some((item) => item.libraryRouteId === routeId);
}

async function loadMeta(): Promise<void> {
  try {
    const meta = await getMeta();
    version.value = meta.version;
  } catch { /* 版本号非阻塞 */ }
}
async function loadLibrary(): Promise<void> {
  loadingLibrary.value = true;
  errorLibrary.value = '';
  try {
    const data = await listRoutes();
    library.value = data.routes || [];
  } catch (error) {
    errorLibrary.value = error instanceof Error ? error.message : '路线库加载失败';
  } finally {
    loadingLibrary.value = false;
  }
}
async function loadMine(): Promise<void> {
  loadingMine.value = true;
  errorMine.value = '';
  try {
    const data = await listMyRoutes();
    mine.value = data.items || [];
  } catch (error) {
    errorMine.value = error instanceof Error ? error.message : '我的路线加载失败';
  } finally {
    loadingMine.value = false;
  }
}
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

function onSearchInput(): void {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => { appliedKeyword.value = keyword.value; }, 400);
}
function applySearch(): void {
  clearTimeout(searchTimer);
  appliedKeyword.value = keyword.value;
}
function clearSearch(): void {
  keyword.value = '';
  appliedKeyword.value = '';
}
function clearLibraryFilters(): void {
  filters.activity = ''; filters.difficulty = ''; filters.region = '';
  clearSearch();
}
function switchTab(next: TabKey): void {
  tab.value = next;
  if (next === 'mine') void loadMine();
  if (next === 'trips') void loadTrips();
  if (next === 'library') void loadMine();
}
function setMineSource(value: string): void {
  mineSource.value = value;
}
function openDetail(id: string): void {
  if (!id) return;
  navigateSafe(withQuery('/pages/route/detail', { id }));
}
function goPlan(): void {
  navigateSafe('/pages/plan/plan');
}
function replan(item: UserRoute): void {
  navigateSafe(withQuery('/pages/plan/plan', { routeName: item.title }));
}
function viewOnGlobe(routeId: string): void {
  navigateSafe(withQuery('/pages/index/index', { focusRouteId: routeId }));
}
async function toggleFavorite(route: Route): Promise<void> {
  if (isFavorite(route.id)) {
    showToast('已在我的路线中（可在「我的路线」管理）', 'success');
    return;
  }
  try {
    await createMyRoute({
      source: 'favorite', libraryRouteId: route.id, title: route.name, activity: route.type,
      summary: route.summary, distanceKm: route.distanceKm, ascentM: route.ascentM,
      durationHours: route.durationHours, difficulty: route.difficulty,
      lat: route.center.lat, lon: route.center.lon, plan: {},
    });
    showToast('已收藏到「我的路线」', 'success');
    await loadMine();
  } catch (error) {
    showToast(error instanceof Error ? error.message : '收藏失败，请稍后重试', 'error');
  }
}
async function removeMine(item: UserRoute): Promise<void> {
  const ok = await showConfirm({ title: '删除我的路线', msg: `确定删除「${item.title}」吗？不会删除路线库里的示例档案。`, confirmButtonText: '删除' });
  if (!ok) return;
  deletingId.value = item.id;
  try {
    await deleteMyRoute(item.id);
    mine.value = mine.value.filter((entry) => entry.id !== item.id);
    showToast('已删除', 'success');
  } catch (error) {
    showToast(error instanceof Error ? error.message : '删除失败，请稍后重试', 'error');
  } finally {
    deletingId.value = '';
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

/** 从当前 hash query 读取 tab/q（uni-app H5 复用同一页面实例时 onLoad 不再触发，需在 onShow 兜底） */
function applyRouteQueryFromHash(): void {
  // #ifdef H5
  if (typeof window === 'undefined') return;
  const hash = window.location.hash || '';
  const qIndex = hash.indexOf('?');
  if (qIndex < 0) return;
  const params = new URLSearchParams(hash.slice(qIndex + 1));
  const requested = params.get('tab');
  if (requested === 'trips' || requested === 'mine' || requested === 'library') tab.value = requested;
  const q = params.get('q');
  if (q) { keyword.value = q; appliedKeyword.value = q; }
  // #endif
}
let loaded = false;
onLoad((options: Record<string, string> | undefined) => {
  const requested = options?.tab;
  if (requested === 'trips' || requested === 'mine' || requested === 'library') tab.value = requested;
  if (options?.q) { keyword.value = options.q; appliedKeyword.value = options.q; }
});
function onHashChange(): void {
  applyRouteQueryFromHash();
  if (tab.value === 'trips') void loadTrips();
}
onMounted(async () => {
  await Promise.all([loadMeta(), loadLibrary(), loadMine()]);
  if (tab.value === 'trips') await loadTrips();
  loaded = true;
  // #ifdef H5
  window.addEventListener('hashchange', onHashChange);
  // #endif
});
onUnmounted(() => {
  // #ifdef H5
  window.removeEventListener('hashchange', onHashChange);
  // #endif
});
onShow(() => {
  applyRouteQueryFromHash();
  if (!loaded) return;
  void loadMine();
  if (tab.value === 'trips') void loadTrips();
});
</script>

<style scoped>
.rt-toolbar { display: flex; flex-direction: column; gap: 10px; margin-bottom: 12px; }
.rt-search { display: flex; align-items: center; gap: 8px; background: var(--he-color-panel); border: 2px solid var(--he-color-border); border-radius: 999px; box-shadow: 2px 2px 0 var(--pop-ink); padding: 0 8px 0 16px; min-height: 46px; }
.rt-input { flex: 1; min-width: 0; border: 0; outline: none; background: transparent; font-size: 14px; font-weight: 600; color: var(--he-color-text); height: 42px; }
.rt-input:focus { outline: none; }
.rt-search:focus-within { box-shadow: 0 0 0 3px #FF6B3A, 2px 2px 0 var(--pop-ink); }
.rt-clear { font-size: 12px; font-weight: 800; padding: 6px 10px; border-radius: 999px; background: var(--he-color-surface); color: var(--he-color-text); cursor: pointer; min-height: 32px; display: inline-flex; align-items: center; }
.rt-tabs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; background: var(--he-color-surface); border: 2px solid var(--he-color-border); border-radius: 18px; padding: 4px; box-shadow: 2px 2px 0 var(--pop-ink); }
.rt-tab { min-height: 42px; display: flex; align-items: center; justify-content: center; border-radius: 13px; border: 2px solid transparent; font-size: 14px; font-weight: 800; color: var(--he-color-muted); cursor: pointer; }
.rt-tab.on { background: var(--he-color-accent); color: var(--he-color-on-accent, #14261C); border-color: var(--he-color-border); box-shadow: 1.5px 1.5px 0 var(--pop-ink); }
.rt-count { display: block; font-size: 12px; color: var(--he-color-muted); margin: 4px 0 10px; line-height: 1.6; }
.route-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }
.route-card { cursor: pointer; display: flex; flex-direction: column; gap: 6px; }
.route-card-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.fav-btn { display: inline-flex; align-items: center; gap: 4px; min-height: 36px; padding: 0 10px; border-radius: 999px; border: 2px solid var(--he-color-border); background: var(--he-color-panel); font-size: 12px; font-weight: 800; color: var(--he-color-text); cursor: pointer; flex: none; }
.fav-btn.on { background: var(--he-color-accent); color: var(--he-color-on-accent, #14261C); }
.route-name { font-size: 17px; font-weight: 800; color: var(--he-color-text); }
.route-metrics { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
.rm-item { background: var(--he-color-surface); border: 1.5px solid var(--he-color-border); border-radius: 12px; padding: 6px 8px; display: flex; flex-direction: column; }
.rm-label { font-size: 11px; color: var(--he-color-muted); font-weight: 700; }
.rm-val { font-size: 16px; font-weight: 800; color: var(--he-color-text); font-family: var(--he-font-num); }
.rm-unit { font-size: 11px; font-weight: 700; color: var(--he-color-muted); }
.route-summary { font-size: 12.5px; color: var(--he-color-muted); line-height: 1.65; }
.route-source { font-size: 11px; color: var(--he-color-muted); line-height: 1.5; }
.mine-sources { margin-bottom: 10px; }
.mine-list, .trip-list { display: flex; flex-direction: column; gap: 10px; }
.mine-card, .trip-card { display: flex; flex-direction: column; gap: 5px; }
.mine-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.mine-score { font-size: 12px; font-weight: 800; padding: 1px 8px; border-radius: 999px; background: var(--he-color-accent); color: var(--he-color-on-accent, #14261C); border: 1.5px solid var(--he-color-border); }
.mine-time { font-size: 11px; color: var(--he-color-muted); margin-left: auto; }
.mine-title { font-size: 15px; font-weight: 800; color: var(--he-color-text); overflow-wrap: anywhere; }
.mine-meta { font-size: 12px; color: var(--he-color-muted); line-height: 1.6; }
.mine-summary { font-size: 12.5px; color: var(--he-color-body-soft, var(--he-color-text)); line-height: 1.65; }
.mine-actions, .trip-form-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
.trip-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 6px; }
.trip-form { display: flex; flex-direction: column; gap: 10px; margin-bottom: 14px; }
.trip-form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.trip-picker { display: flex; align-items: center; min-height: 42px; }
@media (max-width: 560px) {
  .trip-form-row { grid-template-columns: 1fr; }
  .route-grid { grid-template-columns: 1fr; }
}
</style>
