<!-- 页面外壳（components/ui/PageShell.vue）
  职责：8 页统一根节点（视觉规范 §6）：wd-config-provider theme=dark + v4 themeVars、星空层、
  内容 max 宽居中、safe-area 留白，并在 provider 子树内挂 wd-toast/wd-message-box/wd-notify
  （必须在子树内才继承 CSS 变量，视觉规范 §2.1）；挂载时把反馈实例注册进 ui/feedback.ts，
  业务页通过 showToast/showConfirm/showNotify 全局调用。
  用法：<PageShell active="gear" :version="meta.version"><PageHeader …/>…</PageShell>
  首页舞台模式传 fluid（去掉 max 宽容器，3b 使用）。 -->
<template>
  <wd-config-provider theme="dark" :theme-vars="wotVars">
    <view class="page-shell"   :class="[motion, { atlas: ['index','plan','insole','routes','gear','forum','account'].includes(active || ''), 'atlas-section': ['routes','gear','forum','account'].includes(active || ''), 'app-page': !fluid }]" :data-theme="themeState.id" :data-mode="themeDef.mode">
      <view class="star-layer"></view>
      <view :class="fluid ? 'page-shell-fluid' : 'page-body'" :style="!fluid && maxWidth ? { maxWidth: maxWidth + 'px' } : undefined" role="main" aria-label="页面主内容">
        <AppNav v-if="showNav" :active="active || ''" :version="version" />
        <slot />
      </view>
      <!-- 反馈组件必须挂在 config-provider 子树内（每页一份，全站同一时刻只有一个 toast） -->
      <wd-toast />
      <wd-message-box />
      <wd-notify />
    </view>
  </wd-config-provider>
</template>

<script setup lang="ts">
import '@/styles/atlas.css';
import '@/styles/atlas-sections.css';
import { pageMotion } from '@/services/motion';
import { computed, onMounted, onUnmounted } from 'vue';
import { useToast, useMessage, useNotify } from 'wot-design-uni';
import { buildWotTheme } from '@/theme/wot-theme';
import { currentTheme } from '@/store/theme';
import { themeState } from '@/store/theme';
import AppNav from '@/components/AppNav.vue';
import { registerFeedback, unregisterFeedback, type FeedbackHandlers } from './feedback';

const props = withDefaults(defineProps<{
  /** 导航高亮 key（index/plan/routes/gear/insole/trips/account） */
  active?: string;
  version?: string;
  /** 内容最大宽（默认走 .page-body 令牌：1200，≥1440 1280） */
  maxWidth?: number;
  /** 首页满幅舞台模式：去掉 max 宽容器与 app-page 底 */
  fluid?: boolean;
  /** 是否渲染 AppNav（首页悬浮导航由 3b 自行布局时传 false） */
  showNav?: boolean;
}>(), {
  active: '',
  version: 'v0.0.3',
  maxWidth: 0,
  fluid: false,
  showNav: true,
});

// v0.4 多主题：wot 变量与 data-theme/data-mode 随当前主题实时计算
const themeDef = computed(() => currentTheme());
const wotVars = computed(() => buildWotTheme(themeDef.value));

const motion = pageMotion(getCurrentPages().slice(-1)[0]?.route === 'pages/route/detail' ? 'detail' : props.active || 'other');
// useToast/useMessage/useNotify 走 provide/inject：在 setup 调用即向子树提供选项 ref
const toast = useToast();
const message = useMessage();
const notify = useNotify();
const handlers: FeedbackHandlers = { toast, message, notify };

onMounted(() => registerFeedback(handlers));
onUnmounted(() => unregisterFeedback(handlers));
</script>


<style scoped>
.page-shell {
  position: relative;
  min-height: 100vh;
  min-height: 100dvh;
  box-sizing: border-box;
  /* 顶部避让 iOS 状态栏（viewport-fit=cover 时页面顶到屏幕顶端）；底部仅 PWA/壳叠加安全区 */
  padding-top: var(--syz-safe-top);
  padding-bottom: var(--syz-safe-bottom);
}
.page-shell-fluid {
  position: relative;
  z-index: 1;
}
</style>
