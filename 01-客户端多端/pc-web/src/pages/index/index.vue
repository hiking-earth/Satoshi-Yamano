<!-- 首页负责地球选线和出行需求输入，评分与天气仅在规划结果中展示。 -->
<template>
  <PageShell fluid :show-nav="false" active="index" :version="version">
    <view class="ap-home" :class="{ quiet: quietScene }" @mousemove="drift">
      <view class="ap-container">
        <view class="ap-topnav"><AppNav active="index" :version="version" /></view>

        <!-- 桌面 B 风格两栏首页 -->
        <view v-if="!isMobile" class="ap-hero">
          <view class="ap-hero-left">
            <view class="ap-sticker"><UniIcons type="star" size="14" color="#FF6B3A" /><text>AI 路线规划 · <text class="ap-sticker-em">山野智途</text></text></view>
            <view class="ap-h1">
              <text class="ap-h1-line">把周末，交给</text>
              <view class="ap-h1-line ap-h1-second">
                <text class="ap-h1-box">山野</text>
                <text>和</text>
                <view class="ap-h1-squig">
                  <text>好天气。</text>
                  <svg viewBox="0 0 180 12" preserveAspectRatio="none" aria-hidden="true"><path d="M3 8c30-8 54 6 84-3s54 6 90-2" fill="none" stroke="#FF6B3A" stroke-width="5" stroke-linecap="round" /></svg>
                </view>
              </view>
            </view>
            <text class="ap-sub">说说想去哪、走多久、和谁一起。我们帮你匹配路线，列好装备和出发清单。</text>

            <view class="ap-ask">
              <view class="ap-ask-spark"><UniIcons type="star" size="19" color="#14261C" /></view>
              <input v-model="heroQuery" class="ap-ask-input" maxlength="120" aria-label="一句话说出周末计划" placeholder="北京周边徒步半天，新手，预算 500…" @confirm="goPlanQuery" />
              <view v-if="heroQuery && !sending" class="query-clear" tabindex="0" role="button" aria-label="清空需求" @click="heroQuery = ''" @keydown.enter.prevent="heroQuery = ''"><UniIcons type="clear" size="19" color="#536958" /></view>
              <view class="ap-go" :class="{ ready: heroQuery.trim(), sending }" :aria-disabled="sending" role="button" data-kbd-own="true" tabindex="0" :aria-label="heroQuery.trim() ? '生成方案' : '去规划'" @click="goPlanQuery" @keydown.enter.prevent="goPlanQuery" @keydown.space.prevent="goPlanQuery">
                <text>{{ sending ? '进入中' : heroQuery.trim() ? '生成方案' : '去规划' }}</text><UniIcons type="arrowright" size="15" color="#14261C" />
              </view>
            </view>
            <view class="ap-examples">
              <view v-for="ex in examples" :key="ex.label" class="ap-example" :class="ex.tone" role="button" data-kbd-own="true" tabindex="0" :aria-label="'示例：' + ex.text" @click="useExample(ex.text)" @keydown.enter.prevent="useExample(ex.text)" @keydown.space.prevent="useExample(ex.text)"><UniIcons :type="ex.icon" size="14" color="#25482E" /><text>{{ ex.label }}</text></view>
            </view>

            <view class="ap-feats">
              <view v-for="feat in homeFeatures" :key="feat.url" class="ap-feat" :class="feat.tone" role="button" data-kbd-own="true" tabindex="0" :aria-label="feat.title + '：' + feat.desc" @click="go(feat.url)" @keydown.enter.prevent="go(feat.url)" @keydown.space.prevent="go(feat.url)">
                <UniIcons :type="feat.icon" size="20" color="#14261C" />
                <text class="ap-feat-title">{{ feat.title }}</text>
                <text class="ap-feat-desc">{{ feat.desc }}</text>
              </view>
            </view>

          </view>

          <view class="ap-hero-right">
            <view class="ap-stage">
              <svg class="ap-scene" :style="sceneStyle" viewBox="0 0 706 508" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
                <defs>
                  <linearGradient id="apSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#BFE9F7" /><stop offset="100%" stop-color="#DDF5FC" /></linearGradient>
                  <linearGradient id="apHill1" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#6FD084" /><stop offset="100%" stop-color="#2F9E57" /></linearGradient>
                  <linearGradient id="apHill2" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2F9E57" /><stop offset="100%" stop-color="#1D7A45" /></linearGradient>
                </defs>
                <rect width="706" height="508" fill="url(#apSky)" />
                <g fill="#FFFDF7" stroke="#14261C" stroke-width="3">
                  <path class="cloud-near" d="M70 106c0-14 12-24 26-22 5-12 20-16 31-8 13-6 28 3 28 17 11 2 17 8 17 14 0 8-7 13-16 13H84c-9 0-14-6-14-14Z" />
                  <path class="cloud-far" d="M540 372c0-11 10-19 21-17 4-9 16-12 25-6 10-5 22 2 22 13 9 2 14 7 14 11 0 7-6 11-13 11h-58c-7 0-11-5-11-12Z" opacity=".9" />
                </g>
                <circle cx="568" cy="108" r="52" class="sun" fill="#FFD43B" stroke="#14261C" stroke-width="3.5" />
                <path class="hill" d="M-10 420 C90 332 190 346 280 390 C360 430 470 340 560 362 C630 378 680 404 716 428 V520 H-10Z" fill="url(#apHill1)" stroke="#14261C" stroke-width="3.5" />
                <path class="hill front" d="M-10 456 C100 412 210 424 330 452 C450 480 560 434 716 448 V520 H-10Z" fill="url(#apHill2)" stroke="#14261C" stroke-width="3.5" />
                <path class="trail-dash" d="M600 402c-16-20-24-44-18-68" fill="none" stroke="#FF6B3A" stroke-width="4" stroke-dasharray="3 10" stroke-linecap="round" />
                <path d="M584 316c12 0 22 9 22 21 0 15-22 32-22 32s-22-17-22-32c0-12 10-21 22-21Z" fill="#FF6B3A" stroke="#14261C" stroke-width="3" />
                <circle cx="584" cy="337" r="6.5" fill="#FFFDF7" stroke="#14261C" stroke-width="2.5" />
              </svg>
              <view class="ap-globe-layer">
                <ExploreGlobe v-if="selectedRoute" :routes="globeRoutes" :selected-id="selectedId" @select="onSelect" />
                <view v-else-if="loading" class="ap-stage-state"><AppSkeleton variant="card" :loading="true" /></view>
                <view v-else class="ap-stage-state"><AppError :message="error || '暂无路线数据'" @retry="load" /></view>
              </view>
            </view>

            <view v-if="selectedRoute" class="ap-route-strip">
              <view class="ap-route-main" :key="selectedRoute.id">
                <text class="ap-route-k">当前路线 / TRAILHEAD</text>
                <text class="hud-name">{{ selectedRoute.name }}</text>
                <text class="ap-route-meta">{{ selectedRoute.region }} · {{ selectedRoute.distanceKm }} km · {{ selectedRoute.source.label }} · 更新 {{ selectedRoute.updatedAt }} · 置信度 {{ selectedRoute.confidence }} · 开放、预约和天气请向官方复核</text>
              </view>
              <view class="ap-route-actions">
                <AppButton variant="primary" size="md" icon="paperplane" @click="goPlan">带入规划</AppButton>
                <AppButton variant="ghost" size="md" icon="location" @click="goDetail">查看路线详情</AppButton>
              </view>
            </view>
            <AppSkeleton v-else-if="loading" variant="card" :loading="true" />
            <AppError v-else-if="error" :message="error" @retry="load" />

            <view v-if="featured.length" class="ap-plans">
              <view v-for="route in featured" :key="route.id" class="ap-plan" :class="{ chosen: selectedId === route.id }" role="button" tabindex="0" :aria-pressed="selectedId === route.id" @click="selectRoute(route.id)" @keydown.enter.prevent="selectRoute(route.id)" @keydown.space.prevent="selectRoute(route.id)">
                <text class="ap-plan-top">{{ route.region }} · {{ route.distanceKm }} km</text>
                <text class="ap-plan-name">{{ route.name }}</text>
              </view>
            </view>
          </view>
        </view>

        <!-- 手机 B 风格首页 -->
        <view v-else class="ap-mobile">
          <view class="ap-m-title"><text>今天，去哪</text><text class="ap-m-em">野</text><text>？</text></view>
          <view class="ap-m-stage">
            <svg class="ap-scene" :style="sceneStyle" viewBox="0 0 706 448" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
              <defs>
                <linearGradient id="apSkyM" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#BFE9F7" /><stop offset="100%" stop-color="#DDF5FC" /></linearGradient>
                <linearGradient id="apHill1M" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#6FD084" /><stop offset="100%" stop-color="#2F9E57" /></linearGradient>
                <linearGradient id="apHill2M" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2F9E57" /><stop offset="100%" stop-color="#1D7A45" /></linearGradient>
              </defs>
              <rect width="706" height="448" fill="url(#apSkyM)" />
              <g fill="#FFFDF7" stroke="#14261C" stroke-width="5"><path class="cloud-near" d="M70 96c0-14 12-24 26-22 5-12 20-16 31-8 13-6 28 3 28 17 11 2 17 8 17 14 0 8-7 13-16 13H84c-9 0-14-6-14-14Z" /></g>
              <circle cx="586" cy="82" r="50" class="sun" fill="#FFD43B" stroke="#14261C" stroke-width="6" />
              <path class="hill" d="M-10 368 C90 286 190 300 280 344 C360 384 470 296 560 318 C630 334 680 360 716 384 V460 H-10Z" fill="url(#apHill1M)" stroke="#14261C" stroke-width="6" />
              <path class="hill front" d="M-10 414 C100 370 210 382 330 408 C450 436 560 392 716 404 V460 H-10Z" fill="url(#apHill2M)" stroke="#14261C" stroke-width="6" />
            </svg>
            <view class="ap-globe-layer">
              <ExploreGlobe v-if="selectedRoute" :routes="globeRoutes" :selected-id="selectedId" @select="onSelect" />
              <view v-else-if="loading" class="ap-stage-state"><AppSkeleton variant="card" :loading="true" /></view>
              <view v-else class="ap-stage-state"><AppError :message="error || '暂无路线数据'" @retry="load" /></view>
            </view>
          </view>

          <view class="ap-m-ask">
            <view class="ap-ask-spark"><UniIcons type="star" size="17" color="#14261C" /></view>
            <input v-model="heroQuery" class="ap-ask-input" maxlength="120" aria-label="一句话规划路线" placeholder="一句话规划路线，说走就走" @confirm="goPlanQuery" />
            <view v-if="heroQuery && !sending" class="query-clear" tabindex="0" role="button" aria-label="清空需求" @click="heroQuery = ''" @keydown.enter.prevent="heroQuery = ''"><UniIcons type="clear" size="19" color="#536958" /></view>
              <view class="ap-go ap-go-round" :class="{ ready: heroQuery.trim(), sending }" :aria-disabled="sending" role="button" data-kbd-own="true" tabindex="0" :aria-label="heroQuery.trim() ? '生成方案' : '去规划'" @click="goPlanQuery" @keydown.enter.prevent="goPlanQuery" @keydown.space.prevent="goPlanQuery"><UniIcons type="arrowright" size="16" color="#14261C" /></view>
          </view>
          <view class="ap-m-chips">
            <view v-for="ex in examples" :key="'m-' + ex.label" class="ap-example ap-m-chip" :class="ex.tone" role="button" data-kbd-own="true" tabindex="0" @click="useExample(ex.text)" @keydown.enter.prevent="useExample(ex.text)" @keydown.space.prevent="useExample(ex.text)"><text>{{ ex.label.split(' ')[0].replace(' · ', '') }}</text></view>
          </view>

          <view v-if="selectedRoute" class="ap-m-rec" role="button" data-kbd-own="true" tabindex="0" aria-label="查看路线详情" @click="goDetail" @keydown.enter.prevent="goDetail" @keydown.space.prevent="goDetail">
            <view class="ap-m-thumb">
              <svg viewBox="0 0 160 120" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><rect width="160" height="120" fill="#BFE9F7" /><circle cx="124" cy="26" r="14" class="sun" fill="#FFD43B" stroke="#14261C" stroke-width="3" /><path d="M0 92 38 48l22 24 30-38 40 50 30-22v34H0Z" fill="#6FD084" stroke="#14261C" stroke-width="3" stroke-linejoin="round" /><path d="M0 110 46 82l32 18 38-16 44 26v10H0Z" fill="#2F9E57" stroke="#14261C" stroke-width="3" stroke-linejoin="round" /><path d="M20 112c22-16 38-8 56-20s36-10 68-4" fill="none" stroke="#FFFDF7" stroke-width="3.5" stroke-dasharray="2 8" stroke-linecap="round" /></svg>
            </view>
            <view class="ap-m-rec-main" :key="selectedRoute.id">
              <text class="ap-m-rec-title">{{ selectedRoute.name }}</text>
              <text class="ap-m-rec-meta">{{ selectedRoute.region }} · {{ selectedRoute.distanceKm }} km · 爬升 {{ selectedRoute.ascentM }} m · {{ selectedRoute.durationHours }} h</text>
              <view class="ap-m-tags"><text>{{ selectedRoute.difficulty }}</text><text>{{ selectedRoute.riskLevel }}风险</text><text>{{ selectedRoute.type }}</text></view>
            </view>
          </view>
          <text v-if="selectedRoute" class="ap-m-note">{{ selectedRoute.source.label }} · {{ selectedRoute.updatedAt }} 更新 · 置信度{{ selectedRoute.confidence }}</text>
          <text class="ap-m-note">示例路线仅供规划。出发前请向官方核实开放、预约和天气。</text>
        </view>
      </view>
    </view>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import { motionOff } from '@/services/motion';
import { onPageScroll, onHide, onShow } from '@dcloudio/uni-app';
import AppNav from '@/components/AppNav.vue';
import ExploreGlobe from '@/components/globe/ExploreGlobe.vue';
import PageShell from '@/components/ui/PageShell.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppButton from '@/components/ui/AppButton.vue';
import { getMeta, listRoutes } from '@/api';
import { navigateSafe, withQuery, startPlanning } from '@/services/nav';
import { consumeDirty } from '@/store/dirty';
import type { Route } from '@/types';

const version = ref('v0.0.3');
const routes = ref<Route[]>([]);
const selectedId = ref('');
const loading = ref(true);
const error = ref('');
const heroQuery = ref('');
const sending = ref(false);
const quietScene = ref(false);
const sceneStyle = ref('');
let driftAt = 0;
let unlock: ReturnType<typeof setTimeout> | undefined;
// 视差仅更新插画，不移动触摸画布，避免锚点命中偏移。
function parallax(x: number, y: number) {
  if (Date.now() - driftAt < 40 || motionOff()) return;
  driftAt = Date.now();
  sceneStyle.value = '--dx:' + x.toFixed(1) + 'px;--dy:' + y.toFixed(1) + 'px';
}
function drift(e: any) {
  // #ifdef H5
  if (!isMobile.value && Number.isFinite(e.clientX)) parallax(12 * (e.clientX / window.innerWidth - .5), 8 * (e.clientY / window.innerHeight - .5));
  // #endif
}
onPageScroll(({ scrollTop }) => { if (isMobile.value) parallax(0, -Math.min(5, scrollTop / 35)); });
onHide(() => { quietScene.value = true; });
onUnmounted(() => clearTimeout(unlock));
// 布局断点与底部导航保持一致，横竖屏切换时重新挂载对应画布。
const isMobile = ref(uni.getWindowInfo().windowWidth <= 900);
function syncLayout() {
  isMobile.value = uni.getWindowInfo().windowWidth <= 900;
}
onMounted(() => uni.onWindowResize(syncLayout));
onUnmounted(() => uni.offWindowResize(syncLayout));

const examples = [
  { label: '周末半日 · 新手', icon: 'calendar', text: '周末想在北京周边徒步半天，新手，预算 500', tone: 'lime' },
  { label: '越野跑 20km', icon: 'flag', text: '周末越野跑 20 公里，体能进阶，独行', tone: 'sky' },
  { label: '亲子轻徒步', icon: 'heart', text: '周末带孩子亲子轻徒步，家庭同行，半日', tone: 'yellow' },
  { label: '滑雪 2 日', icon: 'star', text: '周末滑雪两天，朋友同行，预算 1200', tone: 'paper' },
];
const homeFeatures = [
  { title: '路线规划', desc: '按条件匹配', icon: 'paperplane', url: '/pages/plan/plan', tone: 'lime' },
  { title: '装备清单', desc: '缺口与预算', icon: 'gear', url: '/pages/gear/gear', tone: 'peach' },
  { title: '足垫感知', desc: '步态与压力', icon: 'heart', url: '/pages/insole/insole', tone: 'soda' },
  { title: '行程复盘', desc: '计划 vs 实际', icon: 'flag', url: '/pages/trips/trips', tone: 'lemon' },
];

// ExploreGlobe 使用 [经度, 纬度] 顺序，这里把后端 {lat, lon} 转换后传入。
const globeRoutes = computed(() => routes.value.map((route) => ({
  id: route.id,
  center: [route.center.lon, route.center.lat] as [number, number],
  risk: route.riskLevel,
})));
const selectedRoute = computed(() => routes.value.find((route) => route.id === selectedId.value) || null);
// 仅展示路线档案，不能用列表顺序推断用户适合的方案。
const featured = computed(() => routes.value.slice(0, 3));

function onSelect(id: string): void {
  if (id) selectRoute(id);
}
function selectRoute(id: string): void {
  if (!id || id === selectedId.value) return;
  selectedId.value = id;
}
function go(url: string): void {
  navigateSafe(url);
}
function useExample(text: string): void {
  heroQuery.value = text;
  void goPlanQuery();
}
function goPlanQuery(): void {
  if (sending.value) return;
  sending.value = true;
  clearTimeout(unlock);
  unlock = setTimeout(() => { sending.value = false; }, 1600);
  startPlanning(heroQuery.value);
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
  navigateSafe(withQuery('/pages/route/detail', { id: selectedRoute.value.id }));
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
  } catch (err) {
    error.value = err instanceof Error ? err.message : '首页加载失败';
  } finally {
    loading.value = false;
  }
}

onMounted(() => { void load(); });
onShow(() => {
  sending.value = false;
  quietScene.value = false;
  if (consumeDirty('index')) void load();
  else if (loadedOnce && !routes.value.length) void load();
});
</script>

<style scoped>
.ap-home { position: relative; min-height: 100vh; padding-bottom: 28px; }
.ap-container { max-width: 1360px; margin: 0 auto; padding: 0 32px 32px; position: relative; z-index: 1; }
.ap-topnav { margin-bottom: 10px; }
.ap-topnav :deep(.app-nav) { padding: 0 4px; }

/* —— 桌面两栏 hero —— */
.ap-hero { display: grid; grid-template-columns: minmax(0, 46fr) minmax(0, 54fr); gap: 24px; align-items: start; padding-top: 14px; }
.ap-hero-left { display: flex; flex-direction: column; min-width: 0; padding-top: 24px; }
.ap-sticker {
  align-self: flex-start; display: inline-flex; align-items: center; gap: 7px; padding: 7px 13px 7px 10px;
  border-radius: 999px; background: #FFFDF7; border: 2px solid #14261C; box-shadow: 3px 3px 0 #14261C;
  font-size: 12.5px; font-weight: 700; color: #14261C; transform: rotate(-2deg);
}
.ap-sticker-em { color: #1D7A45; font-weight: 800; }
.ap-h1 { margin-top: 22px; font-weight: 800; color: #14261C; }
.ap-h1-line { display: block; font-size: clamp(48px, 4.8vw, 68px); line-height: 1.16; letter-spacing: .005em; font-weight: 800; }
.ap-h1-second { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
.ap-h1-box {
  display: inline-block; background: #C6F36B; border: 2.5px solid #14261C; border-radius: 18px;
  padding: 0 12px 2px; box-shadow: 4px 4px 0 #14261C; transform: rotate(-1.5deg); margin-right: 6px;
}
.ap-h1-squig { position: relative; display: inline-block; color: #FF6B3A; }
.ap-h1-squig svg { position: absolute; left: 0; right: 0; bottom: -8px; width: 100%; height: 12px; overflow: visible; }
.ap-sub { display: block; margin-top: 26px; max-width: 520px; font-size: 15.5px; line-height: 1.85; color: #3E5346; font-weight: 600; }

.ap-ask {
  margin-top: 24px; width: 100%; max-width: 590px; min-height: 64px; border-radius: 999px; background: #FFFDF7;
  border: 2.5px solid #14261C; box-shadow: 5px 5px 0 #14261C; display: flex; align-items: center; gap: 10px; padding: 6px 8px 6px 14px;
}
.ap-ask-spark { width: 38px; height: 38px; border-radius: 50%; background: #FFD43B; border: 2px solid #14261C; display: flex; align-items: center; justify-content: center; flex: none; }
.ap-ask-input { flex: 1; min-width: 0; border: 0; outline: none; background: transparent; font-size: 13.5px; font-weight: 600; color: #14261C; }
.ap-go {
  flex: none; height: 48px; padding: 0 18px; border-radius: 999px; background: #FF6B3A; border: 2px solid #14261C;
  display: flex; align-items: center; gap: 6px; font-size: 14.5px; font-weight: 800; color: #14261C;
  box-shadow: 2px 2px 0 #14261C; cursor: pointer; white-space: nowrap;
}
.ap-go:active { transform: translate(1px, 1px); box-shadow: 1px 1px 0 #14261C; }
.ap-go-round { width: 40px; height: 40px; padding: 0; justify-content: center; border-radius: 50%; }
.ap-examples { margin-top: 15px; display: flex; gap: 8px; flex-wrap: wrap; }
.ap-example {
  padding: 7px 12px; border-radius: 999px; border: 2px solid #14261C; font-size: 12px; font-weight: 700;
  background: #FFFDF7; color: #14261C; box-shadow: 2px 2px 0 #14261C; cursor: pointer; white-space: nowrap;
}
.ap-example.lime { background: #C6F36B; }
.ap-example.sky { background: #8AD6F0; }
.ap-example.yellow { background: #FFD43B; }
.ap-example:active { transform: translate(1px, 1px); box-shadow: 1px 1px 0 #14261C; }

.ap-feats { margin-top: 26px; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; max-width: 590px; }
.ap-feat {
  padding: 12px 10px 11px; border-radius: 18px; border: 2px solid #14261C; box-shadow: 3px 3px 0 #14261C;
  background: #E9F9D3; cursor: pointer; display: flex; flex-direction: column; gap: 2px; min-width: 0;
}
.ap-feat.peach { background: #FFE9DF; }
.ap-feat.soda { background: #DFF3FA; }
.ap-feat.lemon { background: #FFF3C2; }
.ap-feat:active { transform: translate(1px, 1px); box-shadow: 1px 1px 0 #14261C; }
.ap-feat-title { margin-top: 7px; font-size: 14px; font-weight: 750; color: #14261C; }
.ap-feat-desc { font-size: 12px; color: #58695D; font-weight: 600; }
/* —— 右侧天空舞台 —— */
.ap-hero-right { min-width: 0; }
.ap-stage {
  position: relative; width: 100%; max-width: 706px; height: 508px; margin-left: auto;
  border-radius: 36px; border: 2.5px solid #14261C; box-shadow: var(--pop-hero);
  overflow: hidden; background: #BFE9F7;
}
.ap-scene { position: absolute; inset: 0; width: 100%; height: 100%; z-index: 1; pointer-events: none; }
.ap-globe-layer { position: absolute; inset: 0; z-index: 2; }
.ap-stage-state { position: absolute; inset: 16px; z-index: 3; }
.ap-route-strip {
  max-width: 706px; margin: 18px 0 0 auto; padding: 14px 16px; border-radius: 24px; background: #FFFDF7;
  border: 2px solid #14261C; box-shadow: 4px 4px 0 #14261C; display: flex; align-items: center; gap: 14px; flex-wrap: wrap;
}
.ap-route-main { display: flex; flex-direction: column; gap: 2px; min-width: 0; flex: 1 1 300px; }
.ap-route-k { font-family: var(--he-font-mono); font-size: 10px; font-weight: 700; letter-spacing: .1em; color: #1D7A45; }
.ap-route-strip .hud-name { font-size: 19px; font-weight: 800; color: #14261C; line-height: 1.3; }
.ap-route-meta { font-size: 11px; color: #58695D; font-weight: 600; line-height: 1.5; }
.ap-route-actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }

.ap-plans { margin-top: 16px; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; max-width: 706px; margin-left: auto; }
.ap-plan {
  border: 2px solid #14261C; border-radius: 22px; padding: 12px 14px; box-shadow: 4px 4px 0 #14261C;
  background: #FFFDF7; cursor: pointer; min-width: 0;
}
.ap-plan.chosen { background: #C6F36B; }
.ap-plan:active { transform: translate(1px, 1px); box-shadow: 2px 2px 0 #14261C; }
.ap-plan-top { display: flex; justify-content: space-between; align-items: center; font-size: 14px; font-weight: 750; color: #14261C; }
.ap-plan-name { display: block; margin-top: 5px; font-size: 12px; font-weight: 700; color: #2F4438; }

/* —— 手机首页 —— */
.ap-mobile { display: flex; flex-direction: column; gap: 11px; padding-top: 4px; }
.ap-m-title { font-size: 30px; font-weight: 800; color: #14261C; line-height: 1.2; display: flex; align-items: baseline; flex-wrap: wrap; }
.ap-m-em { color: #FF6B3A; position: relative; margin: 0 2px; text-decoration: underline; text-decoration-color: #FF6B3A; text-decoration-thickness: 4px; text-underline-offset: 5px; text-decoration-style: wavy; }
.ap-m-stage {
  position: relative; height: 280px; border-radius: 26px; border: 2.5px solid #14261C; box-shadow: 5px 5px 0 #14261C;
  overflow: hidden; background: #BFE9F7;
}
.ap-m-ask {
  margin-top: 2px; height: 54px; border-radius: 999px; background: #FFFDF7; border: 2px solid #14261C; box-shadow: 4px 4px 0 #14261C;
  display: flex; align-items: center; gap: 8px; padding: 0 6px 0 7px;
}
.ap-m-ask .ap-ask-spark { width: 36px; height: 36px; }
.ap-m-ask .ap-ask-input { font-size: 12px; }
.ap-m-chips { display: flex; gap: 6px; flex-wrap:wrap; padding-bottom: 2px; }
.ap-m-chip { padding: 5px 10px; border-radius: 999px; border: 2px solid #14261C; font-size: 10.5px; font-weight: 700; background: #FFFDF7; white-space: nowrap; box-shadow: 2px 2px 0 #14261C; }
.ap-m-chip.lime { background: #C6F36B; }
.ap-m-chip.sky { background: #8AD6F0; }
.ap-m-chip.yellow { background: #FFD43B; }
.ap-m-rec {
  display: flex; align-items: center; gap: 10px; padding: 10px; border-radius: 22px; background: #FFFDF7;
  border: 2px solid #14261C; box-shadow: 4px 4px 0 #14261C; cursor: pointer;
}
.ap-m-thumb { width: 80px; height: 68px; border-radius: 14px; overflow: hidden; border: 2px solid #14261C; flex: none; }
.ap-m-thumb svg { width: 100%; height: 100%; display: block; }
.ap-m-rec-main { min-width: 0; flex: 1; display: flex; flex-direction: column; }
.ap-m-rec-title { font-size: 14px; font-weight: 800; color: #14261C; overflow-wrap: anywhere; }
.ap-m-rec-meta { margin-top: 3px; font-size: 12px; color: #58695D; font-weight: 600; }
.ap-m-tags { margin-top: 6px; display: flex; gap: 4px; flex-wrap: wrap; }
.ap-m-tags text { font-size: 11px; font-weight: 700; padding: 2px 6px; border-radius: 6px; border: 1.5px solid #14261C; background: #F6F1E3; color: #14261C; }
.ap-m-tags text:first-child { background: #C6F36B; }
.ap-m-note { font-size: 12px; line-height: 1.6; color: #58695D; text-align: center; padding: 0 6px; }

/* —— 响应式 —— */
@media (max-width: 1180px) {
  .ap-h1-line { font-size: 4.4vw; }
  .ap-stage { height: 440px; }
}
@media (max-width: 900px) {
  .ap-container { padding: 0 14px calc(100px + env(safe-area-inset-bottom)); }
  .ap-topnav { margin-bottom: 4px; }
  .ap-hero { display: block; }
}
@media (prefers-reduced-motion: reduce) {
  .ap-example, .ap-feat, .ap-plan, .ap-go { transition: none !important; }
}
.ap-ask, .ap-m-ask { transition: transform .22s var(--pop-enter),box-shadow .22s; }
.ap-ask:focus-within, .ap-m-ask:focus-within { transform:scale(1.012); box-shadow:0 0 0 5px #99CA8266, 4px 4px 0 #14261C; }
.query-clear { min-width:32px; height:42px; display:grid; place-items:center; cursor:pointer; }
.ap-go.ready { background:var(--he-accent); }
.ap-go.sending { opacity:.72; pointer-events:none; }
.ap-example { display:inline-flex; gap:6px; align-items:center; box-shadow:none; border:1px solid #78917B; min-height:36px; }
.ap-example.lime { background:#EAF8CE; }
.ap-example.sky { background:#DEEFF8; }
.ap-example.yellow { background:#FFF0BD; }
.ap-feat { padding:16px 12px; border:1.5px solid #486349; box-shadow:var(--pop-action); }
.ap-feat-title { margin-top:12px; font-size:15px; }
.ap-plan:not(.chosen) { box-shadow:none; border:1px solid #A9B8A1; }
.ap-route-main,.ap-m-rec-main { animation:trail-in .26s var(--pop-enter); }
.ap-m-chip { justify-content:center; min-height:40px; font-size:12px; padding:6px 8px; }
.ap-m-chips { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); }
.ap-m-ask .ap-ask-input { font-size:14px; }
.ap-m-rec-meta { line-height:1.65; font-size:12px; }
@media (min-width:600px) and (max-width:900px) {
  .ap-mobile { max-width:680px; margin:auto; }
  .ap-m-stage { height:360px; }
}
@media (max-width:1100px) and (min-width:901px) {
  .ap-feats { grid-template-columns:1fr 1fr; }
  .ap-examples { display:grid; grid-template-columns:1fr 1fr; }
}
@keyframes glide-cloud { 50% { transform:translateX(24px); } }
@keyframes light-sun { 50% { transform:scale(1.045); } }
@keyframes trace { to { stroke-dashoffset:-65; } }
.cloud-near { animation:glide-cloud 18s ease-in-out infinite; }
.cloud-far { animation:glide-cloud 29s ease-in-out infinite reverse; }
.sun { transform-origin:center; transform-box:fill-box; animation:light-sun 14s ease-in-out infinite; }
.hill { transform:translate(calc(var(--dx,0px) * .5),calc(var(--dy,0px) * .5)); transition:transform .5s ease-out; }
.hill.front { transform:translate(var(--dx,0px),var(--dy,0px)); }
.trail-dash { animation:trace 18s linear infinite; }
.quiet .ap-scene * { animation-play-state:paused; }
@media (prefers-reduced-motion:reduce) { .ap-scene * { animation:none; transform:none; } }
</style>
