<!-- 顶部品牌与多端导航（components/AppNav.vue）
  职责：品牌标识 + VersionPill（v0.0.3 · TEST 等宽）+ 端标签 + 五项固定导航与独立账号入口。
  v4 新增：DEV 演示黄胶囊「本地演示数据 · 未连接后端」（ux §1.1，移动缩写「演示数据」，
  点击打开演示控制面板 DemoPanel，完整文案在面板内展示）；一级导航走 relaunchGuard 300ms 防重复。
  生产摇树：demoOn / panelComp 均含 import.meta.env.DEV 字面量分支，生产折叠为 false/null，
  DemoPanel 与 src/demo/ 依赖链不进生产包；胶囊文案为静态字符串，无 demo 模块引用。 -->
<template>
  <view class="app-nav" :class="{ keyboard }" role="navigation" aria-label="主导航">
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

    <view class="nav-scroll">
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
    </view>

    <view class="ap-nav-right">
      <view v-if="!session.token" class="ap-login" role="button" data-kbd-own="true" tabindex="0" aria-label="登录" @click="openLogin" @keydown.enter.prevent="openLogin" @keydown.space.prevent="openLogin">登录</view>
      <view class="ap-ava" :data-hint="avatarHint" :aria-current="inAccount?'page':undefined" :class="{ current: inAccount }" role="button" data-kbd-own="true" tabindex="0" :aria-label="avatarHint" :title="avatarHint" @click="goAccount" @keydown.enter.prevent="goAccount" @keydown.space.prevent="goAccount"><text v-if="session.token">{{ session.user?.nickname?.slice(0, 1) || '我' }}</text><UniIcons v-else type="person" size="18" color="currentColor" /></view>
    </view>

    <!-- DEV 演示控制面板：demoOn 含 import.meta.env.DEV 字面量，生产为 false 不渲染 -->
    <DemoPanel v-if="demoOn" v-model="panelOpen" />
  </view>
</template>

<script setup lang="ts">
import { inject, computed, onMounted, onUnmounted, ref } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import VersionPill from './ui/VersionPill.vue';
import DemoPanel from './DemoPanel.vue';
import { detectPlatform, PLATFORM_LABELS } from '@/config/platforms';
import { session } from '@/store/session';
import { ACCOUNT_PATH, canReturnFromAccount, leaveAccount, navigateSafe, normalizeHashPath, relaunchGuard } from '@/services/nav';

interface NavItem { short: string; key: string; label: string; icon: string; url: string }

const props = defineProps<{ active: string; version?: string }>();
const platformLabel = computed(() => PLATFORM_LABELS[detectPlatform()] || 'H5 / PC Web');

/* DEV 字面量分支：生产折叠为 false，胶囊与面板不渲染 */
const demoOn = import.meta.env.DEV && import.meta.env.VITE_DEMO !== '0';
const panelOpen = ref(false);

const tabs: NavItem[] = [
  { key: 'index', short: 'AI', label: 'AI', icon: 'map', url: '/pages/index/index' },
  { key: 'routes', short: '路线', label: '路线', icon: 'map-pin', url: '/pages/routes/routes' },
  { key: 'gear', short: '装备', label: '装备', icon: 'gear', url: '/pages/gear/gear' },
  { key: 'insole', short: '足垫', label: '足垫数据', icon: 'heart', url: '/pages/insole/insole' },
  { key: 'forum', short: '论坛', label: '论坛', icon: 'chat', url: '/pages/forum/forum' },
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
const account=inject<{login:()=>void; closeDialog:()=>boolean}>('account-actions')
const inAccount=normalizeHashPath(currentHashPath())===ACCOUNT_PATH
const avatarHint=ref('打开个人中心')
function updateHint(){
  if(inAccount && currentHashPath()===ACCOUNT_PATH) avatarHint.value=canReturnFromAccount()?'返回上一页':'返回 AI 首页'
}
updateHint()
// #ifdef H5
onMounted(()=>window.addEventListener('hashchange',updateHint))
onUnmounted(()=>window.removeEventListener('hashchange',updateHint))
// #endif
function openLogin(){
  if(account?.closeDialog()) return
  if(currentHashPath()===ACCOUNT_PATH) account?.login()
  else navigateSafe(ACCOUNT_PATH+'?focus=auth')
}
let goingBack=false
function goAccount(){
  if(account?.closeDialog()) return
  if(!inAccount && currentHashPath()===ACCOUNT_PATH) return
  if(currentHashPath()!==ACCOUNT_PATH){
    navigateSafe(ACCOUNT_PATH)
    return
  }
  if(goingBack) return
  goingBack=true
  leaveAccount()
  // #ifdef H5
  window.addEventListener('hashchange',()=>{goingBack=false},{once:true})
  // #endif
}

// H5 软键盘占用视口时先收起底栏，失焦后恢复正常布局。
const keyboard=ref(false)
// #ifdef H5
function syncKeyboard(){
  const visual=window.visualViewport
  keyboard.value=!!visual && window.innerHeight-visual.height>120 && /INPUT|TEXTAREA/.test(document.activeElement?.tagName || '')
}
onMounted(()=>window.visualViewport?.addEventListener('resize',syncKeyboard))
onUnmounted(()=>window.visualViewport?.removeEventListener('resize',syncKeyboard))
// #endif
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
.ap-ava{position:relative}
.ap-ava:focus-visible:before,.ap-ava:hover:before{content:attr(data-hint);position:absolute;right:0;top:calc(100% + 5px);background:var(--he-color-text);color:var(--he-color-panel);border-radius:8px;padding:6px 10px;white-space:nowrap;font-size:12px;pointer-events:none}
</style>
