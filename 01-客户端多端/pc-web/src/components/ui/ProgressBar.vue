<!-- 数据进度条（components/ui/ProgressBar.vue）
  职责：品牌级自建 CSS 渐变条 + 阈值刻度（L06：wd-progress 无法做阈值竖线）。
  条高 6/8、圆角 999、轨道 .08、填充 90° 语义渐变；thresholds 按 value/max 比例画
  1px rgba(255,255,255,.3) 竖线（装备更换/关注阈值等）。入场填充一次 300ms，reduced-motion 总闸直达。
  每图「标题+数值+单位+解释」由调用方齐备（A07/N45），本组件提供 label 行与 right 插槽。 -->
<template>
  <view class="progress-bar-wrap">
    <view v-if="label || $slots.right" class="progress-bar-head">
      <text class="progress-bar-label">{{ label }}</text>
      <slot name="right" />
    </view>
    <view class="progress-bar-track" :style="{ height: `${height}px` }">
      <view class="progress-bar-fill" :class="`tone-${tone}`" :style="{ width: pct + '%' }" />
      <view
        v-for="(t, i) in thresholdPcts"
        :key="i"
        class="progress-bar-threshold"
        :style="{ left: t + '%' }"
        aria-hidden="true"
      />
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed } from 'vue';

const props = withDefaults(defineProps<{
  value: number;
  max: number;
  tone?: 'green' | 'yellow' | 'red' | 'blue';
  /** 阈值（与 value 同单位），画 1px 竖线刻度 */
  thresholds?: number[];
  height?: 6 | 8;
  label?: string;
}>(), {
  tone: 'green',
  thresholds: () => [],
  height: 8,
  label: '',
});

const pct = computed(() => {
  if (!(props.max > 0)) return 0;
  return Math.min(100, Math.max(0, (props.value / props.max) * 100));
});

const thresholdPcts = computed(() =>
  props.thresholds
    .filter((t) => props.max > 0 && t > 0 && t < props.max)
    .map((t) => (t / props.max) * 100),
);
</script>

<style scoped>
.progress-bar-wrap {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}
.progress-bar-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}
.progress-bar-label {
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
}
.progress-bar-track {
  position: relative;
  border-radius: var(--he-radius-pill);
  background: var(--he-track);
  overflow: hidden;
}
.progress-bar-fill {
  height: 100%;
  border-radius: var(--he-radius-pill);
  transition: width 300ms var(--he-ease-out);
}
.progress-bar-fill.tone-green { background: var(--he-grad-green); }
.progress-bar-fill.tone-yellow { background: var(--he-grad-yellow); }
.progress-bar-fill.tone-red { background: var(--he-grad-red); }
.progress-bar-fill.tone-blue { background: var(--he-grad-blue); }
.progress-bar-threshold {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 1px;
  background: var(--he-threshold-line);
}
</style>