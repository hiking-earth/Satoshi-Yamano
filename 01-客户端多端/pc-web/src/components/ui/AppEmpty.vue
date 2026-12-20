<!-- 空态（components/ui/AppEmpty.vue）
  职责：等高线插画 + 标题/说明/主 CTA（视觉规范 §5.7）。
  插画为纯 CSS 三层嵌套不规则圆环（绿/灰双色 1.5px 线宽，跨端零图片零外链——
  wd-status-tip 依赖 npmmirror 外链图片，N02 禁用，故自建）。
  与 AppSkeleton/AppError 共用版式位置，切换不跳动（A09）。 -->
<template>
  <view class="app-empty">
    <view class="contour-art" aria-hidden="true">
      <view class="c1" />
      <view class="c2" />
      <view class="c3" />
    </view>
    <text class="app-empty-title">{{ title }}</text>
    <text v-if="desc" class="app-empty-desc">{{ desc }}</text>
    <AppButton v-if="ctaText" variant="primary" size="md" class="app-empty-cta" @click="emit('cta')">
      {{ ctaText }}
    </AppButton>
  </view>
</template>

<script setup lang="ts">
import AppButton from './AppButton.vue';

withDefaults(defineProps<{
  title: string;
  desc?: string;
  ctaText?: string;
}>(), {
  desc: '',
  ctaText: '',
});

const emit = defineEmits<{
  (e: 'cta'): void;
}>();
</script>

<style scoped>
.app-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 32px 16px;
  gap: 8px;
}
.contour-art {
  position: relative;
  width: 56px;
  height: 56px;
  margin-bottom: 8px;
  pointer-events: none;
}
.contour-art view {
  position: absolute;
  border: 1.5px solid;
  border-radius: 58% 42% 55% 45% / 48% 55% 45% 52%;
}
.contour-art .c1 {
  inset: 0;
  border-color: rgba(167, 181, 170, 0.45);
}
.contour-art .c2 {
  inset: 9px;
  border-color: rgba(184, 243, 107, 0.55);
  border-radius: 52% 48% 60% 40% / 55% 45% 58% 42%;
}
.contour-art .c3 {
  inset: 19px;
  border-color: rgba(167, 181, 170, 0.4);
  border-radius: 45% 55% 48% 52% / 42% 58% 45% 55%;
}
.app-empty-title {
  font-size: var(--he-fs-16);
  font-weight: 700;
  color: var(--he-color-text);
}
.app-empty-desc {
  font-size: var(--he-fs-12);
  color: var(--he-color-muted);
  max-width: 32em;
  line-height: var(--he-leading-zh);
}
.app-empty-cta {
  margin-top: 8px;
}
</style>