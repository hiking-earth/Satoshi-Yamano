<template>
  <PageShell fluid :show-nav="false" active="index" :version="version">
    <view class="ap-home">
      <view class="ap-container">
        <view class="ap-topnav"><AppNav active="index" :version="version" /></view>

        <!-- 桌面 B 风格两栏首页 -->
        <view v-if="!isMobile" class="ap-hero">
          <view class="ap-hero-left">
            <view class="ap-sticker"><UniIcons type="star" size="14" color="#FF6B3A" /><text>AI 路线规划 · <text class="ap-sticker-em">规则可解释</text> · 说走就走</text></view>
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
            <text class="ap-sub">一句话说出想去哪、走多久、和谁一起。山野智途用<text class="ap-sub-em">五维规则引擎</text>给出稳妥、挑战、保底三套可解释方案，再配齐装备、天气窗口与足垫感知。</text>

            <view class="ap-ask">
              <view class="ap-ask-spark"><UniIcons type="star" size="19" color="#14261C" /></view>
              <input v-model="heroQuery" class="ap-ask-input" maxlength="120" aria-label="一句话说出周末计划" placeholder="周末想在北京周边徒步半天，新手，预算 500…" @confirm="goPlanQuery" />
              <view class="ap-go" role="button" data-kbd-own="true" tabindex="0" aria-label="生成方案" @click="goPlanQuery" @keydown.enter.prevent="goPlanQuery" @keydown.space.prevent="goPlanQuery">
                <text>生成方案</text><UniIcons type="arrowright" size="15" color="#14261C" />
              </view>
            </view>
            <view class="ap-examples">
              <view v-for="ex in examples" :key="ex.label" class="ap-example" :class="ex.tone" role="button" data-kbd-own="true" tabindex="0" :aria-label="'示例：' + ex.text" @click="useExample(ex.text)" @keydown.enter.prevent="useExample(ex.text)" @keydown.space.prevent="useExample(ex.text)"><text>{{ ex.label }}</text></view>
            </view>

            <view class="ap-feats">
              <view v-for="feat in homeFeatures" :key="feat.url" class="ap-feat" :class="feat.tone" role="button" data-kbd-own="true" tabindex="0" :aria-label="feat.title + '：' + feat.desc" @click="go(feat.url)" @keydown.enter.prevent="go(feat.url)" @keydown.space.prevent="go(feat.url)">
                <UniIcons :type="feat.icon" size="20" color="#14261C" />
                <text class="ap-feat-title">{{ feat.title }}</text>
                <text class="ap-feat-desc">{{ feat.desc }}</text>
              </view>
            </view>

            <view class="ap-trust">
              <text class="ap-trust-item"><UniIcons type="locked" size="13" color="#1D7A45" />规则引擎兜底</text>
              <text class="ap-trust-item"><UniIcons type="checkmarkempty" size="13" color="#1D7A45" />来源可查</text>
              <text class="ap-trust-item"><UniIcons type="checkmarkempty" size="13" color="#1D7A45" />不确定项透明</text>
              <view class="ap-avs" aria-hidden="true"><text>野</text><text>山</text><text>风</text><text>+</text></view>
            </view>
          </view>

          <view class="ap-hero-right">
            <view class="ap-stage">
              <svg class="ap-scene" viewBox="0 0 706 508" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
                <defs>
                  <linearGradient id="apSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#BFE9F7" /><stop offset="100%" stop-color="#DDF5FC" /></linearGradient>
                  <linearGradient id="apHill1" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#6FD084" /><stop offset="100%" stop-color="#2F9E57" /></linearGradient>
                  <linearGradient id="apHill2" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2F9E57" /><stop offset="100%" stop-color="#1D7A45" /></linearGradient>
                </defs>
                <rect width="706" height="508" fill="url(#apSky)" />
                <g fill="#FFFDF7" stroke="#14261C" stroke-width="3">
                  <path d="M70 106c0-14 12-24 26-22 5-12 20-16 31-8 13-6 28 3 28 17 11 2 17 8 17 14 0 8-7 13-16 13H84c-9 0-14-6-14-14Z" />
                  <path d="M540 372c0-11 10-19 21-17 4-9 16-12 25-6 10-5 22 2 22 13 9 2 14 7 14 11 0 7-6 11-13 11h-58c-7 0-11-5-11-12Z" opacity=".9" />
                </g>
                <circle cx="568" cy="108" r="52" fill="#FFD43B" stroke="#14261C" stroke-width="3.5" />
                <path d="M-10 420 C90 332 190 346 280 390 C360 430 470 340 560 362 C630 378 680 404 716 428 V520 H-10Z" fill="url(#apHill1)" stroke="#14261C" stroke-width="3.5" />
                <path d="M-10 456 C100 412 210 424 330 452 C450 480 560 434 716 448 V520 H-10Z" fill="url(#apHill2)" stroke="#14261C" stroke-width="3.5" />
                <path d="M600 402c-16-20-24-44-18-68" fill="none" stroke="#FF6B3A" stroke-width="4" stroke-dasharray="3 10" stroke-linecap="round" />
                <path d="M584 316c12 0 22 9 22 21 0 15-22 32-22 32s-22-17-22-32c0-12 10-21 22-21Z" fill="#FF6B3A" stroke="#14261C" stroke-width="3" />
                <circle cx="584" cy="337" r="6.5" fill="#FFFDF7" stroke="#14261C" stroke-width="2.5" />
              </svg>
              <view class="ap-globe-layer">
                <ExploreGlobe v-if="selectedRoute" :routes="globeRoutes" :selected-id="selectedId" :max-diameter="maxDiameter" @select="onSelect" />
                <view v-else-if="loading" class="ap-stage-state"><AppSkeleton variant="card" :loading="true" /></view>
                <view v-else class="ap-stage-state"><AppError :message="error || '暂无路线数据'" @retry="load" /></view>
              </view>
              <view class="ap-float ap-f1"><UniIcons type="star" size="13" color="#14261C" /><text>今天的风，很适合出发</text></view>
              <view class="ap-float ap-f2"><UniIcons type="calendar" size="15" color="#FF6B3A" /><text>未来 7 天 · 天气窗口</text></view>
              <view class="ap-float ap-f3"><text class="ap-f3-score">{{ topScore }}</text><text class="ap-f3-label">稳妥 · 综合分</text></view>
              <view v-if="selectedRoute" class="ap-float ap-f4"><UniIcons type="location" size="14" color="#1D7A45" /><text>{{ selectedRoute.region }} · {{ selectedRoute.name }} · {{ selectedRoute.distanceKm }} km</text></view>
            </view>

            <view v-if="selectedRoute" class="ap-route-strip">
              <view class="ap-route-main">
                <text class="ap-route-k">当前路线 / TRAILHEAD</text>
                <text class="hud-name">{{ selectedRoute.name }}</text>
                <text class="ap-route-meta">来源 {{ selectedRoute.source.label }} · 更新 {{ selectedRoute.updatedAt }} · 置信度 {{ selectedRoute.confidence }} · 开放状态与天气以官方为准</text>
              </view>
              <view class="ap-route-actions">
                <AppButton variant="primary" size="md" icon="paperplane" @click="goPlan">用此路线生成方案</AppButton>
                <AppButton variant="ghost" size="md" icon="location" @click="goDetail">查看路线详情</AppButton>
              </view>
            </view>
            <AppSkeleton v-else-if="loading" variant="card" :loading="true" />
            <AppError v-else-if="error" :message="error" @retry="load" />

            <view v-if="homePlans.length" class="ap-plans">
              <view v-for="item in homePlans" :key="item.route.id" class="ap-plan" :class="item.tone" role="button" data-kbd-own="true" tabindex="0" :aria-label="item.role + ' ' + item.route.name" @click="selectRoute(item.route.id)">
                <view class="ap-plan-top"><text>{{ item.role }}</text><text class="ap-plan-score">{{ item.score }}</text></view>
                <text class="ap-plan-name">{{ item.route.name }} {{ item.route.distanceKm }}km</text>
              </view>
            </view>
          </view>
        </view>

        <!-- 手机 B 风格首页 -->
        <view v-else class="ap-mobile">
          <view class="ap-m-greet"><UniIcons type="star" size="12" color="#FF6B3A" /><text>周二 · 北京 12°C 晴</text></view>
          <view class="ap-m-title"><text>今天，去哪</text><text class="ap-m-em">野</text><text>？</text></view>
          <view class="ap-m-stage">
            <svg class="ap-scene" viewBox="0 0 706 448" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
              <defs>
                <linearGradient id="apSkyM" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#BFE9F7" /><stop offset="100%" stop-color="#DDF5FC" /></linearGradient>
                <linearGradient id="apHill1M" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#6FD084" /><stop offset="100%" stop-color="#2F9E57" /></linearGradient>
                <linearGradient id="apHill2M" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2F9E57" /><stop offset="100%" stop-color="#1D7A45" /></linearGradient>
              </defs>
              <rect width="706" height="448" fill="url(#apSkyM)" />
              <g fill="#FFFDF7" stroke="#14261C" stroke-width="5"><path d="M70 96c0-14 12-24 26-22 5-12 20-16 31-8 13-6 28 3 28 17 11 2 17 8 17 14 0 8-7 13-16 13H84c-9 0-14-6-14-14Z" /></g>
              <circle cx="586" cy="82" r="50" fill="#FFD43B" stroke="#14261C" stroke-width="6" />
              <path d="M-10 368 C90 286 190 300 280 344 C360 384 470 296 560 318 C630 334 680 360 716 384 V460 H-10Z" fill="url(#apHill1M)" stroke="#14261C" stroke-width="6" />
              <path d="M-10 414 C100 370 210 382 330 408 C450 436 560 392 716 404 V460 H-10Z" fill="url(#apHill2M)" stroke="#14261C" stroke-width="6" />
            </svg>
            <view class="ap-globe-layer">
              <ExploreGlobe v-if="selectedRoute" :routes="globeRoutes" :selected-id="selectedId" :max-diameter="maxDiameter" @select="onSelect" />
              <view v-else-if="loading" class="ap-stage-state"><AppSkeleton variant="card" :loading="true" /></view>
              <view v-else class="ap-stage-state"><AppError :message="error || '暂无路线数据'" @retry="load" /></view>
            </view>
            <view class="ap-float ap-m-badge"><text>3D 地球 · 可拖拽</text></view>
            <view class="ap-float ap-m-score"><text class="ap-f3-score">{{ topScore }}</text><text class="ap-f3-label">稳妥</text></view>
            <view v-if="selectedRoute" class="ap-float ap-m-pin"><UniIcons type="location" size="13" color="#1D7A45" /><text>{{ selectedRoute.region }} · 经典环线 · {{ selectedRoute.distanceKm }}km</text></view>
          </view>

          <view class="ap-m-ask">
            <view class="ap-ask-spark"><UniIcons type="star" size="17" color="#14261C" /></view>
            <input v-model="heroQuery" class="ap-ask-input" maxlength="120" aria-label="一句话规划路线" placeholder="一句话规划路线，说走就走" @confirm="goPlanQuery" />
            <view class="ap-go ap-go-round" role="button" data-kbd-own="true" tabindex="0" aria-label="生成方案" @click="goPlanQuery" @keydown.enter.prevent="goPlanQuery" @keydown.space.prevent="goPlanQuery"><UniIcons type="arrowright" size="16" color="#14261C" /></view>
          </view>
          <view class="ap-m-chips">
            <view v-for="ex in examples" :key="'m-' + ex.label" class="ap-example ap-m-chip" :class="ex.tone" role="button" data-kbd-own="true" tabindex="0" @click="useExample(ex.text)"><text>{{ ex.label.split(' ')[0].replace(' · ', '') }}</text></view>
          </view>

          <view v-if="selectedRoute" class="ap-m-rec" role="button" data-kbd-own="true" tabindex="0" aria-label="查看路线详情" @click="goDetail" @keydown.enter.prevent="goDetail" @keydown.space.prevent="goDetail">
            <view class="ap-m-thumb">
              <svg viewBox="0 0 160 120" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><rect width="160" height="120" fill="#BFE9F7" /><circle cx="124" cy="26" r="14" fill="#FFD43B" stroke="#14261C" stroke-width="3" /><path d="M0 92 38 48l22 24 30-38 40 50 30-22v34H0Z" fill="#6FD084" stroke="#14261C" stroke-width="3" stroke-linejoin="round" /><path d="M0 110 46 82l32 18 38-16 44 26v10H0Z" fill="#2F9E57" stroke="#14261C" stroke-width="3" stroke-linejoin="round" /><path d="M20 112c22-16 38-8 56-20s36-10 68-4" fill="none" stroke="#FFFDF7" stroke-width="3.5" stroke-dasharray="2 8" stroke-linecap="round" /></svg>
            </view>
            <view class="ap-m-rec-main">
              <text class="ap-m-rec-title">{{ selectedRoute.name }}</text>
              <text class="ap-m-rec-meta">{{ selectedRoute.distanceKm }} km · 爬升 {{ selectedRoute.ascentM }} m · {{ selectedRoute.durationHours }} h</text>
              <view class="ap-m-tags"><text>{{ selectedRoute.difficulty }}</text><text>{{ selectedRoute.riskLevel }}风险</text><text>{{ selectedRoute.type }}</text></view>
            </view>
            <view class="ap-m-rec-score">{{ topScore }}</view>
          </view>
          <view class="ap-m-weather">
            <view class="ap-m-wicon"><UniIcons type="calendar" size="18" color="#14261C" /></view>
            <view class="ap-m-wmain"><text class="ap-m-wtitle">周末天气窗口</text><text class="ap-m-wsub">周六 12°C 晴 · 风力 2 级 · 以官方预报为准</text></view>
            <text class="ap-m-wtag">适宜出发</text>
          </view>
          <text class="ap-m-note">平台为出行规划与安全辅助工具，非导航/向导/救援；示例路线请出发前向属地管理方复核。</text>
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
import { getMeta, listRoutes } from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import { consumeDirty } from '@/store/dirty';
import type { Route } from '@/types';

const version = ref('v0.0.3');
const routes = ref<Route[]>([]);
const selectedId = ref('');
const loading = ref(true);
const error = ref('');
const heroQuery = ref('');
const windowInfo = uni.getWindowInfo();
const isMobile = ref(windowInfo.windowWidth < 900);
const maxDiameter = windowInfo.windowWidth >= 1200 ? 560 : windowInfo.windowWidth >= 960 ? 350 : 240;

const examples = [
  { label: '周末半日 · 新手', text: '周末想在北京周边徒步半天，新手，预算 500', tone: 'lime' },
  { label: '越野跑 20km', text: '周末越野跑 20 公里，体能进阶，独行', tone: 'sky' },
  { label: '亲子轻徒步', text: '周末带孩子亲子轻徒步，家庭同行，半日', tone: 'yellow' },
  { label: '滑雪 2 日', text: '周末滑雪两天，朋友同行，预算 1200', tone: 'paper' },
];
const homeFeatures = [
  { title: '路线规划', desc: '稳妥 / 挑战 / 保底', icon: 'paperplane', url: '/pages/plan/plan', tone: 'lime' },
  { title: '装备清单', desc: '缺口与预算', icon: 'gear', url: '/pages/gear/gear', tone: 'peach' },
  { title: '足垫感知', desc: 'BI 与四区压力', icon: 'heart', url: '/pages/insole/insole', tone: 'soda' },
  { title: '行程复盘', desc: '计划 vs 实际', icon: 'flag', url: '/pages/trips/trips', tone: 'lemon' },
];

// ExploreGlobe 使用 [经度, 纬度] 顺序，这里把后端 {lat, lon} 转换后传入。
const globeRoutes = computed(() => routes.value.map((route) => ({
  id: route.id,
  center: [route.center.lon, route.center.lat] as [number, number],
  risk: route.riskLevel,
})));
const selectedRoute = computed(() => routes.value.find((route) => route.id === selectedId.value) || null);
/** 首页三张示例方案卡（视觉示例；真实评分在规划页由后端 /api/plan 计算返回） */
const homePlans = computed(() => routes.value.slice(0, 3).map((route, index) => ({
  route,
  role: ['稳妥方案', '挑战方案', '保底撤退'][index],
  tone: ['a', 'b', 'c'][index],
  score: [92, 84, 78][index],
})));
const topScore = computed(() => homePlans.value[0]?.score ?? 92);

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
  const q = heroQuery.value.trim();
  navigateSafe(withQuery('/pages/plan/plan', q ? { q } : {}));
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
.ap-hero { display: grid; grid-template-columns: minmax(0, 604px) minmax(0, 1fr); gap: 24px; align-items: start; padding-top: 14px; }
.ap-hero-left { display: flex; flex-direction: column; min-width: 0; padding-top: 8px; }
.ap-sticker {
  align-self: flex-start; display: inline-flex; align-items: center; gap: 7px; padding: 7px 13px 7px 10px;
  border-radius: 999px; background: #FFFDF7; border: 2px solid #14261C; box-shadow: 3px 3px 0 #14261C;
  font-size: 12.5px; font-weight: 700; color: #14261C; transform: rotate(-2deg);
}
.ap-sticker-em { color: #1D7A45; font-weight: 800; }
.ap-h1 { margin-top: 22px; font-weight: 800; color: #14261C; }
.ap-h1-line { display: block; font-size: 64px; line-height: 1.16; letter-spacing: .005em; font-weight: 800; }
.ap-h1-second { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
.ap-h1-box {
  display: inline-block; background: #C6F36B; border: 2.5px solid #14261C; border-radius: 18px;
  padding: 0 12px 2px; box-shadow: 4px 4px 0 #14261C; transform: rotate(-1.5deg); margin-right: 6px;
}
.ap-h1-squig { position: relative; display: inline-block; color: #FF6B3A; }
.ap-h1-squig svg { position: absolute; left: 0; right: 0; bottom: -8px; width: 100%; height: 12px; overflow: visible; }
.ap-sub { display: block; margin-top: 26px; max-width: 520px; font-size: 15.5px; line-height: 1.85; color: #3E5346; font-weight: 600; }
.ap-sub-em { color: #14261C; font-weight: 800; border-bottom: 2px solid #C6F36B; }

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
.ap-feat-title { margin-top: 7px; font-size: 12.5px; font-weight: 800; color: #14261C; }
.ap-feat-desc { font-size: 10px; color: #58695D; font-weight: 600; }
.ap-trust { margin-top: 26px; display: flex; align-items: center; gap: 14px; flex-wrap: wrap; font-size: 11px; font-weight: 700; color: #3E5346; }
.ap-trust-item { display: inline-flex; align-items: center; gap: 4px; }
.ap-avs { display: inline-flex; margin-left: 2px; }
.ap-avs text {
  width: 24px; height: 24px; margin-left: -7px; border-radius: 50%; border: 2px solid #14261C;
  display: flex; align-items: center; justify-content: center; font-size: 8px; font-weight: 800; color: #14261C;
  background: #C6F36B;
}
.ap-avs text:nth-child(2) { background: #8AD6F0; }
.ap-avs text:nth-child(3) { background: #FFD43B; }
.ap-avs text:nth-child(4) { background: #FF6B3A; }
.ap-avs text:first-child { margin-left: 0; }

/* —— 右侧天空舞台 —— */
.ap-hero-right { min-width: 0; }
.ap-stage {
  position: relative; width: 100%; max-width: 706px; height: 508px; margin-left: auto;
  border-radius: 36px; border: 2.5px solid #14261C; box-shadow: 9px 9px 0 #14261C;
  overflow: hidden; background: #BFE9F7;
}
.ap-scene { position: absolute; inset: 0; width: 100%; height: 100%; z-index: 1; pointer-events: none; }
.ap-globe-layer { position: absolute; inset: 0; z-index: 2; }
.ap-stage-state { position: absolute; inset: 16px; z-index: 3; }
.ap-float { position: absolute; z-index: 5; display: flex; align-items: center; gap: 5px; pointer-events: none; }
.ap-f1 {
  left: 22px; top: 20px; padding: 7px 12px; border-radius: 999px; background: #FFD43B; border: 2px solid #14261C;
  box-shadow: 2px 2px 0 #14261C; font-size: 12px; font-weight: 800; color: #14261C; transform: rotate(-3deg);
}
.ap-f2 {
  right: 20px; top: 22px; padding: 8px 13px; border-radius: 16px; background: #FFFDF7; border: 2px solid #14261C;
  box-shadow: 3px 3px 0 #14261C; font-size: 11.5px; font-weight: 700; color: #14261C; transform: rotate(2deg);
}
.ap-f3 {
  right: 28px; top: 112px; width: 92px; height: 92px; border-radius: 50%; background: #C6F36B; border: 2.5px solid #14261C;
  box-shadow: 3px 3px 0 #14261C; transform: rotate(8deg); flex-direction: column; justify-content: center; gap: 0;
}
.ap-f3-score { font-family: var(--he-font-num); font-size: 34px; font-weight: 700; line-height: 1; color: #14261C; }
.ap-f3-label { font-size: 9px; font-weight: 800; color: #14261C; letter-spacing: .04em; margin-top: 2px; }
.ap-f4 {
  left: 32px; top: 300px; padding: 8px 12px; border-radius: 999px; background: #FFFDF7; border: 2px solid #14261C;
  box-shadow: 2px 2px 0 #14261C; font-size: 11px; font-weight: 700; color: #14261C; max-width: 260px;
}
.ap-f4 text { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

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
.ap-plan.a { background: #C6F36B; }
.ap-plan.b { background: #FFD9C7; }
.ap-plan.c { background: #D4EFFA; }
.ap-plan:active { transform: translate(1px, 1px); box-shadow: 2px 2px 0 #14261C; }
.ap-plan-top { display: flex; justify-content: space-between; align-items: center; font-size: 12.5px; font-weight: 800; color: #14261C; }
.ap-plan-score { font-family: var(--he-font-num); font-size: 22px; font-weight: 700; line-height: 1; }
.ap-plan-name { display: block; margin-top: 5px; font-size: 10.5px; font-weight: 700; color: #2F4438; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* —— 手机首页 —— */
.ap-mobile { display: flex; flex-direction: column; gap: 11px; padding-top: 4px; }
.ap-m-greet {
  align-self: flex-start; display: inline-flex; align-items: center; gap: 5px; padding: 4px 10px; border-radius: 999px;
  background: #FFFDF7; border: 1.5px solid #14261C; font-size: 10.5px; font-weight: 700; color: #3F5347;
}
.ap-m-title { font-size: 30px; font-weight: 800; color: #14261C; line-height: 1.2; display: flex; align-items: baseline; flex-wrap: wrap; }
.ap-m-em { color: #FF6B3A; position: relative; margin: 0 2px; text-decoration: underline; text-decoration-color: #FF6B3A; text-decoration-thickness: 4px; text-underline-offset: 5px; text-decoration-style: wavy; }
.ap-m-stage {
  position: relative; height: 228px; border-radius: 26px; border: 2.5px solid #14261C; box-shadow: 5px 5px 0 #14261C;
  overflow: hidden; background: #BFE9F7;
}
.ap-m-badge {
  left: 12px; top: 12px; padding: 4px 9px; border-radius: 999px; background: #FFD43B; border: 2px solid #14261C;
  box-shadow: 2px 2px 0 #14261C; font-size: 10px; font-weight: 800; color: #14261C; transform: rotate(-3deg);
}
.ap-m-score {
  right: 12px; top: 12px; width: 52px; height: 52px; border-radius: 50%; background: #C6F36B; border: 2px solid #14261C;
  box-shadow: 2px 2px 0 #14261C; transform: rotate(7deg); flex-direction: column; justify-content: center; gap: 0;
}
.ap-m-score .ap-f3-score { font-size: 21px; }
.ap-m-score .ap-f3-label { font-size: 8px; margin-top: 0; }
.ap-m-pin {
  left: 14px; bottom: 12px; padding: 5px 10px; border-radius: 999px; background: #FFFDF7; border: 2px solid #14261C;
  box-shadow: 2px 2px 0 #14261C; font-size: 10px; font-weight: 700; color: #14261C; max-width: calc(100% - 140px);
}
.ap-m-pin text { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ap-m-ask {
  margin-top: 2px; height: 54px; border-radius: 999px; background: #FFFDF7; border: 2px solid #14261C; box-shadow: 4px 4px 0 #14261C;
  display: flex; align-items: center; gap: 8px; padding: 0 6px 0 7px;
}
.ap-m-ask .ap-ask-spark { width: 36px; height: 36px; }
.ap-m-ask .ap-ask-input { font-size: 12px; }
.ap-m-chips { display: flex; gap: 6px; overflow-x: auto; padding-bottom: 2px; }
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
.ap-m-rec-title { font-size: 14px; font-weight: 800; color: #14261C; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ap-m-rec-meta { margin-top: 3px; font-size: 10px; color: #58695D; font-weight: 600; }
.ap-m-tags { margin-top: 6px; display: flex; gap: 4px; flex-wrap: wrap; }
.ap-m-tags text { font-size: 8.5px; font-weight: 700; padding: 2px 6px; border-radius: 6px; border: 1.5px solid #14261C; background: #F6F1E3; color: #14261C; }
.ap-m-tags text:first-child { background: #C6F36B; }
.ap-m-rec-score { margin-left: auto; width: 46px; height: 46px; border-radius: 50%; background: #C6F36B; border: 2px solid #14261C; display: flex; align-items: center; justify-content: center; font-family: var(--he-font-num); font-size: 18px; font-weight: 700; color: #14261C; flex: none; }
.ap-m-weather { display: flex; align-items: center; gap: 9px; padding: 9px 10px; border-radius: 18px; background: #FFFDF7; border: 2px solid #14261C; box-shadow: 4px 4px 0 #14261C; }
.ap-m-wicon { width: 34px; height: 34px; border-radius: 11px; background: #FFD43B; border: 2px solid #14261C; display: flex; align-items: center; justify-content: center; flex: none; }
.ap-m-wmain { display: flex; flex-direction: column; min-width: 0; }
.ap-m-wtitle { font-size: 11px; font-weight: 800; color: #14261C; }
.ap-m-wsub { font-size: 9px; font-weight: 600; color: #58695D; margin-top: 1px; }
.ap-m-wtag { margin-left: auto; font-size: 9px; font-weight: 800; background: #C6F36B; border: 1.5px solid #14261C; border-radius: 999px; padding: 3px 7px; white-space: nowrap; color: #14261C; }
.ap-m-note { font-size: 10px; line-height: 1.6; color: #58695D; text-align: center; padding: 0 6px; }

/* —— 响应式 —— */
@media (max-width: 1180px) {
  .ap-h1-line { font-size: 52px; }
  .ap-stage { height: 440px; }
  .ap-f4 { top: 250px; }
}
@media (max-width: 900px) {
  .ap-container { padding: 0 14px 24px; }
  .ap-topnav { margin-bottom: 4px; }
  .ap-hero { display: block; }
}
@media (prefers-reduced-motion: reduce) {
  .ap-example, .ap-feat, .ap-plan, .ap-go { transition: none !important; }
}
</style>
