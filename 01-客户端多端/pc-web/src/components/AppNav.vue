<!-- 顶部品牌与多端导航（components/AppNav.vue）
  职责：品牌标识 + VersionPill（v0.0.3 · TEST 等宽）+ 端标签 + 7 项一级导航（布局沿用旧版）。
  v4 新增：DEV 演示黄胶囊「本地演示数据 · 未连接后端」（ux §1.1，移动缩写「演示数据」，
  点击打开演示控制面板 DemoPanel，完整文案在面板内展示）；一级导航走 relaunchGuard 300ms 防重复。
  生产摇树：demoOn / panelComp 均含 import.meta.env.DEV 字面量分支，生产折叠为 false/null，
  DemoPanel 与 src/demo/ 依赖链不进生产包；胶囊文案为静态字符串，无 demo 模块引用。 -->
<template>
  <view class="app-nav" role="navigation" aria-label="主导航">
    <view class="nav-top">
      <view class="brand-box">
        <view class="brand-mark">
          <!-- 沿用旧版徒步地球品牌图标（山峦 + 徒步轨迹），H5 favicon 与桌面端图标同源 -->
          <image class="brand-mark-img" src="/static/icons/tubu-brand.png" mode="aspectFit" aria-hidden="true" />
        </view>
        <view>
          <view class="brand-name">山野智途</view>
          <view class="brand-sub">SHANYE · AI TRAIL</view>
        </view>
      </view>
      <view class="nav-pills">
        <VersionPill :version="version || 'v0.0.3'" stage="TEST" />
        <view v-if="demoOn" class="demo-pill-hit" role="button" data-kbd-own="true" tabindex="0" aria-label="本地演示数据，打开演示控制面板" @click="panelOpen = true" @keydown.enter.prevent="panelOpen = true" @keydown.space.prevent="panelOpen = true">
          <text class="pill demo">
            <text class="demo-pill-full">本地演示数据 · 未连接后端</text>
            <text class="demo-pill-short">演示数据</text>
          </text>
        </view>
        <text class="pill">{{ platformLabel }}</text>
      </view>
    </view>

    <scroll-view ref="scrollRef" class="nav-scroll" scroll-x :show-scrollbar="false">
      <view class="nav-row">
        <!-- #ifdef H5 -->
        <!-- 原生 a 标签：Tab 可达、Enter 原生触发点击、aria-current 标识当前页 -->
        <a
          v-for="item in tabs"
          :key="item.key"
          class="nav-item" :data-tab="item.key"
          :class="{ on: active === item.key }"
          :href="'#' + item.url"
          :aria-current="active === item.key ? 'page' : undefined"
          :aria-label="item.label"
          @click.prevent="go(item)"
        >
          <view v-if="item.key === active" class="nav-slider" aria-hidden="true" /><UniIcons :type="item.icon" size="15" color="currentColor" />
          <text class="nav-full">{{ item.label }}</text><text class="nav-short">{{ item.short }}</text>
        </a>
        <!-- #endif -->
        <!-- #ifndef H5 -->
        <view
          v-for="item in tabs"
          :key="item.key"
          class="nav-item" :data-tab="item.key"
          :class="{ on: active === item.key }"
          role="link"
          tabindex="0"
          :aria-current="active === item.key ? 'page' : undefined"
          :aria-label="item.label"
          @click="go(item)"
          @keydown.enter.prevent="go(item)"
          @keydown.space.prevent="go(item)"
        >
          <view v-if="item.key === active" class="nav-slider" aria-hidden="true" /><UniIcons :type="item.icon" size="15" color="currentColor" />
          <text class="nav-full">{{ item.label }}</text><text class="nav-short">{{ item.short }}</text>
        </view>
        <!-- #endif -->
      </view>
    </scroll-view>

    <view class="ap-nav-right">
      <view v-if="['index','plan','insole','routes','gear','forum','account'].includes(active)" class="atlas-more" role="button" tabindex="0" @keydown.enter.prevent="moreTabs" @click="moreTabs">{{ active === 'gear' ? '装备' : active === 'forum' ? '论坛' : '更多' }} ▾</view>
      <view class="ap-login" role="button" data-kbd-own="true" tabindex="0" aria-label="账号与多端" @click="goAccount" @keydown.enter.prevent="goAccount" @keydown.space.prevent="goAccount">{{ session.token ? '我的' : '登录' }}</view>
      <view class="ap-ava" role="button" data-kbd-own="true" tabindex="0" aria-label="账号与多端" @click="goAccount" @keydown.enter.prevent="goAccount" @keydown.space.prevent="goAccount"><text v-if="session.token">{{ session.user?.nickname?.slice(0, 1) || '我' }}</text><UniIcons v-else type="person" size="18" color="currentColor" /></view>
    </view>

    <!-- DEV 演示控制面板：demoOn 含 import.meta.env.DEV 字面量，生产为 false 不渲染 -->
    <DemoPanel v-if="demoOn" v-model="panelOpen" />
  </view>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import VersionPill from './ui/VersionPill.vue';
import DemoPanel from './DemoPanel.vue';
import { detectPlatform, PLATFORM_LABELS } from '@/config/platforms';
import { moveSelection } from '@/services/motion';
import { session } from '@/store/session';
import { relaunchGuard } from '@/services/nav';

interface NavItem { short: string; key: string; label: string; icon: string; url: string }

const props = defineProps<{ active: string; version?: string }>();
const platformLabel = computed(() => PLATFORM_LABELS[detectPlatform()] || 'H5 / PC Web');

/* DEV 字面量分支：生产折叠为 false，胶囊与面板不渲染 */
const demoOn = import.meta.env.DEV && import.meta.env.VITE_DEMO !== '0';
const panelOpen = ref(false);

// 底栏 7 项：地球 / 规划 / 路线 / 装备 / 足垫数据 / 论坛（新增）/ 账号与多端（延续旧版独立入口）
// 行程不占底栏，并入「路线」页的「行程」分段；账号页仍保留右上角头像/登录快捷入口
const tabs: NavItem[] = [
  { key: 'index', short: '地球', label: '地球', icon: 'map', url: '/pages/index/index' },
  { key: 'plan', short: '规划', label: '规划', icon: 'paperplane', url: '/pages/plan/plan' },
  { key: 'routes', short: '路线', label: '路线', icon: 'map-pin', url: '/pages/routes/routes' },
  { key: 'gear', short: '装备', label: '装备', icon: 'gear', url: '/pages/gear/gear' },
  { key: 'insole', short: '足垫', label: '足垫数据', icon: 'heart', url: '/pages/insole/insole' },
  { key: 'forum', short: '论坛', label: '论坛', icon: 'chat', url: '/pages/forum/forum' },
  { key: 'account', short: '我的', label: '我的', icon: 'person', url: '/pages/account/account' },
];

/**
 * 当前实际页面路径（忽略 query）：用于区分「栏目高亮」与「重复导航」。
 * v0.9：子页（路线详情 / 行程 / 论坛详情）也会传 active="routes|account" 高亮栏目，
 * 若直接按 props.active 判重，高亮栏目会被误拦截在子页无法回到主页面。
 */
function currentHashPath(): string {
  // #ifdef H5
  if (typeof window !== 'undefined') {
    const raw = (window.location.hash || '').replace(/^#/, '');
    return raw.split('?')[0].replace(/\/+$/, '') || '/';
  }
  // #endif
  const pages = getCurrentPages();
  const route = pages[pages.length - 1]?.route || '';
  return route ? '/' + route.replace(/^\/+/, '') : '';
}
/** 一级导航切换：仅当实际页面已是目标主页面（无新参数）时忽略；其余统一走 relaunchGuard（推送 hash 历史；300ms 防重复） */
function go(item: NavItem) {
  if (currentHashPath() === item.url) return;
  relaunchGuard(item.url);
}
function moreTabs() {
  const extra = tabs.filter(t => ['gear','forum'].includes(t.key))
  uni.showActionSheet({ itemList:extra.map(t=>t.label), success:r=>go(extra[r.tapIndex]) })
}
function goAccount() {
  if (currentHashPath() === '/pages/account/account') return;
  relaunchGuard('/pages/account/account');
}

/* —— 移动端 active 项自动滚入可视区（仅横向，不触发页面纵向跳动；宽屏无可滚动距离时跳过） —— */
const scrollRef = ref<unknown>(null);
let navDisposed = false;
let layoutTimer: ReturnType<typeof setTimeout> | undefined;

function resolveScroller(): HTMLElement | null {
  // #ifdef H5
  const raw: any = scrollRef.value;
  const root: any = raw && raw.$el ? raw.$el : raw;
  if (!root || typeof root.querySelector !== 'function') return null;
  return (root.querySelector('.uni-scroll-view.uni-scroll-view-scrollbar-hidden')
    || root.querySelector('.uni-scroll-view')
    || root) as HTMLElement;
  // #endif
  // #ifndef H5
  return null;
  // #endif
}

/** 仅在 active 项超出可视区时滚动到最近可见位置（nearest + 8px 内边距） */
function revealActiveNav(behavior: ScrollBehavior = 'auto'): void {
  // #ifdef H5
  nextTick(() => {
    if (navDisposed) return;
    const scroller = resolveScroller();
    if (!scroller || scroller.scrollWidth <= scroller.clientWidth + 1) return;
    const items = Array.from(scroller.querySelectorAll('.nav-item')) as HTMLElement[];
    const index = tabs.findIndex((tab) => tab.key === props.active);
    const item = items[index];
    if (!item) return;
    const view = scroller.getBoundingClientRect();
    const rect = item.getBoundingClientRect();
    const padding = 8;
    let delta = 0;
    if (rect.left < view.left + padding) delta = rect.left - view.left - padding;
    else if (rect.right > view.right - padding) delta = rect.right - view.right + padding;
    if (!delta) return; // 已完整可见：不打断用户手动横向浏览
    const max = scroller.scrollWidth - scroller.clientWidth;
    const target = Math.max(0, Math.min(max, scroller.scrollLeft + delta));
    if (Math.abs(target - scroller.scrollLeft) < 1) return;
    try {
      scroller.scrollTo({ left: target, top: 0, behavior });
    } catch {
      scroller.scrollLeft = target;
    }
  });
  // #endif
}

watch(() => props.active, () => revealActiveNav('smooth'));
onMounted(() => {
  revealActiveNav('auto');
  // #ifdef H5
  // 字体/样式加载完成后布局可能变化，再校正一次（仍只在超出可视区时滚动）
  const root = resolveScroller();
  if (root) moveSelection(root, props.active || '');
  layoutTimer = setTimeout(() => revealActiveNav('auto'), 120);
  window.addEventListener('resize', onWindowResize);
  window.addEventListener('load', onWindowResize);
  // 图标字体异步加载完成后导航项宽度会变化：等字体就绪再校正，避免 active 仍被部分裁切
  const fonts = (document as unknown as { fonts?: { ready?: Promise<unknown> } }).fonts;
  if (fonts?.ready?.then) {
    fonts.ready.then(() => revealActiveNav('auto')).catch(() => undefined);
  }
  // #endif
});
onUnmounted(() => {
  navDisposed = true;
  clearTimeout(layoutTimer);
  // #ifdef H5
  window.removeEventListener('resize', onWindowResize);
  window.removeEventListener('load', onWindowResize);
  // #endif
});
function onWindowResize(): void {
  revealActiveNav('auto');
}
</script>

<style scoped>
/* 品牌图标：旧版徒步地球绿色山峦图标（取代通用 map 图标） */
.brand-mark {
  background: transparent;
  border: 0;
  box-shadow: none;
  padding: 0;
  overflow: hidden;
}
.brand-mark-img {
  width: 100%;
  height: 100%;
  display: block;
}
.nav-item {
  text-decoration: none;
}
/* 演示胶囊命中区 ≥44（视觉小胶囊 + 透明外扩，ux §1.1） */
.demo-pill-hit {
  display: inline-flex;
  align-items: center;
  min-height: var(--he-touch-min);
  padding: 8px 0;
  margin: -8px 0;
}
.pill.demo {
  color: var(--he-color-warning);
  border-color: rgba(255, 209, 102, 0.36);
  background: rgba(255, 209, 102, 0.08);
}
.demo-pill-short {
  display: none;
}
@media (max-width: 768px) {
  .demo-pill-full {
    display: none;
  }
  .demo-pill-short {
    display: inline;
  }
}
</style>
