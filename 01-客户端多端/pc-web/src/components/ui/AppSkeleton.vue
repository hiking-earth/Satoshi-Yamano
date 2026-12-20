<!-- 骨架屏（components/ui/AppSkeleton.vue）
  职责：wd-skeleton 薄封装（视觉规范 §5.6）：形状同构预设 card/list/detail/metric、
  flashed 柔光 1.2s（时长走 --he-skeleton-shimmer 由主题控制）、底色 .04/高光 .08 走深色主题。
  防闪烁：内部延迟 120ms 才显示骨架（快请求直接出内容）；容器 min-height 与真实内容同高，
  空/载/错切换不跳动（A09/N48）。loading=false 立即渲染默认插槽。 -->
<template>
  <view class="app-skeleton" :style="{ minHeight: minHeight }">
    <wd-skeleton
      v-if="loading && ready"
      :row-col="rowCol"
      animation="flashed"
      custom-class="app-skeleton-inner"
    />
    <slot v-else-if="!loading" />
  </view>
</template>

<script setup lang="ts">
import { computed, onUnmounted, ref } from 'vue';
import type { SkeletonRowCol } from 'wot-design-uni/components/wd-skeleton/types';

const props = withDefaults(defineProps<{
  variant?: 'card' | 'list' | 'detail' | 'metric';
  /** list 变体行数（默认 4） */
  rows?: number;
  loading?: boolean;
}>(), {
  variant: 'card',
  rows: 4,
  loading: true,
});

/* 120ms 延迟出现：快于 120ms 的请求不闪骨架 */
const ready = ref(false);
const timer = setTimeout(() => { ready.value = true; }, 120);
onUnmounted(() => clearTimeout(timer));

const CHIP_ROW: SkeletonRowCol = [
  { width: '64px', height: '20px', borderRadius: '999px' },
  { width: '52px', height: '20px', borderRadius: '999px', marginLeft: '8px' },
  { width: '52px', height: '20px', borderRadius: '999px', marginLeft: '8px' },
];
const METRIC_ROW: SkeletonRowCol = [
  { width: '30%', height: '40px' },
  { width: '30%', height: '40px', marginLeft: '12px' },
  { width: '30%', height: '40px', marginLeft: '12px' },
];

const rowCol = computed<SkeletonRowCol[]>(() => {
  if (props.variant === 'card') {
    return [CHIP_ROW, { width: '60%', height: '18px' }, METRIC_ROW, { width: '100%', height: '12px' }, { width: '80%', height: '12px' }];
  }
  if (props.variant === 'list') {
    return Array.from({ length: Math.max(1, props.rows) }, () => ({ width: '100%', height: '44px', borderRadius: '12px' }));
  }
  if (props.variant === 'detail') {
    return [
      CHIP_ROW,
      { width: '45%', height: '28px' },
      [
        { width: '22%', height: '56px' },
        { width: '22%', height: '56px', marginLeft: '12px' },
        { width: '22%', height: '56px', marginLeft: '12px' },
        { width: '22%', height: '56px', marginLeft: '12px' },
      ],
      { width: '100%', height: '120px', borderRadius: '12px' },
      { width: '100%', height: '12px' },
      { width: '90%', height: '12px' },
      { width: '70%', height: '12px' },
    ];
  }
  // metric：标签条 + 大数值块
  return [{ width: '50%', height: '11px' }, { width: '70%', height: '28px' }];
});

const minHeight = computed(() => {
  if (props.variant === 'card') return '180px';
  if (props.variant === 'list') return `${Math.max(1, props.rows) * 56}px`;
  if (props.variant === 'detail') return '320px';
  return '56px';
});
</script>

<style scoped>
.app-skeleton {
  width: 100%;
}
</style>