<!-- 路线库（pages/routes/routes.vue）
  职责：v4 路线库（I06）——PageHeader + 四维筛选芯片（类型/地区/风险/难度，纯客户端即时过滤，
  筛选与滚动位置存 uiState.routesFilter 返回保留）+ 2–3 列等高路线卡；加载同构骨架、
  筛选无结果等高线空态 + 清除筛选、加载失败中文错误 + 重试；整卡点击进入路线详情。 -->
<template>
  <PageShell active="routes" :version="version">
    <PageHeader icon="map-pin" eyebrow="TRAIL LIBRARY" title="路线库" desc="示例路线仅供探索。出发前请核对当地开放、预约和天气公告。" />

    <view class="filter-tools">
      <text aria-live="polite">{{ filtered.length }} / {{ routes.length }} 条路线</text>
      <view class="filter-actions">
        <view v-if="hasFilters" role="button" tabindex="0" @click="clearFilters">清除筛选</view>
        <view role="button" tabindex="0" @click="filtersOpen=!filtersOpen" :aria-expanded="filtersOpen">{{ filtersOpen ? '收起筛选' : '展开筛选' }}</view>
      </view>
    </view>
    <view v-show="filtersOpen" class="filter-bar">
      <view v-for="group in filterGroups" :key="group.key" class="filter-row">
          <text class="filter-label">{{ group.label }}</text>
          <FilterChip v-for="opt in group.options" :key="opt.value" :label="opt.label" :selected="filter[group.key] === opt.value" @change="setFilter(group.key, opt.value)" />
      </view>
    </view>

    <AppSkeleton v-if="loading" variant="card" :loading="true" />
    <AppError v-else-if="error" :message="error" title="路线库加载失败" @retry="load" />
    <AppEmpty v-else-if="!filtered.length" title="该筛选暂无路线" desc="当前筛选条件下没有匹配路线，可清除筛选查看全部 11 条示例档案。" cta-text="清除筛选" @cta="clearFilters" />
    <view v-else class="route-grid" :key="listKey">
      <AppCard v-for="route in filtered" :key="route.id" hoverable clickable class="route-card" @click="openDetail(route.id)">
        <view class="ap-cover" :class="{ snowy:route.type==='滑雪'||route.ascentM>1000, lake:route.type==='水上', rolling:route.type==='骑行'||route.type==='自驾' }" aria-hidden="true">
          <svg viewBox="0 0 320 120" preserveAspectRatio="xMidYMid slice">
            <rect width="320" height="120" fill="#BFE9F7" />
            <circle :cx="route.center.lon > 110 ? 262 : 62" cy="26" r="17" fill="#FFD43B" stroke="#14261C" stroke-width="3" />
            <path d="M60 34c6-8 20-8 24 0 8-2 14 4 14 9H52c0-6 6-10 12-9Z" fill="#FFFDF7" stroke="#14261C" stroke-width="2.5" />
            <path v-if="route.type==='水上'" d="M0 80 Q40 34 130 66 T320 60 V120 H0Z" fill="#55A886" stroke="#14261C" stroke-width="3" />
            <path v-else-if="route.type==='骑行'||route.type==='自驾'" d="M0 78 Q120 20 210 75 T320 55 V120 H0Z" fill="#DBE89E" stroke="#14261C" stroke-width="3" />
            <path v-else d="M0 98 66 40l30 30 38-42 54 54 32-24v62H0Z" :fill="route.type==='滑雪'||route.ascentM>1000 ? '#FDFDF9' : '#6FD084'" stroke="#14261C" stroke-width="3" stroke-linejoin="round" />
            <path d="M0 112 60 82l46 18 52-14 62 20 100-12v26H0Z" :fill="route.type==='水上' ? '#55BEDB' : route.type==='滑雪' ? '#B0D2EA' : '#2F9E57'" stroke="#14261C" stroke-width="3" stroke-linejoin="round" />
            <path d="M28 116c30-20 58-8 84-26s52-12 92-6 56 4 88-6" fill="none" stroke="#FFFDF7" stroke-width="4" stroke-dasharray="3 9" stroke-linecap="round" />
            <path d="M214 70V40" stroke="#14261C" stroke-width="3" stroke-linecap="round" /><path d="M214 40l20 7-20 8Z" fill="#FF6B3A" stroke="#14261C" stroke-width="2.5" />
          </svg>
        </view>
        <view class="chip-row">
          <AppTag tone="accent" :label="route.type" />
          <AppTag tone="neutral" :label="route.region" />
          <AppTag :tone="riskTone(route.riskLevel)" :label="'风险 ' + route.riskLevel" />
          <AppTag tone="info" :label="route.difficulty" />
        </view>
        <text class="route-name">{{ route.name }}</text>
        <view class="route-metrics">
          <view class="rm-item"><text class="rm-label">里程</text><text class="rm-val">{{ route.distanceKm }}<text class="rm-unit">km</text></text></view>
          <view class="rm-item"><text class="rm-label">累计爬升</text><text class="rm-val">{{ route.ascentM }}<text class="rm-unit">m</text></text></view>
          <view class="rm-item"><text class="rm-label">预计耗时</text><text class="rm-val">{{ route.durationHours }}<text class="rm-unit">h</text></text></view>
        </view>
        <text class="route-summary">{{ route.summary }}</text>
        <text class="route-source">来源：{{ route.source.label }} · 更新 {{ route.updatedAt }} · 置信度 {{ route.confidence }}</text>
      </AppCard>
    </view>

    <view class="list-footer">
      <text class="tiny muted">共 {{ filtered.length }} / {{ routes.length }} 条示例路线 · 七类运动：{{ typesText }}</text>
    </view>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppTag from '@/components/ui/AppTag.vue';
import FilterChip from '@/components/ui/FilterChip.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { getMeta, listRoutes } from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import { consumeDirty } from '@/store/dirty';
import { uiState } from '@/store/ui-state';
import type { Route } from '@/types';

const version = ref('v0.0.3');
const routes = ref<Route[]>([]);
const filtersOpen = ref(uni.getWindowInfo().windowWidth > 560);
const loading = ref(true);
const error = ref('');
const loadedOnce = ref(false);
const filter = reactive(uiState.routesFilter);

type FilterKey = 'type' | 'region' | 'risk' | 'difficulty';
interface FilterOption { label: string; value: string }

function riskTone(level: string): 'accent' | 'warn' | 'danger' {
  return level === '高' ? 'danger' : level === '中' ? 'warn' : 'accent';
}

function distinct(key: keyof Route): string[] {
  return Array.from(new Set(routes.value.map((r) => String(r[key] || '')).filter(Boolean)));
}

const filterGroups = computed<{ key: FilterKey; label: string; options: FilterOption[] }[]>(() => {
  const build = (values: string[]): FilterOption[] => [{ label: '全部', value: '' }, ...values.map((v) => ({ label: v, value: v }))];
  return [
    { key: 'type', label: '类型', options: build(distinct('type')) },
    { key: 'region', label: '地区', options: build(distinct('region')) },
    { key: 'risk', label: '风险', options: build(['低', '中', '高']) },
    { key: 'difficulty', label: '难度', options: build(distinct('difficulty')) },
  ];
});

const typesText = computed(() => Array.from(new Set(routes.value.map((r) => r.type))).join(' / '));

const filtered = computed(() => routes.value.filter((route) => (
  (!filter.type || route.type === filter.type)
  && (!filter.region || route.region === filter.region)
  && (!filter.risk || route.riskLevel === filter.risk)
  && (!filter.difficulty || route.difficulty === filter.difficulty)
)));

const hasFilters = computed(() => Object.values(filter).some(Boolean));
const listKey = computed(() => filtered.value.map(r=>r.id).join(','));
function setFilter(key: FilterKey, value: string): void {
  filter[key] = value;
}

function clearFilters(): void {
  filter.type = '';
  filter.region = '';
  filter.risk = '';
  filter.difficulty = '';
}

function openDetail(id: string): void {
  navigateSafe(withQuery('/pages/route/detail', { id }));
}

async function load(): Promise<void> {
  loading.value = true;
  error.value = '';
  try {
    const [meta, data] = await Promise.all([getMeta(), listRoutes()]);
    version.value = meta.version;
    routes.value = data.routes || [];
    loadedOnce.value = true;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '路线库加载失败';
  } finally {
    loading.value = false;
  }
}

onMounted(() => { void load(); });
onShow(() => {
  if (!loadedOnce.value) void load();
  else if (consumeDirty('routes')) void load();
});
</script>

<style scoped>
.filter-bar { position: relative; z-index: 6; min-width: 0; margin: 0 calc(-1 * var(--he-page-gutter)) 16px; padding: 8px var(--he-page-gutter); background: rgba(5, 12, 18, 0.92); border-bottom: 1px solid rgba(255, 255, 255, 0.06); backdrop-filter: var(--he-glass-filter); display: flex; flex-direction: column; gap: 6px; }
.filter-row { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.filter-row :deep(.app-chip) { flex: 0 0 auto; min-width: max-content; white-space: nowrap; }
.filter-label { flex: 0 0 auto; font-size: var(--he-fs-11); color: var(--he-color-muted); min-width: 28px; white-space: nowrap; }
.route-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; align-items: stretch; }
.route-card { cursor: pointer; min-width: 0; }
.chip-row { display: flex; flex-wrap: wrap; gap: 6px; }
.route-name { display: block; font-size: var(--he-fs-16); font-weight: 700; line-height: var(--he-leading-title); color: var(--he-color-text); margin-top: 8px; }
.route-metrics { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; margin-top: 10px; }
.rm-item { display: flex; flex-direction: column; gap: 2px; padding: 7px 8px; border-radius: 10px; background: rgba(255, 255, 255, 0.025); border: 1px solid rgba(255, 255, 255, 0.04); min-width: 0; }
.rm-label { font-size: var(--he-fs-11); color: var(--he-color-muted); }
.rm-val { font-family: var(--he-font-mono); font-variant-numeric: tabular-nums; font-size: var(--he-fs-14); font-weight: 800; color: var(--he-color-text); white-space: nowrap; }
.rm-unit { font-family: var(--he-font-sans); font-size: var(--he-fs-11); font-weight: 400; color: var(--he-color-muted); margin-left: 2px; }
.route-summary { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; font-size: var(--he-fs-13); line-height: var(--he-leading-zh); color: var(--he-color-body-soft); margin-top: 8px; }
.route-source { display: block; font-size: var(--he-fs-11); line-height: 1.5; color: var(--he-color-muted); margin-top: 8px; }
.list-footer { padding: 16px 0 28px; text-align: center; }
@media (max-width: 1199px) and (min-width: 960px) {
  .route-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 959px) {
  .route-grid { grid-template-columns: minmax(0, 1fr); }
  .filter-bar { margin-left: -12px; margin-right: -12px; padding-left: 12px; padding-right: 12px; }
}
.filter-tools,.filter-actions { display:flex; justify-content:space-between; align-items:center; gap:12px; }
.filter-tools { font-size:14px; margin:0 0 12px; font-weight:650; }
.filter-actions { color:#22633C; cursor:pointer; font-size:13px; }
.filter-actions > view { padding:10px 0; }
.route-grid { animation:trail-in .26s var(--pop-enter); }
.route-card .ap-cover { height:clamp(108px,10vw,164px); border:0; border-radius:14px; }
.route-card .ap-cover.snowy { background:#D8E8FF; }
.route-card .ap-cover.rolling { background:#FFF1C4; }
.route-card .ap-cover svg { transition:transform .4s var(--pop-enter); }
@media(hover:hover){.route-card:hover .ap-cover svg { transform:scale(1.04); }}
.route-card .route-name { font-size:18px; line-height:1.4; }
.route-card .route-source { font-size:12px; margin-top:auto; padding-top:12px; }
.filter-row { gap:8px; }
</style>
