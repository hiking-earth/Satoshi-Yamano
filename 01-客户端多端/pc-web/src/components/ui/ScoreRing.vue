<!-- 进度环（components/ui/ScoreRing.vue）
  职责：wd-circle 薄封装（五维分/检查单进度环，视觉规范 §6）。
  value/max 换算百分比；轨道 .08 深色；语义色实色（深底上渐变环意义不大，取角色主色）；
  中心文字等宽（wd-circle text 只收字符串，格式化在此完成）。 -->
<template>
  <wd-circle
    :model-value="pct"
    :size="size"
    :color="ringColor"
    layer-color="#E4E9DD"
    :stroke-width="strokeWidth"
    :text="text ?? String(value)"
    :speed="motionOff() ? 0 : 125"
  />
</template>

<script setup lang="ts">
import { motionOff } from '@/services/motion';
import { computed } from 'vue';

const props = withDefaults(defineProps<{
  value: number;
  max?: number;
  size?: number;
  tone?: 'accent' | 'warn' | 'caution' | 'danger' | 'info';
  strokeWidth?: number;
  /** 中心文字（缺省显示 value 原值） */
  text?: string;
}>(), {
  max: 100,
  size: 72,
  tone: 'accent',
  strokeWidth: 6,
  text: undefined,
});

const pct = computed(() => {
  if (!(props.max > 0)) return 0;
  return Math.min(100, Math.max(0, (props.value / props.max) * 100));
});

const COLORS: Record<string, string> = {
  accent: '#268450',
  warn: '#ffd166',
  caution: '#ff9a62',
  danger: '#ff7b72',
  info: '#65c7ff',
};

const ringColor = computed(() => COLORS[props.tone] || COLORS.accent);
</script>