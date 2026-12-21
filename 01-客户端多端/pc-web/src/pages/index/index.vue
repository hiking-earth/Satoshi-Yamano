<!-- 3D 地球首页（pages/index/index.vue）
  职责：v4「深空徒步 · 野外仪表盘」唯一视觉焦点——满幅深空舞台 + ExploreGlobe 3D 地球（NASA Blue Marble，
  沿用投影/交互/锚点算法），桌面左侧玻璃 HUD + 底部路线 Dock + 右上缩放/复位 + 右下六快捷入口；
  移动端地球 48vh + 底部圆角 sheet（上覆地球下沿 48px）。面板切换纯本地 selectedId，不重复请求；
  边界声明入口显著可展开，来源/核验/更新/置信度不可省。 -->
<template>
  <PageShell fluid :show-nav="false" active="index" :version="version">
    <view class="home-stage">
      <view class="stage-nav">
        <AppNav active="index" :version="version" />
      </view>
      <view class="home-decor" aria-hidden="true">
        <view class="decor-contour c-a" />
        <view class="decor-contour c-b" />
        <view class="decor-grid" />
      </view>

      <view class="globe-layer">
        <view class="globe-glow" aria-hidden="true" />
        <view class="orbit-arc" aria-hidden="true" />
        <view class="globe-box" :class="{ entered: entered }">
          <ExploreGlobe :routes="globeRoutes" :selected-id="selectedId" :max-diameter="maxDiameter" @select="onSelect" />
        </view>
        <view class="globe-tip">
          <text>3D 地球 · 拖拽旋转 · 滚轮/双指缩放 · 点击锚点选路线</text>
        </view>
        <view class="zoom-rail">
          <view class="zoom-btn" role="button" tabindex="0" aria-label="放大地球" @click="zoom(1.08)"><UniIcons type="plus" :size="18" color="#f4f8f2" /></view>
          <view class="zoom-btn" role="button" tabindex="0" aria-label="缩小地球" @click="zoom(0.92)"><UniIcons type="minus" :size="18" color="#f4f8f2" /></view>
          <view class="zoom-btn" role="button" tabindex="0" aria-label="复位地球" @click="zoom(0)"><UniIcons type="refreshempty" :size="18" color="#f4f8f2" /></view>
        </view>
        <view class="quick-rail">
          <view v-for="entry in quickEntries" :key="entry.url" class="quick-item" role="button" tabindex="0" :aria-label="entry.label" @click="go(entry.url)">
            <UniIcons :type="entry.icon" size="16" color="#b8f36b" />
            <text>{{ entry.label }}</text>
          </view>
        </view>
        <view class="dock-desktop">
          <scroll-view class="dock-scroll" scroll-x :show-scrollbar="false" :scroll-into-view="dockIntoView">
            <view class="dock-row">
              <view
                v-for="item in routes"
                :id="'dock-' + item.id"
                :key="item.id"
                class="dock-pill"
                :class="{ on: item.id === selectedId }"
                role="button"
                tabindex="0"
                :aria-label="item.name"
                @click="selectRoute(item.id)"
              ><text>{{ item.name }}</text></view>
            </view>
          </scroll-view>
        </view>
      </view>

      <view class="hud-panel" :class="{ 'is-ready': !loading && !error && Boolean(selectedRoute) }">
        <scroll-view class="route-pills mobile-only" scroll-x :show-scrollbar="false" :scroll-into-view="mobileDockInto">
          <view class="docks-row">
            <view
              v-for="item in routes"
              :id="'mpill-' + item.id"
              :key="item.id"
              class="dock-pill"
              :class="{ on: item.id === selectedId }"
              role="button"
              tabindex="0"
              :aria-label="item.name"
              @click="selectRoute(item.id)"
            ><text>{{ item.name }}</text></view>
          </view>
        </scroll-view>

        <AppSkeleton v-if="loading" variant="detail" :loading="true" />
        <AppError v-else-if="error" :message="error" @retry="load" />
        <view v-else-if="selectedRoute" class="hud-body">
          <text class="hud-eyebrow">当前路线 / TRAILHEAD</text>
          <text class="hud-name">{{ selectedRoute.name }}</text>
          <view class="hud-chips">
            <AppTag tone="accent" :label="selectedRoute.type" />
            <AppTag tone="neutral" :label="selectedRoute.region" />
            <AppTag :tone="riskTone(selectedRoute.riskLevel)" :label="'风险 ' + selectedRoute.riskLevel" />
            <AppTag tone="info" :label="'难度 ' + selectedRoute.difficulty" />
          </view>
          <text class="hud-summary">{{ selectedRoute.summary }}</text>

          <view class="hud-metrics">
            <view class="hud-metric"><text class="hm-label">里程</text><view class="hm-row"><text class="hm-val">{{ selectedRoute.distanceKm }}</text><text class="hm-unit">km</text></view></view>
            <view class="hud-metric"><text class="hm-label">累计爬升</text><view class="hm-row"><text class="hm-val">{{ selectedRoute.ascentM }}</text><text class="hm-unit">m</text></view></view>
            <view class="hud-metric"><text class="hm-label">预计耗时</text><view class="hm-row"><text class="hm-val">{{ selectedRoute.durationHours }}</text><text class="hm-unit">h</text></view></view>
            <view class="hud-metric"><text class="hm-label">最佳季节</text><text class="hm-season">{{ selectedRoute.bestSeasons.join(' / ') }}</text></view>
          </view>

          <text class="hud-source">
            数据来源：{{ selectedRoute.source.label }} · 核验 {{ selectedRoute.source.checkedAt || '待核验' }} · 更新 {{ selectedRoute.updatedAt }} · 置信度 {{ selectedRoute.confidence }}
          </text>

          <view class="hud-actions">
            <AppButton variant="primary" size="lg" icon="paperplane" @click="goPlan">用此路线生成方案</AppButton>
            <AppButton variant="ghost" size="md" icon="location" @click="goDetail">查看路线详情</AppButton>
          </view>

          <view class="quick-mobile">
            <view v-for="entry in quickEntries" :key="entry.url" class="quick-item" role="button" tabindex="0" :aria-label="entry.label" @click="go(entry.url)">
              <UniIcons :type="entry.icon" size="15" color="#b8f36b" />
              <text>{{ entry.label }}</text>
            </view>
          </view>

          <view class="hud-boundary">
            <view class="boundary-toggle" role="button" tabindex="0" :aria-expanded="boundaryOpen ? 'true' : 'false'" @click="boundaryOpen = !boundaryOpen">
              <text>边界声明 · 平台非导航 / 非救援 · {{ boundaryOpen ? '收起' : '展开' }}</text>
            </view>
            <text v-if="boundaryOpen" class="boundary-text">
              山野智途是出行规划与安全辅助工具，不是导航、专业向导或救援机构；智能足垫不是医疗器械。示例路线不等于官方实时数据，开放状态、天气与风险请出发前向属地管理方、景区和气象部门复核；遇险请拨打当地救援电话。
            </text>
          </view>
        </view>
      </view>
    </view>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import { onShow } from '@dcloudio/uni-app';
import AppNav from '@/components/AppNav.vue';
import ExploreGlobe from '@/components/globe/ExploreGlobe.vue';
import PageShell from '@/components/ui/PageShell.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppTag from '@/components/ui/AppTag.vue';
import { getMeta, listRoutes } from '@/api';
import { requestGlobeZoom } from '@/services/globe-control';
import { navigateSafe, withQuery } from '@/services/nav';
import { consumeDirty } from '@/store/dirty';
import type { Route } from '@/types';

const version = ref('v0.0.3');
const routes = ref<Route[]>([]);
const selectedId = ref('');
const loading = ref(true);
const error = ref('');
const entered = ref(false);
const boundaryOpen = ref(false);
const windowInfo = uni.getWindowInfo();
const maxDiameter = windowInfo.windowWidth >= 1200 ? 560 : windowInfo.windowWidth >= 960 ? 350 : 240;

const quickEntries = [
  { label: '路线规划', icon: 'paperplane', url: '/pages/plan/plan' },
  { label: '路线库', icon: 'map-pin', url: '/pages/routes/routes' },
  { label: '装备账本', icon: 'gear', url: '/pages/gear/gear' },
  { label: '足垫数据', icon: 'heart', url: '/pages/insole/insole' },
  { label: '行程复盘', icon: 'flag', url: '/pages/trips/trips' },
  { label: '账号与多端', icon: 'person', url: '/pages/account/account' },
];

// ExploreGlobe 使用 [经度, 纬度] 顺序，这里把后端 {lat, lon} 转换后传入。
const globeRoutes = computed(() => routes.value.map((route) => ({
  id: route.id,
  center: [route.center.lon, route.center.lat] as [number, number],
  risk: route.riskLevel,
})));
const selectedRoute = computed(() => routes.value.find((route) => route.id === selectedId.value) || null);
const dockIntoView = computed(() => (selectedId.value ? `dock-${selectedId.value}` : ''));
const mobileDockInto = computed(() => (selectedId.value ? `mpill-${selectedId.value}` : ''));

function riskTone(level: string): 'accent' | 'warn' | 'danger' {
  return level === '高' ? 'danger' : level === '中' ? 'warn' : 'accent';
}

function onSelect(id: string): void {
  if (id) selectRoute(id);
}

function selectRoute(id: string): void {
  if (!id || id === selectedId.value) return;
  selectedId.value = id;
}

function zoom(factor: number): void {
  requestGlobeZoom(factor);
}

function go(url: string): void {
  navigateSafe(url);
}

function goPlan(): void {
  const route = selectedRoute.value;
  if (!route) return;
  navigateSafe(withQuery('/pages/plan/plan', {
    routeName: route.name,
    activity: route.type,
    region: route.region,
  }));
}

function goDetail(): void {
  if (!selectedRoute.value) return;
  navigateSafe(`/pages/route/detail?id=${encodeURIComponent(selectedRoute.value.id)}`);
}

let loadedOnce = false;
async function load(): Promise<void> {
  loading.value = true;
  error.value = '';
  try {
    const [meta, data] = await Promise.all([getMeta(), listRoutes()]);
    version.value = meta.version;
    routes.value = data.routes || [];
    if (!selectedId.value || !routes.value.some((r) => r.id === selectedId.value)) {
      selectedId.value = routes.value[0]?.id || '';
    }
    loadedOnce = true;
    setTimeout(() => { entered.value = true; }, 30);
  } catch (err) {
    error.value = err instanceof Error ? err.message : '首页加载失败';
  } finally {
    loading.value = false;
  }
}

onMounted(() => { void load(); });
onShow(() => {
  if (consumeDirty('index')) void load();
  else if (loadedOnce && !routes.value.length) void load();
});
</script>

<style scoped>
.home-stage {
  position: relative;
  width: 100%;
  min-height: 100vh;
  overflow: hidden;
  padding-bottom: 0;
}
.stage-nav {
  position: absolute;
  z-index: 10;
  top: 16px;
  left: 50%;
  transform: translateX(-50%);
  width: min(1200px, calc(100% - 48px));
}
.stage-nav :deep(.app-nav) {
  padding: 6px 0;
  background: var(--he-glass-bg-stage);
  border: 1px solid var(--he-glass-border);
  border-radius: 20px;
  padding-left: 16px;
  padding-right: 16px;
  box-shadow: var(--he-shadow-md), var(--he-card-highlight);
  backdrop-filter: var(--he-glass-filter);
}
.home-decor { position: absolute; inset: 0; z-index: 0; pointer-events: none; overflow: hidden; }
.decor-contour { position: absolute; border: 1px solid rgba(167, 181, 170, 0.28); border-radius: 58% 42% 55% 45% / 48% 55% 45% 52%; opacity: 0.05; }
.decor-contour.c-a { width: 680px; height: 420px; right: -140px; top: 18%; transform: rotate(-16deg); }
.decor-contour.c-b { width: 460px; height: 300px; left: -120px; bottom: 8%; transform: rotate(22deg); }
.decor-grid { position: absolute; inset: 0; opacity: 0.04; background-image: linear-gradient(rgba(255,255,255,0.4) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.4) 1px, transparent 1px); background-size: 96px 96px; }
.globe-layer { position: relative; z-index: 1; width: 100%; }
.globe-glow { position: absolute; z-index: 1; left: 50%; top: 50%; width: min(72vh, 720px); height: min(72vh, 720px); transform: translate(-50%, -50%); border-radius: 50%; background: radial-gradient(circle, rgba(101,199,255,0.16), rgba(184,243,107,0.08) 45%, transparent 70%); pointer-events: none; }
.orbit-arc { position: absolute; z-index: 3; left: 50%; top: 50%; width: min(74vh, 760px); height: min(33vh, 340px); transform: translate(-50%, -50%) rotate(-18deg); border: 1px dashed rgba(255,255,255,0.14); border-radius: 50%; pointer-events: none; }
.globe-box { position: relative; z-index: 2; width: 100%; opacity: 0; transform: scale(0.96); transition: opacity 260ms var(--he-ease-out), transform 260ms var(--he-ease-out); }
.globe-box.entered { opacity: 1; transform: scale(1); }
.globe-tip { position: absolute; z-index: 4; top: 86px; left: 50%; transform: translateX(-50%); padding: 4px 12px; border-radius: 999px; border: 1px solid var(--he-glass-border); background: var(--he-glass-bg-stage); backdrop-filter: var(--he-glass-filter); pointer-events: none; white-space: nowrap; }
.globe-tip text { font-size: var(--he-fs-11); color: var(--he-color-muted); }
.zoom-rail { position: absolute; z-index: 10; right: 24px; top: 96px; display: flex; flex-direction: column; gap: 8px; }
.zoom-btn { width: 44px; height: 44px; display: flex; align-items: center; justify-content: center; border-radius: 12px; border: 1px solid var(--he-glass-border); background: var(--he-glass-bg-stage); color: var(--he-color-text); font-size: 18px; backdrop-filter: var(--he-glass-filter); box-shadow: var(--he-shadow-sm); }
.zoom-btn:active { transform: translateY(1px); }
.quick-rail { position: absolute; z-index: 10; right: 24px; bottom: 96px; display: grid; grid-template-columns: repeat(2, 148px); gap: 8px; }
.quick-item { min-height: 44px; display: flex; align-items: center; gap: 8px; padding: 8px 12px; border-radius: 12px; border: 1px solid var(--he-glass-border); background: var(--he-glass-bg-stage); backdrop-filter: var(--he-glass-filter); font-size: var(--he-fs-12); color: var(--he-color-text); box-shadow: var(--he-shadow-sm); }
.quick-item:active { transform: translateY(1px); }
.dock-desktop { position: absolute; z-index: 10; left: 50%; bottom: 20px; transform: translateX(-50%); width: min(720px, 62vw); max-width: calc(100% - 48px); padding: 6px; border-radius: 999px; border: 1px solid var(--he-glass-border); background: var(--he-glass-bg-stage); backdrop-filter: var(--he-glass-filter); box-shadow: var(--he-shadow-md); }
.dock-scroll { width: 100%; white-space: nowrap; }
.dock-row, .docks-row { display: inline-flex; width: max-content; align-items: center; gap: 8px; padding: 0 4px; }
.dock-pill { display: inline-flex; flex: 0 0 auto; align-items: center; height: 36px; padding: 0 14px; border-radius: 999px; border: 1px solid transparent; color: var(--he-color-muted); font-size: var(--he-fs-12); white-space: nowrap; }
.dock-pill.on { background: var(--he-color-accent); color: var(--he-color-on-accent); font-weight: 700; }
.hud-panel { position: absolute; z-index: 10; left: 24px; top: 50%; transform: translateY(-50%); width: 380px; max-height: calc(100vh - 200px); overflow-y: auto; border-radius: 24px; border: 1px solid var(--he-glass-border); background: var(--he-glass-bg-stage); backdrop-filter: var(--he-glass-filter); box-shadow: var(--he-shadow-lg), var(--he-card-highlight), 0 0 0 8px rgba(1, 3, 10, 0.35); padding: 20px; }
.hud-panel.is-ready { animation: panelIn 180ms ease-out; }
@keyframes panelIn { from { opacity: 0.55; } to { opacity: 1; } }
.hud-body { display: flex; flex-direction: column; gap: 8px; min-width: 0; }
.hud-eyebrow { font-size: var(--he-fs-11); letter-spacing: var(--he-tracking-eyebrow); text-transform: uppercase; color: var(--he-color-muted); }
.hud-name { font-size: var(--he-fs-28); font-weight: 800; line-height: var(--he-leading-title); letter-spacing: var(--he-tracking-zh-title); color: var(--he-color-text); }
.hud-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.hud-summary { font-size: var(--he-fs-13); line-height: var(--he-leading-zh); color: var(--he-color-body-soft); display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.hud-metrics { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin-top: 4px; }
.hud-metric { display: flex; flex-direction: column; gap: 2px; padding: 10px; border-radius: 12px; background: rgba(255, 255, 255, 0.025); border: 1px solid rgba(255, 255, 255, 0.05); }
.hm-label { font-size: var(--he-fs-11); color: var(--he-color-muted); }
.hm-row { display: flex; align-items: baseline; gap: 3px; }
.hm-val { font-family: var(--he-font-mono); font-variant-numeric: tabular-nums; font-size: var(--he-fs-22); font-weight: 800; line-height: var(--he-leading-num); color: var(--he-color-text); }
.hm-unit { font-size: var(--he-fs-11); color: var(--he-color-muted); }
.hm-season { font-size: var(--he-fs-14); font-weight: 700; color: var(--he-color-text); min-height: 28px; display: flex; align-items: center; }
.hud-source { font-size: var(--he-fs-11); line-height: 1.55; color: var(--he-color-muted); }
.hud-actions { display: flex; flex-direction: column; gap: 8px; margin-top: 4px; }
.quick-mobile { display: none; }
.hud-boundary { border-top: 1px solid rgba(255, 255, 255, 0.08); padding-top: 8px; margin-top: 2px; }
.boundary-toggle { min-height: 32px; display: flex; align-items: center; font-size: var(--he-fs-12); color: var(--he-color-warning); }
.boundary-text { display: block; font-size: var(--he-fs-12); line-height: var(--he-leading-zh); color: var(--he-color-body-soft); }
.mobile-only { display: none; }

/* 960–1199 压缩 HUD 宽 360 / left 16 */
@media (max-width: 1199px) and (min-width: 960px) {
  .hud-panel { width: 360px; left: 16px; }
  .zoom-rail { right: 16px; }
  .quick-rail { right: 16px; }
}
/* 768–959 平板：单列流式面板 */
@media (max-width: 959px) and (min-width: 768px) {
  .home-stage { overflow-x: clip; overflow-y: visible; min-height: 0; }
  .stage-nav { position: relative; top: auto; left: auto; transform: none; width: 100%; padding: 8px var(--he-page-gutter) 0; }
  .stage-nav :deep(.app-nav) { border-radius: 16px; }
  .globe-layer { height: auto; }
  .globe-box { width: 100%; }
  .globe-tip { top: 78px; left: 16px; transform: none; }
  .zoom-rail { position: absolute; right: 16px; top: 78px; }
  .quick-rail, .dock-desktop { display: none; }
  .orbit-arc, .globe-glow { top: 62%; }
  .orbit-arc { width: min(74vh, 84vw); }
  .globe-glow { width: min(72vh, 84vw); height: min(72vh, 84vw); }
  .hud-panel { position: relative; left: auto; top: auto; transform: none; width: min(720px, calc(100% - 24px)); max-height: none; margin: -18px auto 24px; padding: 16px; }
  .quick-mobile { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin-top: 6px; }
  .quick-mobile .quick-item { background: rgba(255, 255, 255, 0.025); border-color: var(--he-color-border); box-shadow: none; padding: 8px 10px; min-width: 0; }
}
/* 移动 <768：48vh 地球 + 底部 sheet */
@media (max-width: 767px) {
  .home-stage { overflow: visible; min-height: 0; padding-bottom: env(safe-area-inset-bottom); }
  .stage-nav { position: relative; top: auto; left: auto; transform: none; width: 100%; padding: 8px 12px 0; }
  .stage-nav :deep(.app-nav) { border-radius: 17px; padding-left: 12px; padding-right: 12px; }
  .globe-layer { height: auto; }
  .globe-tip { top: 66px; left: 12px; transform: none; max-width: calc(100% - 120px); white-space: normal; text-align: left; padding: 4px 10px; }
  .zoom-rail { right: 12px; top: 64px; gap: 6px; }
  .zoom-btn { width: 40px; height: 40px; }
  .quick-rail, .dock-desktop { display: none; }
  .globe-glow { width: 70vw; height: 70vw; top: 24vh; }
  .orbit-arc { width: 78vw; height: 22vh; top: 24vh; }
  .hud-panel { position: relative; left: auto; top: auto; transform: none; width: auto; max-height: none; margin: -48px 12px 16px; padding: 14px; border-radius: 24px; z-index: 20; background: var(--he-glass-bg-stage); }
  .hud-panel::before { content: ""; display: block; width: 36px; height: 4px; border-radius: 999px; background: rgba(255, 255, 255, 0.2); margin: 0 auto 10px; }
  .route-pills.mobile-only { display: block; white-space: nowrap; margin-bottom: 10px; }
  .route-pills .docks-row { display: inline-flex; }
  .hud-name { font-size: var(--he-fs-22); }
  .hud-actions { flex-direction: row; align-items: center; flex-wrap: wrap; }
  .quick-mobile { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
  .quick-mobile .quick-item { background: rgba(255, 255, 255, 0.025); border-color: var(--he-color-border); box-shadow: none; padding: 8px 8px; min-width: 0; justify-content: center; }
}
@media (prefers-reduced-motion: reduce) {
  .globe-box, .hud-panel.is-ready { animation: none !important; transition: none !important; opacity: 1; transform: none; }
}
</style>
