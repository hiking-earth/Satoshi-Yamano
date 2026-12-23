<!-- 地球首页（pages/index/index.vue · v0.8「地球 + 路线/装备推荐」）
  职责：左/上 MapStage（3D 可旋转扁平地球 ↔ 2D 主题化示意街道图、锚点落地镜头与落点卡）；
  右/下为「路线推荐（当前季节榜单前 3）」与「装备推荐（推荐装备/内置装备库前 3）」两组卡片。
  说明：v0.8 起 Agent 对话整体迁至「规划」页 AI 推荐模式，首页不再出现任何对话输入行或示例提问；
  地球锚点默认只使用当季推荐前 3 条库内路线（带有效经纬度），来源与更新时间随卡片展示，
  示例档案出发前请向官方复核开放、预约与天气。 -->
<template>
  <PageShell fluid active="index" :version="version">
    <view class="earth-layout" :class="{ mobile: isMobile }">
      <view class="earth-stage-col">
        <view class="earth-stage">
          <MapStage ref="stageRef" :markers="markers" :selected-id="selectedId" @select="onSelect" />
        </view>
      </view>

      <view class="earth-rec-col">
        <!-- 路线推荐 · 当前季节 -->
        <view class="rec-section">
          <view class="rec-section-head">
            <view class="rec-section-title-wrap">
              <text class="rec-section-title">路线推荐 · 当前季节{{ season ? `（${season}季）` : '' }}</text>
              <text class="rec-section-sub">季节榜单前 3 · 规则排序，示例档案请向官方复核</text>
            </view>
            <view class="rec-more" role="button" tabindex="0" aria-label="查看全部推荐路线" @click="goRecommended" @keydown.enter.prevent="goRecommended">全部 ›</view>
          </view>

          <AppSkeleton v-if="loadingRoutes" variant="card" :rows="2" :loading="true" />
          <AppError v-else-if="routeError" :message="routeError" title="路线推荐加载失败" @retry="reload" />
          <AppEmpty v-else-if="!homeRoutes.length" title="暂无当季推荐" desc="调整条件生成方案，或到路线库浏览全部示例路线。" cta-text="去规划" @cta="goPlan()" />
          <view v-else class="home-route-list">
            <AppCard v-for="route in homeRoutes" :key="route.id" padding="sm" class="home-route-card" hoverable>
              <view class="hr-top">
                <view class="hr-rank" aria-hidden="true">#{{ route.rank }}</view>
                <view class="hr-title-wrap">
                  <text class="hr-name">{{ route.name }}</text>
                  <text class="hr-meta">{{ route.type }} · {{ route.region }} · {{ route.distanceKm }} km · 爬升 {{ route.ascentM }} m · {{ route.durationHours }} h</text>
                </view>
                <text class="hr-score">{{ route.recommendScore }}<text class="hr-score-unit"> 分</text></text>
              </view>
              <view class="hr-tags">
                <AppTag tone="neutral" :label="route.difficulty" />
                <AppTag :tone="route.riskLevel === '高' ? 'danger' : route.riskLevel === '中' ? 'warn' : 'accent'" :label="'风险 ' + route.riskLevel" />
                <AppTag v-for="seasonTag in route.bestSeasons" :key="seasonTag" tone="info" :label="'最佳 ' + seasonTag" />
              </view>
              <text class="hr-reason">{{ route.reasons[0] || route.summary }}</text>
              <text class="hr-source">来源：{{ route.source?.label || '示例档案' }} · 更新 {{ route.updatedAt }} · {{ route.uncertainty?.[0] || '示例路线，开放/预约/天气请向官方复核' }}</text>
              <view class="hr-actions">
                <AppButton variant="primary" size="sm" icon="map-pin" @click="openDetail(route.id)">查看详情</AppButton>
                <AppButton variant="ghost" size="sm" icon="location" @click="locateRoute(route)">在地球上查看</AppButton>
                <AppButton variant="ghost" size="sm" icon="paperplane" @click="goPlan(route)">去规划</AppButton>
              </view>
            </AppCard>
          </view>
        </view>

        <!-- 装备推荐 -->
        <view class="rec-section">
          <view class="rec-section-head">
            <view class="rec-section-title-wrap">
              <text class="rec-section-title">装备推荐</text>
              <text class="rec-section-sub">来源与抓取时间见卡片 · 品类级参考价，非实时价格</text>
            </view>
            <view class="rec-more" role="button" tabindex="0" aria-label="查看全部推荐装备" @click="goGearRecs" @keydown.enter.prevent="goGearRecs">全部 ›</view>
          </view>

          <AppSkeleton v-if="loadingGear" variant="card" :rows="2" :loading="true" />
          <AppError v-else-if="gearError" :message="gearError" title="装备推荐加载失败" @retry="reload" />
          <AppEmpty v-else-if="!homeGear.length" title="暂无装备推荐" desc="到装备库挑选，或在规划页让 AI 助手按场景推荐装备。" cta-text="去装备库" @cta="goGearRecs" />
          <view v-else class="home-gear-list">
            <AppCard v-for="item in homeGear" :key="item.key" padding="sm" class="home-gear-card" hoverable>
              <view class="hg-top">
                <text class="hg-name">{{ item.name }}</text>
                <AppTag :tone="item.sourceType === 'ai' ? 'warn' : item.sourceType === 'forum' ? 'info' : 'accent'" :label="gearSourceLabel(item.sourceType)" />
              </view>
              <text class="hg-meta">{{ item.category }}{{ item.priceRange.length >= 2 ? ' · 参考价区间 ¥' + item.priceRange[0] + '–' + item.priceRange[1] : ' · 参考价未核实' }}</text>
              <text class="hg-reason">{{ item.reason }}</text>
              <text class="hg-source">抓取/收录：{{ shortTime(item.retrievedAt) }}{{ item.sourceType === 'ai' ? ' · AI 联网检索，以商家页面为准' : item.sourceType === 'forum' ? ' · 来自论坛用户分享' : ' · 未联网内置装备库' }}</text>
              <text class="hg-warn">{{ item.uncertainty || '信息来自推荐来源，价格与库存请以商家页面和自身情况为准。' }}</text>
              <view class="hg-actions">
                <AppButton variant="primary" size="sm" icon="plus" :loading="busyKey === item.key + ':join'" :disabled="joined[item.key] || item.joined" @click="joinGear(item)">{{ joined[item.key] || item.joined ? '已加入' : '加入我的装备' }}</AppButton>
                <AppButton variant="ghost" size="sm" icon="star" :loading="busyKey === item.key + ':wish'" :disabled="wished[item.key] || item.status === 'wishlist'" @click="wishGear(item)">{{ wished[item.key] || item.status === 'wishlist' ? '已想买' : '想买' }}</AppButton>
                <AppButton variant="text" size="sm" icon="gear" @click="goGearRecs">查看详情</AppButton>
              </view>
            </AppCard>
          </view>
        </view>

        <text class="home-foot">地图与地球为扁平示意 · 非导航用途；路线、装备与开放状态请以官方公告和商家页面为准。平台不是导航、向导或救援机构。</text>
      </view>
    </view>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import MapStage from '@/components/map/MapStage.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { showToast } from '@/components/ui/feedback';
import {
  createGear, createGearRecommendation, getMeta, getRecommendedRoutes, listGearLibrary, listGearRecommendations,
  updateGearRecommendationStatus,
} from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import type { StreetMarker } from '@/components/map/street-canvas';
import type { RecommendedRoute } from '@/types';

const version = ref('v0.0.3');
const season = ref('');
const isMobile = ref(uni.getWindowInfo().windowWidth <= 900);
function syncLayout(): void { isMobile.value = uni.getWindowInfo().windowWidth <= 900; }

const homeRoutes = ref<RecommendedRoute[]>([]);
const loadingRoutes = ref(true);
const routeError = ref('');
const selectedId = ref('');
const focusId = ref('');
const focusTarget = ref<{ routeId: string; name: string; lat: number; lon: number; score?: number } | null>(null);
const stageRef = ref<{ focusRoute?: (t: { routeId: string; name: string; score?: number; lat: number; lon: number }) => void; setCenter?: (lon: number, lat: number) => void; getState?: () => { mode: string } } | null>(null);

interface HomeGear {
  key: string;
  recId: string;
  name: string;
  category: string;
  ledgerCategory: string;
  priceRange: number[];
  reason: string;
  sourceType: string;
  retrievedAt: string;
  uncertainty: string;
  status: string;
  joined?: boolean;
}
const homeGear = ref<HomeGear[]>([]);
const loadingGear = ref(true);
const gearError = ref('');
const joined = reactive<Record<string, boolean>>({});
const wished = reactive<Record<string, boolean>>({});
const busyKey = ref('');

const LEDGER_MAP: Record<string, string> = { 背包: '背负', 安全: '急救', 护具: '其他', 配件: '其他', 饮水: '其他', 消耗品: '其他', 推荐: '其他' };
const LEDGER_CATEGORIES = ['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他'];
function ledgerCategoryOf(category: string, provided?: string): string {
  if (provided && LEDGER_CATEGORIES.includes(provided)) return provided;
  if (LEDGER_CATEGORIES.includes(category)) return category;
  return LEDGER_MAP[category] || '其他';
}

/** 地球锚点：当前季节推荐路线前 3 个带有效经纬度的点（v0.8） */
const baseMarkers = computed<StreetMarker[]>(() => homeRoutes.value
  .filter((route) => route.center && Number.isFinite(route.center.lat) && Number.isFinite(route.center.lon))
  .slice(0, 3)
  .map((route) => ({
    id: route.id, name: route.name, lat: route.center.lat, lon: route.center.lon,
    score: route.recommendScore, selected: route.id === selectedId.value,
  })));
const markers = computed<StreetMarker[]>(() => {
  const target = focusTarget.value;
  const list = baseMarkers.value;
  if (!target) return list;
  const exists = list.some((item) => item.id === target.routeId);
  if (exists) return list;
  return [{ id: target.routeId, name: target.name, lat: target.lat, lon: target.lon, score: target.score, selected: target.routeId === selectedId.value }, ...list];
});

function gearSourceLabel(source: string): string {
  if (source === 'ai') return 'AI 联网检索 · 以商家为准';
  if (source === 'forum') return '论坛收录';
  return '内置装备库';
}
function shortTime(value: string): string {
  return (value || '').replace('T', ' ').slice(0, 16) || '时间未记录';
}
function onSelect(id: string): void {
  if (id) selectedId.value = id;
}
function locateRoute(route: RecommendedRoute): void {
  selectedId.value = route.id;
  stageRef.value?.focusRoute?.({ routeId: route.id, name: route.name, score: route.recommendScore, lat: route.center.lat, lon: route.center.lon });
}
function openDetail(id: string): void {
  if (!id) return;
  navigateSafe(withQuery('/pages/route/detail', { id }));
}
function goPlan(route?: RecommendedRoute): void {
  navigateSafe(withQuery('/pages/plan/plan', route ? { mode: 'ai', activity: route.type, routeName: route.name } : { mode: 'ai' }));
}
function goRecommended(): void { navigateSafe('/pages/routes/routes?tab=recommended'); }
function goGearRecs(): void { navigateSafe('/pages/gear/gear?tab=recommended'); }

async function loadRoutes(): Promise<void> {
  loadingRoutes.value = true;
  routeError.value = '';
  try {
    const data = await getRecommendedRoutes('', 6);
    season.value = data.season || '';
    homeRoutes.value = (data.items || []).slice(0, 3);
    if (focusTarget.value) {
      const target = focusTarget.value;
      selectedId.value = target.routeId;
      nextTick(() => stageRef.value?.focusRoute?.({ routeId: target.routeId, name: target.name, score: target.score, lat: target.lat, lon: target.lon }));
      focusTarget.value = null;
    } else if (focusId.value) {
      const target = homeRoutes.value.find((route) => route.id === focusId.value);
      if (target) nextTick(() => locateRoute(target));
      focusId.value = '';
    }
  } catch (err) {
    routeError.value = err instanceof Error ? err.message : '路线推荐加载失败';
  } finally {
    loadingRoutes.value = false;
  }
}

async function loadGear(): Promise<void> {
  loadingGear.value = true;
  gearError.value = '';
  try {
    const recs = await listGearRecommendations();
    const active = (recs.items || []).filter((item) => item.status !== 'ignored').slice(0, 3);
    if (active.length) {
      homeGear.value = active.map((item) => ({
        key: 'rec-' + item.id, recId: item.id, name: item.name, category: item.category,
        ledgerCategory: ledgerCategoryOf(item.category, item.ledgerCategory), priceRange: item.priceRange || [],
        reason: item.reason, sourceType: item.sourceType, retrievedAt: item.retrievedAt || item.createdAt,
        uncertainty: item.uncertainty, status: item.status,
      }));
      return;
    }
    // 尚无个人推荐装备：展示公共装备库前 3 条（标注内置装备库）作为入门推荐
    const lib = await listGearLibrary();
    homeGear.value = (lib.items || []).slice(0, 3).map((item) => ({
      key: 'lib-' + item.id, recId: '', name: item.name, category: item.category,
      ledgerCategory: ledgerCategoryOf(item.category, item.ledgerCategory), priceRange: item.priceRange || [],
      reason: item.reason, sourceType: 'builtin', retrievedAt: item.updatedAt,
      uncertainty: item.uncertainty, status: 'active',
    }));
  } catch (err) {
    gearError.value = err instanceof Error ? err.message : '装备推荐加载失败';
  } finally {
    loadingGear.value = false;
  }
}

async function reload(): Promise<void> {
  try {
    const meta = await getMeta();
    version.value = meta.version;
  } catch { /* 版本号非阻塞 */ }
  await Promise.all([loadRoutes(), loadGear()]);
}

async function joinGear(item: HomeGear): Promise<void> {
  if (busyKey.value || joined[item.key]) return;
  if (!LEDGER_CATEGORIES.includes(item.ledgerCategory)) {
    showToast('该装备类别暂不支持加入台账', 'warning');
    return;
  }
  busyKey.value = item.key + ':join';
  try {
    const mid = item.priceRange.length >= 2 ? Math.round((item.priceRange[0] + item.priceRange[1]) / 2) : 0;
    await createGear({
      name: item.name, category: item.ledgerCategory, purchasePrice: mid,
      notes: `来自${gearSourceLabel(item.sourceType)}；${item.uncertainty || '参考价以商家页面为准'}`.slice(0, 300),
    });
    joined[item.key] = true;
    showToast('已加入「我的装备」，可在装备页查看与编辑', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '加入失败，请稍后重试', 'error');
  } finally {
    busyKey.value = '';
  }
}

async function wishGear(item: HomeGear): Promise<void> {
  if (busyKey.value || wished[item.key]) return;
  busyKey.value = item.key + ':wish';
  try {
    let id = item.recId;
    if (!id) {
      const created = await createGearRecommendation({
        name: item.name, category: item.category, priceRange: item.priceRange, reason: item.reason,
        sourceType: 'builtin', retrievedAt: item.retrievedAt, uncertainty: item.uncertainty,
      });
      id = created.item.id;
      item.recId = id;
    }
    await updateGearRecommendationStatus(id, 'wishlist');
    wished[item.key] = true;
    showToast('已标记想买，可在「装备 → 推荐装备」查看', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '操作失败，请稍后重试', 'error');
  } finally {
    busyKey.value = '';
  }
}

let loadedOnce = false;
/** 解析 focus 参数（onLoad 与 SPA 复用页面时的 onShow/hash 兜底共用） */
function applyFocusFromOptions(options: Record<string, string> | undefined): void {
  if (!options) return;
  if (options.focusRouteId) focusId.value = options.focusRouteId;
  const lat = Number(options.focusLat);
  const lon = Number(options.focusLon);
  if (options.focusLat !== undefined && options.focusLon !== undefined && String(options.focusLat) !== '' && String(options.focusLon) !== ''
    && Number.isFinite(lat) && Number.isFinite(lon) && lat >= -90 && lat <= 90 && lon >= -180 && lon <= 180) {
    focusTarget.value = { routeId: options.focusRouteId || 'custom-focus', name: options.focusName || '我的路线落点', lat, lon };
  }
}
function applyFocusFromHash(): void {
  // #ifdef H5
  if (typeof window === 'undefined') return;
  const hash = window.location.hash || '';
  const qIndex = hash.indexOf('?');
  if (qIndex < 0) return;
  const params = new URLSearchParams(hash.slice(qIndex + 1));
  const raw: Record<string, string> = {};
  params.forEach((value, key) => { raw[key] = value; });
  applyFocusFromOptions(raw);
  if (focusTarget.value || focusId.value) void loadRoutes();
  // #endif
}
onLoad((options: Record<string, string> | undefined) => {
  applyFocusFromOptions(options);
});
onMounted(() => {
  syncLayout();
  uni.onWindowResize(syncLayout);
  void reload().then(() => { loadedOnce = true; });
});
onShow(() => {
  applyFocusFromHash();
  if (loadedOnce && !homeRoutes.value.length) void reload();
});
onUnmounted(() => uni.offWindowResize(syncLayout));
</script>

<style scoped>
.earth-layout {
  display: grid; grid-template-columns: minmax(0, 1fr) 400px; gap: 14px;
  max-width: 1480px; margin: 0 auto; padding: 0 24px 20px; height: calc(100vh - 96px); min-height: 560px; box-sizing: border-box;
}
.earth-stage-col { min-width: 0; min-height: 0; }
.earth-stage { width: 100%; height: 100%; min-height: 360px; }
.earth-rec-col {
  min-width: 0; min-height: 0; height: 100%; overflow-y: auto; display: flex; flex-direction: column; gap: 12px;
  padding-right: 2px; box-sizing: border-box;
}
.rec-section { display: flex; flex-direction: column; gap: 8px; }
.rec-section-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.rec-section-title-wrap { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.rec-section-title { font-size: 15px; font-weight: 800; color: var(--he-color-text); line-height: 1.3; }
.rec-section-sub { font-size: 11px; color: var(--he-color-muted); line-height: 1.45; }
.rec-more { flex: none; min-height: 36px; display: inline-flex; align-items: center; font-size: 12.5px; font-weight: 800; color: var(--he-color-info); cursor: pointer; padding: 0 4px; }
.home-route-list, .home-gear-list { display: flex; flex-direction: column; gap: 10px; }
.home-route-card, .home-gear-card { display: flex; flex-direction: column; gap: 6px; }
.hr-top, .hg-top { display: flex; align-items: flex-start; gap: 8px; }
.hr-rank { flex: none; min-width: 34px; height: 34px; border-radius: 12px; background: var(--he-color-accent); color: var(--he-color-on-accent, #14261C); border: 2px solid var(--he-color-border); display: grid; place-items: center; font-size: 13px; font-weight: 800; font-family: var(--he-font-num); }
.hr-title-wrap { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 3px; }
.hr-name { font-size: 14.5px; font-weight: 800; color: var(--he-color-text); line-height: 1.35; overflow-wrap: anywhere; }
.hr-meta { font-size: 11.5px; color: var(--he-color-muted); line-height: 1.5; }
.hr-score { flex: none; font-size: 19px; font-weight: 800; color: var(--he-color-text); font-family: var(--he-font-num); }
.hr-score-unit { font-size: 10.5px; font-weight: 700; color: var(--he-color-muted); }
.hr-tags { display: flex; flex-wrap: wrap; gap: 5px; }
.hr-reason { font-size: 12.5px; color: var(--he-color-text); line-height: 1.55; }
.hr-source, .hg-source { font-size: 11px; color: var(--he-color-muted); line-height: 1.5; }
.hr-actions, .hg-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 2px; }
.hg-name { flex: 1; min-width: 0; font-size: 14px; font-weight: 800; color: var(--he-color-text); overflow-wrap: anywhere; }
.hg-meta { font-size: 12px; font-weight: 700; color: var(--he-color-text); }
.hg-reason { font-size: 12.5px; color: var(--he-color-muted); line-height: 1.55; }
.hg-warn { font-size: 11px; color: var(--he-color-caution); line-height: 1.5; }
.home-foot { font-size: 11px; color: var(--he-color-muted); line-height: 1.55; padding: 2px 2px 6px; }

/* 移动端：地球约占顶部 42vh，推荐区在下方纵向滚动（首屏能看到路线推荐标题与首卡开头） */
.earth-layout.mobile {
  display: flex; flex-direction: column; gap: 10px;
  height: auto; min-height: 0; padding: 4px 10px calc(84px + var(--syz-safe-bottom)); overflow: visible;
}
.earth-layout.mobile .earth-stage { height: 42vh; min-height: 260px; max-height: 400px; flex: none; }
.earth-layout.mobile .earth-rec-col { height: auto; overflow: visible; padding-right: 0; }
.earth-layout.mobile .home-route-card, .earth-layout.mobile .home-gear-card { padding: 10px !important; }
@media (max-width: 1100px) and (min-width: 901px) {
  .earth-layout { grid-template-columns: minmax(0, 1fr) 350px; padding: 0 14px 14px; gap: 12px; }
}
@media (max-width: 900px) {
  .rec-section-title { font-size: 14.5px; }
  .hr-actions :deep(.app-btn-wrap), .hg-actions :deep(.app-btn-wrap) { flex: 1 1 auto; }
}
</style>
