<!-- 路线页（pages/routes/routes.vue · v0.8 三段：路线库 / 我的路线 / 推荐路线）
  职责：
  - 路线库：400ms 防抖搜索 + 运动类型横向 chips + 可收起筛选（移动端默认收起难度/地区，首屏可见路线卡）；
    收藏（写入我的路线 source=favorite，按库内路线去重）。
  - 我的路线：来源筛选（全部/收藏/AI 推荐/手动登记）+ 搜索 + 「登记我的路线」表单（字段校验内联中文错误）
    + 行程与复盘入口（跳转 pages/trips/trips）；卡片可查看详情/去规划/在地球上看/删除二次确认。
  - 推荐路线：按当前季节（春/夏/秋/冬）的路线榜单（GET /api/routes/recommended），展示名次、综合分、
    季节理由、来源与更新时间；操作收藏/在地球上看/去规划/查看详情；底部说明排序规则与官方复核提示。
  兼容：?tab=library|mine|recommended 直达；旧 ?tab=trips 自动跳转行程页；旧链接不失效。 -->
<template>
  <PageShell active="routes" :version="version">
    <!-- v0.9 统一顺序：页头（无重复的行程入口按钮）→ 三段 Tab → 搜索 → 筛选/分类 → 统计 → 列表 -->
    <PageHeader icon="map-pin" eyebrow="ROUTES" title="路线" desc="搜索路线库、管理我的路线、看当季推荐榜单；示例档案出发前请向官方复核开放、预约与天气。" />

    <view class="rt-toolbar">
      <view class="rt-tabs" role="tablist" aria-label="路线模块">
        <view v-for="item in tabItems" :key="item.key" class="rt-tab" :class="{ on: tab === item.key }" role="tab" tabindex="0" :aria-selected="tab === item.key ? 'true' : 'false'" @click="switchTab(item.key)" @keydown.enter.prevent="switchTab(item.key)">{{ item.label }}</view>
      </view>
      <view class="rt-search">
        <input v-model="keyword" class="rt-input" maxlength="60" placeholder="搜索路线名 / 地区 / 关键词" aria-label="搜索路线" confirm-type="search" @input="onSearchInput" @confirm="applySearch" />
        <view v-if="keyword" class="rt-clear" role="button" tabindex="0" aria-label="清空搜索" @click="clearSearch" @keydown.enter.prevent="clearSearch">清空</view>
      </view>
    </view>

    <!-- ============ 路线库 ============ -->
    <view v-if="tab === 'library'">
      <view class="filter-bar rt-filters">
        <view class="filter-row">
          <text class="filter-label">运动类型</text>
          <view class="chip-scroll"><view class="chip-row chip-nowrap">
            <AppChip label="全部" :selected="filters.activity === ''" @change="filters.activity = ''" />
            <AppChip v-for="a in activityOptions" :key="a" :label="a" :selected="filters.activity === a" @change="filters.activity = a" />
          </view></view>
        </view>

        <view class="rt-filter-toggle-row">
          <view class="rt-filter-toggle" role="button" tabindex="0" :aria-expanded="showMoreFilters ? 'true' : 'false'" @click="showMoreFilters = !showMoreFilters" @keydown.enter.prevent="showMoreFilters = !showMoreFilters">
            <text>{{ showMoreFilters ? '收起筛选' : `筛选${activeFilterCount ? `(${activeFilterCount})` : ''}` }}</text><text class="rt-toggle-arrow">{{ showMoreFilters ? '−' : '+' }}</text>
          </view>
          <view v-if="activeFilterCount" class="rt-active-chips">
            <view v-if="filters.difficulty" class="rt-active-chip" role="button" tabindex="0" aria-label="移除难度筛选" @click="filters.difficulty = ''" @keydown.enter.prevent="filters.difficulty = ''">难度 {{ filters.difficulty }} ×</view>
            <view v-if="filters.region" class="rt-active-chip" role="button" tabindex="0" aria-label="移除地区筛选" @click="filters.region = ''" @keydown.enter.prevent="filters.region = ''">地区 {{ filters.region }} ×</view>
            <view class="rt-active-chip clear" role="button" tabindex="0" @click="clearLibraryFilters" @keydown.enter.prevent="clearLibraryFilters">清除全部</view>
          </view>
        </view>

        <view v-if="showMoreFilters" class="rt-filter-more">
          <view class="filter-row">
            <text class="filter-label">难度</text>
            <view class="chip-row">
              <AppChip label="全部" :selected="filters.difficulty === ''" @change="filters.difficulty = ''" />
              <AppChip v-for="d in difficultyOptions" :key="d" :label="d" :selected="filters.difficulty === d" @change="filters.difficulty = d" />
            </view>
          </view>
          <view class="filter-row">
            <text class="filter-label">地区</text>
            <view class="chip-row">
              <AppChip label="全部" :selected="filters.region === ''" @change="filters.region = ''" />
              <AppChip v-for="r in regionOptions" :key="r" :label="r" :selected="filters.region === r" @change="filters.region = r" />
            </view>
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
              <text>{{ isFavorite(route.id) ? '已收藏' : '收藏' }}</text>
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
      <view class="mine-top">
        <view class="chip-row mine-sources">
          <AppChip v-for="item in sourceFilters" :key="item.value" :label="item.label" :selected="mineSource === item.value" @change="setMineSource(item.value)" />
        </view>
        <AppButton variant="primary" size="md" icon="plus" @click="openRegister">登记我的路线</AppButton>
      </view>
      <view class="mine-trip-entry">
        <view class="mine-trip-main">
          <text class="mine-trip-title">行程与复盘</text>
          <text class="mine-trip-desc">计划 vs 实际用于个人复盘，新建行程与查看复盘已移至独立页面。</text>
        </view>
        <AppButton variant="ghost" size="sm" icon="flag" @click="goTrips">进入行程</AppButton>
      </view>

      <AppSkeleton v-if="loadingMine" variant="card" :loading="true" />
      <AppError v-else-if="errorMine" :message="errorMine" title="我的路线加载失败" @retry="loadMine" />
      <AppEmpty v-else-if="!filteredMine.length" title="还没有我的路线" desc="到「规划」用 AI 推荐生成路线，或在路线库收藏，也可以点上方「登记我的路线」手动记录。" cta-text="去规划" @cta="goPlan" />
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
            <AppButton variant="ghost" size="sm" icon="paperplane" @click="replan(item)">去规划</AppButton>
            <AppButton v-if="item.lat !== null && item.lon !== null" variant="ghost" size="sm" icon="location" @click="viewMineOnGlobe(item)">在地球上看</AppButton>
            <AppButton variant="ghost" size="sm" icon="close" :loading="deletingId === item.id" @click="removeMine(item)">删除</AppButton>
          </view>
        </AppCard>
      </view>
      <text class="rt-foot">个人登记路线仅作行前参考，开放与安全以官方为准；手动登记提示与非官方档案均不代表平台核实。</text>
    </view>

    <!-- ============ 推荐路线（季节榜单） ============ -->
    <view v-else>
      <view class="rec-season-bar">
        <view class="chip-row">
          <AppChip v-for="s in seasons" :key="s" :label="s + '季'" :selected="season === s" @change="setSeason(s)" />
        </view>
        <text class="rec-gen-time">{{ season }}季推荐榜 · 生成于 {{ formatTime(recGeneratedAt) }}</text>
      </view>

      <AppSkeleton v-if="loadingRec" variant="card" :loading="true" />
      <AppError v-else-if="errorRec" :message="errorRec" title="推荐路线加载失败" @retry="loadRecommended" />
      <AppEmpty v-else-if="!filteredRecommended.length" title="该季节暂无匹配榜单" desc="换个季节查看，或清除关键词后重试。" cta-text="清除关键词" @cta="clearSearch" />
      <view v-else class="mine-list">
        <AppCard v-for="item in filteredRecommended" :key="item.id" padding="sm" class="rec-rank-card" hoverable>
          <view class="rec-rank-head">
            <view class="rec-rank-badge" aria-hidden="true">#{{ item.rank }}</view>
            <view class="rec-rank-main">
              <text class="mine-title">{{ item.name }}</text>
              <text class="mine-meta">{{ item.type }} · {{ item.region }} · {{ item.distanceKm }} km · 爬升 {{ item.ascentM }} m · {{ item.durationHours }} h · 难度 {{ item.difficulty }}</text>
            </view>
            <view class="rec-rank-score-wrap">
              <text class="rec-rank-score">{{ item.recommendScore }}</text>
              <text class="rec-rank-score-unit">综合推荐分</text>
            </view>
          </view>
          <view class="chip-row">
            <AppTag tone="accent" :label="'季节 ' + season" />
            <AppTag v-for="tag in item.bestSeasons" :key="tag" tone="neutral" :label="'最佳 ' + tag" />
            <AppTag :tone="item.riskLevel === '高' ? 'danger' : item.riskLevel === '中' ? 'warn' : 'accent'" :label="'风险 ' + item.riskLevel" />
          </view>
          <view class="rec-reasons">
            <text v-for="(reason, ri) in item.reasons.slice(0, 3)" :key="ri" class="rec-reason-line">· {{ reason }}</text>
          </view>
          <text class="route-source">来源：{{ item.source?.label || '示例档案' }} · 更新 {{ item.updatedAt }} · {{ item.uncertainty?.[0] || '示例档案，出发前请向官方复核开放与预约' }}</text>
          <view class="mine-actions">
            <AppButton variant="primary" size="sm" icon="map-pin" @click="openDetail(item.id)">查看详情</AppButton>
            <AppButton variant="ghost" size="sm" icon="star" :loading="favBusyId === item.id" :disabled="isFavorite(item.id)" @click="toggleFavorite(item)">{{ isFavorite(item.id) ? '已收藏' : '收藏' }}</AppButton>
            <AppButton variant="ghost" size="sm" icon="location" @click="viewRouteOnGlobe(item)">在地球上查看</AppButton>
            <AppButton variant="ghost" size="sm" icon="paperplane" @click="goPlanWith(item)">去规划</AppButton>
          </view>
        </AppCard>
      </view>
      <text class="rt-foot">{{ recRule || '排序规则：季节匹配优先（当季 +60 / 相邻 +15）→ 风险与难度 → 里程耗时 → 补给下撤成熟度；同分按路线稳定排序。示例档案需向官方复核开放、预约与天气。' }}</text>
    </view>

    <!-- 登记我的路线 表单弹窗 -->
    <AppModal
      v-model="registerOpen"
      title="登记我的路线"
      confirm-text="登记到我的路线"
      :confirm-loading="registerSaving"
      :dirty="registerDirty"
      :adaptive="true"
      @confirm="submitRegister"
    >
      <view class="reg-grid">
        <view class="field span-2">
          <text class="field-label">路线名称 <text class="required">*</text></text>
          <input v-model="reg.title" class="he-input" maxlength="100" placeholder="例如：周末香山半日线" aria-label="路线名称" />
          <text v-if="regErrors.title" class="field-error">{{ regErrors.title }}</text>
        </view>
        <view class="field span-2">
          <text class="field-label">运动类型 <text class="required">*</text></text>
          <view class="chip-row">
            <AppChip v-for="a in activities" :key="a" :label="a" :selected="reg.activity === a" @change="reg.activity = a" />
          </view>
          <text v-if="regErrors.activity" class="field-error">{{ regErrors.activity }}</text>
        </view>
        <view class="field">
          <text class="field-label">地区 <text class="required">*</text></text>
          <input v-model="reg.region" class="he-input" maxlength="30" placeholder="例如：北京·海淀" aria-label="地区" />
          <text v-if="regErrors.region" class="field-error">{{ regErrors.region }}</text>
        </view>
        <view class="field">
          <text class="field-label">难度 <text class="required">*</text></text>
          <view class="chip-row">
            <AppChip v-for="d in difficultyOptions" :key="d" :label="d" :selected="reg.difficulty === d" @change="reg.difficulty = d" />
          </view>
          <text v-if="regErrors.difficulty" class="field-error">{{ regErrors.difficulty }}</text>
        </view>
        <view class="field">
          <text class="field-label">里程 km <text class="required">*</text></text>
          <input v-model="reg.distanceKm" class="he-input" type="digit" maxlength="6" placeholder="0–500" aria-label="里程" />
          <text v-if="regErrors.distanceKm" class="field-error">{{ regErrors.distanceKm }}</text>
        </view>
        <view class="field">
          <text class="field-label">爬升 m</text>
          <input v-model="reg.ascentM" class="he-input" type="number" maxlength="6" placeholder="0–10000" aria-label="爬升" />
          <text v-if="regErrors.ascentM" class="field-error">{{ regErrors.ascentM }}</text>
        </view>
        <view class="field">
          <text class="field-label">耗时 h</text>
          <input v-model="reg.durationHours" class="he-input" type="digit" maxlength="5" placeholder="0–240" aria-label="耗时" />
          <text v-if="regErrors.durationHours" class="field-error">{{ regErrors.durationHours }}</text>
        </view>
        <view class="field">
          <text class="field-label">备注 / 来源说明</text>
          <input v-model="reg.notes" class="he-input" maxlength="200" placeholder="可选，例如：朋友推荐、官方公众号" aria-label="备注" />
        </view>
        <view class="field">
          <text class="field-label">起点纬度（可选，-90–90）</text>
          <input v-model="reg.lat" class="he-input" type="digit" maxlength="10" placeholder="例如 39.99" aria-label="起点纬度" />
          <text v-if="regErrors.lat" class="field-error">{{ regErrors.lat }}</text>
        </view>
        <view class="field">
          <text class="field-label">起点经度（可选，-180–180）</text>
          <input v-model="reg.lon" class="he-input" type="digit" maxlength="11" placeholder="例如 116.19" aria-label="起点经度" />
          <text v-if="regErrors.lon" class="field-error">{{ regErrors.lon }}</text>
        </view>
        <view class="field span-2">
          <text class="field-label">简介（≤400 字）</text>
          <textarea v-model="reg.summary" class="he-textarea" maxlength="400" placeholder="路线亮点、补给、注意事项；个人登记仅供参考" aria-label="简介" />
          <text v-if="regErrors.summary" class="field-error">{{ regErrors.summary }}</text>
        </view>
      </view>
      <text v-if="registerError" class="field-error">{{ registerError }}</text>
      <text class="reg-note">个人登记路线仅作行前参考，不会进入公共路线库；开放、预约与安全以官方公告为准。</text>
    </AppModal>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppModal from '@/components/ui/AppModal.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { showConfirm, showToast } from '@/components/ui/feedback';
import {
  createMyRoute, deleteMyRoute, getMeta, getRecommendedRoutes, listMyRoutes, listRoutes,
} from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import type { RecommendedRoute, Route, UserRoute } from '@/types';

const version = ref('v0.0.3');
type TabKey = 'library' | 'mine' | 'recommended';
const tabItems: Array<{ key: TabKey; label: string }> = [
  { key: 'library', label: '路线库' },
  { key: 'mine', label: '我的路线' },
  { key: 'recommended', label: '推荐路线' },
];
const tab = ref<TabKey>('library');
const keyword = ref('');
const appliedKeyword = ref('');
let searchTimer: ReturnType<typeof setTimeout> | undefined;
const isNarrow = ref(uni.getWindowInfo().windowWidth <= 900);
const showMoreFilters = ref(!isNarrow.value);

// —— 路线库 ——
const library = ref<Route[]>([]);
const loadingLibrary = ref(true);
const errorLibrary = ref('');
const filters = reactive({ activity: '', difficulty: '', region: '' });
const activityOptions = computed(() => Array.from(new Set(library.value.map((r) => r.type))).filter(Boolean));
const difficultyOptions = ['新手', '进阶', '挑战'];
const regionOptions = computed(() => Array.from(new Set(library.value.map((r) => r.region))).filter(Boolean));
const activeFilterCount = computed(() => [filters.difficulty, filters.region].filter(Boolean).length);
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
  { value: 'manual', label: '手动登记' },
];
const filteredMine = computed(() => {
  const kw = appliedKeyword.value.trim().toLowerCase();
  return mine.value.filter((item) => {
    if (mineSource.value && item.source !== mineSource.value) return false;
    if (kw && !`${item.title}${item.activity}${item.summary}${item.difficulty}`.toLowerCase().includes(kw)) return false;
    return true;
  });
});

// —— 推荐路线 ——
const seasons = ['春', '夏', '秋', '冬'];
function currentSeason(): string {
  const month = new Date().getMonth() + 1;
  if (month >= 3 && month <= 5) return '春';
  if (month >= 6 && month <= 8) return '夏';
  if (month >= 9 && month <= 11) return '秋';
  return '冬';
}
const season = ref(currentSeason());
const recommended = ref<RecommendedRoute[]>([]);
const loadingRec = ref(false);
const errorRec = ref('');
const recGeneratedAt = ref('');
const recRule = ref('');
const favBusyId = ref('');
const filteredRecommended = computed(() => {
  const kw = appliedKeyword.value.trim().toLowerCase();
  if (!kw) return recommended.value;
  return recommended.value.filter((item) => `${item.name}${item.region}${item.summary}${item.type}${item.difficulty}`.toLowerCase().includes(kw));
});

// —— 登记我的路线表单 ——
const activities = ['徒步登山', '越野跑', '骑行', '滑雪', '自驾', '攀岩', '水上'];
const EMPTY_REG = { title: '', activity: '徒步登山', region: '', difficulty: '新手', distanceKm: '', ascentM: '', durationHours: '', notes: '', summary: '', lat: '', lon: '' };
const reg = reactive({ ...EMPTY_REG });
const regErrors = reactive<Record<string, string>>({});
const registerOpen = ref(false);
const registerSaving = ref(false);
const registerError = ref('');
const registerDirty = computed(() => Object.values(reg).some((value) => String(value).trim() !== '' && value !== '徒步登山' && value !== '新手'));

function sourceLabel(source: string): string {
  return ({ favorite: '收藏', ai: 'AI 推荐', manual: '手动登记' } as Record<string, string>)[source] || source;
}
function sourceTone(source: string): 'accent' | 'warn' | 'info' {
  return source === 'ai' ? 'info' : source === 'manual' ? 'warn' : 'accent';
}
function formatTime(value: string): string {
  return (value || '').replace('T', ' ').slice(0, 16);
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
async function loadRecommended(): Promise<void> {
  loadingRec.value = true;
  errorRec.value = '';
  try {
    const data = await getRecommendedRoutes(season.value, 6);
    recommended.value = data.items || [];
    recGeneratedAt.value = data.generatedAt || '';
    recRule.value = data.rule || '';
    if (data.season) season.value = data.season as typeof season.value;
  } catch (error) {
    errorRec.value = error instanceof Error ? error.message : '推荐路线加载失败';
  } finally {
    loadingRec.value = false;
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
  clearTimeout(searchTimer);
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
  if (next === 'recommended' && !recommended.value.length) void loadRecommended();
  if (next === 'library' && !library.value.length) void loadLibrary();
}
function setSeason(value: string): void {
  if (season.value === value) return;
  season.value = value;
  void loadRecommended();
}
function setMineSource(value: string): void {
  mineSource.value = value;
}
function openDetail(id: string): void {
  if (!id) return;
  navigateSafe(withQuery('/pages/route/detail', { id }));
}
function goPlan(): void {
  navigateSafe('/pages/plan/plan?mode=ai');
}
function goPlanWith(route: { name?: string; title?: string; type?: string; activity?: string }): void {
  navigateSafe(withQuery('/pages/plan/plan', { mode: 'ai', routeName: route.name || route.title || '', activity: route.type || route.activity || '' }));
}
function replan(item: UserRoute): void {
  navigateSafe(withQuery('/pages/plan/plan', { mode: 'ai', routeName: item.title, activity: item.activity || '' }));
}
function goTrips(): void {
  // 从路线页进入行程：高亮「路线」、返回文案「返回路线」并恢复到「我的路线」分段
  navigateSafe('/pages/trips/trips?from=routes');
}
function viewRouteOnGlobe(route: Route): void {
  navigateSafe(withQuery('/pages/index/index', {
    focusRouteId: route.id, focusName: route.name, focusLat: route.center?.lat, focusLon: route.center?.lon,
  }));
}
function viewMineOnGlobe(item: UserRoute): void {
  navigateSafe(withQuery('/pages/index/index', {
    focusRouteId: item.libraryRouteId || '', focusLat: item.lat ?? '', focusLon: item.lon ?? '', focusName: item.title,
  }));
}
async function toggleFavorite(route: Pick<Route, 'id' | 'name' | 'type' | 'summary' | 'distanceKm' | 'ascentM' | 'durationHours' | 'difficulty' | 'center'>): Promise<void> {
  if (isFavorite(route.id)) {
    showToast('已在我的路线中（可在「我的路线」管理）', 'success');
    return;
  }
  if (favBusyId.value) return;
  favBusyId.value = route.id;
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
  } finally {
    favBusyId.value = '';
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

function openRegister(): void {
  Object.assign(reg, EMPTY_REG);
  Object.keys(regErrors).forEach((key) => delete regErrors[key]);
  registerError.value = '';
  registerOpen.value = true;
}
function numField(raw: string): number | null {
  const text = String(raw ?? '').trim();
  if (text === '') return null;
  const value = Number(text);
  return Number.isFinite(value) ? value : NaN;
}
function validateRegister(): boolean {
  Object.keys(regErrors).forEach((key) => delete regErrors[key]);
  let ok = true;
  const title = reg.title.trim();
  if (!title) { regErrors.title = '请填写路线名称'; ok = false; }
  else if (title.length > 100) { regErrors.title = '名称不能超过 100 字'; ok = false; }
  if (!reg.activity) { regErrors.activity = '请选择运动类型'; ok = false; }
  const region = reg.region.trim();
  if (!region) { regErrors.region = '请填写地区'; ok = false; }
  else if (region.length > 30) { regErrors.region = '地区不能超过 30 字'; ok = false; }
  if (!['新手', '进阶', '挑战'].includes(reg.difficulty)) { regErrors.difficulty = '请选择难度'; ok = false; }
  const distance = numField(reg.distanceKm);
  if (distance === null || Number.isNaN(distance)) { regErrors.distanceKm = '请填写里程数字'; ok = false; }
  else if (distance <= 0 || distance > 500) { regErrors.distanceKm = '里程需大于 0 且不超过 500 km'; ok = false; }
  const ascent = numField(reg.ascentM);
  if (ascent !== null && (Number.isNaN(ascent) || ascent < 0 || ascent > 10000)) { regErrors.ascentM = '爬升需在 0–10000 m'; ok = false; }
  const hours = numField(reg.durationHours);
  if (hours !== null && (Number.isNaN(hours) || hours < 0 || hours > 240)) { regErrors.durationHours = '耗时需在 0–240 h'; ok = false; }
  const lat = numField(reg.lat);
  if (lat !== null && (Number.isNaN(lat) || lat < -90 || lat > 90)) { regErrors.lat = '纬度需在 -90–90'; ok = false; }
  const lon = numField(reg.lon);
  if (lon !== null && (Number.isNaN(lon) || lon < -180 || lon > 180)) { regErrors.lon = '经度需在 -180–180'; ok = false; }
  if (reg.summary.length > 400) { regErrors.summary = '简介不能超过 400 字'; ok = false; }
  return ok;
}
async function submitRegister(): Promise<void> {
  if (registerSaving.value) return;
  if (!validateRegister()) return;
  registerSaving.value = true;
  registerError.value = '';
  const lat = numField(reg.lat);
  const lon = numField(reg.lon);
  try {
    await createMyRoute({
      source: 'manual', libraryRouteId: '', title: reg.title.trim(), activity: reg.activity,
      summary: reg.summary.trim(), distanceKm: Number(reg.distanceKm), ascentM: Number(reg.ascentM) || 0,
      durationHours: Number(reg.durationHours) || 0, difficulty: reg.difficulty, score: 0,
      lat: lat === null ? null : lat, lon: lon === null ? null : lon,
      plan: { region: reg.region.trim(), notes: reg.notes.trim() },
    });
    registerOpen.value = false;
    showToast('已登记到我的路线（个人登记仅作行前参考）', 'success');
    tab.value = 'mine';
    await loadMine();
  } catch (error) {
    registerError.value = error instanceof Error ? error.message : '登记失败，请稍后重试';
  } finally {
    registerSaving.value = false;
  }
}

/** 从当前 hash query 读取 tab/q（uni-app H5 复用同一页面实例时 onLoad 不再触发，需在 onShow 兜底） */
function applyRouteQueryFromHash(): void {
  // #ifdef H5
  if (typeof window === 'undefined') return;
  const hash = window.location.hash || '';
  const qIndex = hash.indexOf('?');
  // 无 query（或 query 不含 tab）：回到默认路线库分段，避免 SPA 复用页面时残留在上次分段
  if (qIndex < 0) { tab.value = 'library'; return; }
  const params = new URLSearchParams(hash.slice(qIndex + 1));
  const requested = params.get('tab');
  if (requested === 'trips') { navigateSafe('/pages/trips/trips'); return; }
  if (requested === 'recommended' || requested === 'mine' || requested === 'library') tab.value = requested;
  else tab.value = 'library';
  const q = params.get('q');
  if (q) { keyword.value = q; appliedKeyword.value = q; }
  // #endif
}
let loaded = false;
function applyOnLoad(options: Record<string, string> | undefined): void {
  const requested = options?.tab;
  if (requested === 'trips') { navigateSafe('/pages/trips/trips'); return; }
  if (requested === 'recommended' || requested === 'mine' || requested === 'library') tab.value = requested;
  if (options?.q) { keyword.value = options.q; appliedKeyword.value = options.q; }
}
onLoad((options: Record<string, string> | undefined) => applyOnLoad(options));
function onHashChange(): void {
  applyRouteQueryFromHash();
  if (tab.value === 'recommended' && !recommended.value.length) void loadRecommended();
  if (tab.value === 'mine') void loadMine();
}
onMounted(async () => {
  await Promise.all([loadMeta(), loadLibrary(), loadMine()]);
  if (tab.value === 'recommended') await loadRecommended();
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
  if (tab.value === 'recommended' && !recommended.value.length) void loadRecommended();
});
</script>

<style scoped>
/* v0.9：路线页与装备页共用同一套 Tab / 搜索框规格（46–50px 外框、44px 内 input、圆形清空按钮 ≥44px 命中） */
.rt-toolbar { display: flex; flex-direction: column; gap: 10px; margin-bottom: 12px; }
.rt-tabs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; background: var(--he-color-surface); border: 2px solid var(--he-color-border); border-radius: 18px; padding: 4px; box-shadow: 2px 2px 0 var(--pop-ink); width: 100%; }
.rt-search { display: flex; align-items: center; gap: 8px; background: var(--he-color-panel); border: 2px solid var(--he-color-border); border-radius: 999px; box-shadow: 2px 2px 0 var(--pop-ink); padding: 0 4px 0 16px; min-height: 50px; }
.rt-input { flex: 1; min-width: 0; border: 0; outline: none; background: transparent; font-size: 14px; font-weight: 600; color: var(--he-color-text); height: 44px; }
.rt-input:focus { outline: none; }
.rt-search:focus-within { box-shadow: var(--he-focus-ring), 2px 2px 0 var(--pop-ink); }
.rt-clear { font-size: 12px; font-weight: 700; padding: 6px 10px; border-radius: 999px; background: var(--he-color-surface); color: var(--he-color-text); cursor: pointer; min-height: 44px; min-width: 44px; display: inline-flex; align-items: center; justify-content: center; }
.rt-tab { min-height: 44px; display: flex; align-items: center; justify-content: center; border-radius: 13px; border: 2px solid transparent; font-size: 14px; font-weight: 700; color: var(--he-color-muted); cursor: pointer; }
.rt-tab.on { background: var(--he-color-accent); color: var(--he-color-on-accent); border-color: var(--he-color-border); box-shadow: 1.5px 1.5px 0 var(--pop-ink); }
.rt-count { display: block; font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); margin: 4px 0 10px; line-height: 1.6; text-wrap: pretty; }
.rt-foot { display: block; font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.6; margin-top: 12px; text-wrap: pretty; }
.rt-filters { display: flex; flex-direction: column; gap: 8px; padding: 10px 12px !important; margin-bottom: 8px; }
.filter-row { display: flex; flex-direction: column; gap: 6px; }
.filter-label { font-size: 12px; font-weight: 600; color: var(--he-color-muted); }
.chip-scroll { width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; scroll-snap-type: x proximity; scrollbar-width: none; }
.chip-nowrap { display: flex; flex-wrap: nowrap !important; gap: 6px; padding: 2px 12px 4px 2px; }
.chip-nowrap > * { flex: none; scroll-snap-align: start; }
.rt-filter-toggle-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.rt-filter-toggle { display: inline-flex; align-items: center; gap: 6px; min-height: 44px; padding: 0 12px; border-radius: 999px; border: 1.5px solid var(--he-color-border); background: var(--he-color-surface); font-size: 12.5px; font-weight: 800; color: var(--he-color-text); cursor: pointer; }
.rt-toggle-arrow { font-size: 15px; font-weight: 800; }
.rt-active-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.rt-active-chip { min-height: 44px; display: inline-flex; align-items: center; padding: 0 10px; border-radius: 999px; background: var(--he-color-accent); color: var(--he-color-on-accent); border: 1.5px solid var(--he-color-border); font-size: 12px; font-weight: 800; cursor: pointer; }
.rt-active-chip.clear { background: var(--he-color-panel); color: var(--he-color-muted); }
.rt-filter-more { display: flex; flex-direction: column; gap: 8px; padding-top: 6px; border-top: 1px solid var(--he-line); }
.route-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }
.route-card { cursor: pointer; display: flex; flex-direction: column; gap: 6px; }
.route-card-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.fav-btn { display: inline-flex; align-items: center; gap: 4px; min-height: 44px; padding: 0 12px; border-radius: 999px; border: 2px solid var(--he-color-border); background: var(--he-color-panel); font-size: 12px; font-weight: 800; color: var(--he-color-text); cursor: pointer; flex: none; }
.fav-btn.on { background: var(--he-color-accent); color: var(--he-color-on-accent); }
.route-name { font-size: 17px; font-weight: 800; color: var(--he-color-text); }
.route-metrics { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
.rm-item { background: var(--he-color-surface); border: 1.5px solid var(--he-color-border); border-radius: 12px; padding: 6px 8px; display: flex; flex-direction: column; }
.rm-label { font-size: 11px; color: var(--he-color-muted); font-weight: 700; }
.rm-val { font-size: 16px; font-weight: 800; color: var(--he-color-text); font-family: var(--he-font-num); }
.rm-unit { font-size: 11px; font-weight: 700; color: var(--he-color-muted); }
.route-summary { font-size: 12.5px; color: var(--he-color-muted); line-height: 1.65; }
.route-source { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.5; }
.mine-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }
.mine-sources { margin-bottom: 0; }
.mine-trip-entry { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding: 10px 12px; margin-bottom: 10px; border: 1px solid var(--he-line); border-radius: 16px; background: var(--he-color-surface); }
.mine-trip-main { display: flex; flex-direction: column; gap: 2px; min-width: 0; flex: 1; }
.mine-trip-title { font-size: 13.5px; font-weight: 800; color: var(--he-color-text); }
.mine-trip-desc { font-size: 11.5px; color: var(--he-color-muted); line-height: 1.5; }
.mine-list { display: flex; flex-direction: column; gap: 10px; }
.mine-card, .rec-rank-card { display: flex; flex-direction: column; gap: 5px; }
.mine-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.mine-score { font-size: 12px; font-weight: 800; padding: 1px 8px; border-radius: 999px; background: var(--he-color-accent); color: var(--he-color-on-accent); border: 1.5px solid var(--he-color-border); }
.mine-time { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); margin-left: auto; }
.mine-title { font-size: 15px; font-weight: 800; color: var(--he-color-text); overflow-wrap: anywhere; }
.mine-meta { font-size: 12px; font-weight: 500; color: var(--he-color-muted); line-height: 1.6; text-wrap: pretty; }
.mine-summary { font-size: 12.5px; color: var(--he-color-body-soft, var(--he-color-text)); line-height: 1.65; }
.mine-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }

.rec-season-bar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
.rec-gen-time { font-size: 12px; color: var(--he-color-muted); }
.rec-rank-head { display: flex; align-items: flex-start; gap: 10px; }
.rec-rank-badge { flex: none; min-width: 42px; height: 42px; border-radius: 14px; background: var(--he-color-accent); color: var(--he-color-on-accent); border: 2px solid var(--he-color-border); box-shadow: 1.5px 1.5px 0 var(--pop-ink); display: grid; place-items: center; font-size: 15px; font-weight: 800; font-family: var(--he-font-num); }
.rec-rank-main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 3px; }
.rec-rank-score-wrap { flex: none; display: flex; flex-direction: column; align-items: flex-end; }
.rec-rank-score { font-size: 22px; font-weight: 800; color: var(--he-color-text); font-family: var(--he-font-num); line-height: 1.1; }
.rec-rank-score-unit { font-size: 11px; font-weight: 500; color: var(--he-color-muted); }
.rec-reasons { display: flex; flex-direction: column; gap: 2px; }
.rec-reason-line { font-size: 12.5px; color: var(--he-color-text); line-height: 1.55; }

.reg-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.field { display: flex; flex-direction: column; gap: 5px; min-width: 0; }
.field-label { font-size: 13px; font-weight: 700; color: var(--he-color-text); }
.required { color: var(--he-color-danger); }
.span-2 { grid-column: span 2; }
.field-error { font-size: 12px; color: var(--he-color-danger); display: block; margin-top: 2px; }
.reg-note { display: block; font-size: 11.5px; color: var(--he-color-muted); line-height: 1.55; margin-top: 8px; }
@media (max-width: 767px) {
  .reg-grid { grid-template-columns: minmax(0, 1fr); }
  .span-2 { grid-column: span 1; }
  .route-grid { grid-template-columns: 1fr; }
  .mine-top { flex-direction: column; align-items: stretch; }
}
</style>
