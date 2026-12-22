<!-- 空态（components/ui/AppEmpty.vue）
  职责：等高线插画 + 标题/说明/主 CTA（视觉规范 §5.7）。
  插画为纯 CSS 三层嵌套不规则圆环（绿/灰双色 1.5px 线宽，跨端零图片零外链——
  wd-status-tip 依赖 npmmirror 外链图片，N02 禁用，故自建）。
  与 AppSkeleton/AppError 共用版式位置，切换不跳动（A09）。 -->
<template>
  <view class="app-empty">
    <view v-if="pack" class="pack-art" aria-hidden="true"><view class="flap" /></view>
    <view v-else class="contour-art" aria-hidden="true">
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
  pack?: boolean;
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
.pack-art { width:56px; height:64px; margin:10px 0 12px; position:relative; background:#9DDB77; border:2px solid #14261C; border-radius:24px 24px 14px 14px; box-shadow:3px 3px #14261C; }
.pack-art::before,.pack-art::after,.flap { content:""; position:absolute; border:2px solid #14261C; }
.pack-art::before { left:16px; top:-10px; width:16px; height:7px; border-radius:8px 8px 0 0; background:#FFD443; }
.pack-art::after { inset:32px 6px 5px; background:#FFF1C4; border-radius:8px; border-top:5px solid #14261C; }
.flap { inset:5px 4px auto; height:21px; background:#FF8957; border-radius:20px 20px 8px 8px; }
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