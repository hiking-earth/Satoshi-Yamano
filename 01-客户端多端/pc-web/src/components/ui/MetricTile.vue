<!-- 指标格（components/ui/MetricTile.vue）
  职责：标签在上 / 等宽数值在下 / 单位 11px（A08/N41，视觉规范 §6）。
  值 28px 等宽 800（移动 22）；size=lg 32px。tone 语义色；alert=true 强制 danger + ▲
  （颜色+文字+图形三重编码，N46）。icon 为可选本地 uni-icons 图标；slot 可放第二行补充（16px 由调用方控制）。 -->
<template>
  <view class="metric-tile">
    <view class="metric-tile-label-row">
      <!-- #ifndef APP-NVUE -->
      <UniIcons v-if="icon" :type="icon" :size="12" :color="alert ? '#ff7b72' : '#a7b5aa'" />
      <!-- #endif -->
      <text class="metric-tile-label">{{ label }}</text>
    </view>
    <view class="metric-tile-value-row">
      <text v-if="alert" class="metric-tile-alert" aria-hidden="true">▲</text>
      <text class="metric-tile-value" :class="[`tone-${effTone}`, { lg: size === 'lg' }]"><text v-if="alert">{{ value }}</text><AnimatedNumber v-else :value="value" /></text>
      <text v-if="unit" class="metric-tile-unit">{{ unit }}</text>
    </view>
    <slot />
  </view>
</template>

<script setup lang="ts">
import AnimatedNumber from './AnimatedNumber.vue';
import { computed } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';

const props = withDefaults(defineProps<{
  label: string;
  value: string | number;
  unit?: string;
  tone?: 'default' | 'accent' | 'warn' | 'caution' | 'danger' | 'info';
  size?: 'md' | 'lg';
  /** 超标警示：强制 danger + ▲ */
  alert?: boolean;
  /** 可选本地 uni-icons 图标名 */
  icon?: string;
}>(), {
  unit: '',
  tone: 'default',
  size: 'md',
  alert: false,
  icon: '',
});

const effTone = computed(() => (props.alert ? 'danger' : props.tone));
</script>

<style scoped>
.metric-tile {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}
.metric-tile-label-row {
  display: flex;
  align-items: center;
  gap: 4px;
  min-width: 0;
}
.metric-tile-label {
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
}
.metric-tile-value-row {
  display: flex;
  align-items: baseline;
  gap: 4px;
}
.metric-tile-value {
  font-family: var(--he-font-mono);
  font-size: var(--he-fs-28);
  font-weight: 800;
  line-height: var(--he-leading-num);
  color: var(--he-color-text);
}
.metric-tile-value.lg {
  font-size: var(--he-fs-32);
}
.metric-tile-value.tone-accent { color: var(--he-color-accent); }
.metric-tile-value.tone-warn { color: var(--he-color-warning); }
.metric-tile-value.tone-caution { color: var(--he-color-caution); }
.metric-tile-value.tone-danger { color: var(--he-color-danger); }
.metric-tile-value.tone-info { color: var(--he-color-info); }
.metric-tile-alert {
  font-size: var(--he-fs-12);
  color: var(--he-color-danger);
}
.metric-tile-unit {
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
}
@media (max-width: 768px) {
  .metric-tile-value {
    font-size: var(--he-fs-22);
  }
  .metric-tile-value.lg {
    font-size: var(--he-fs-28);
  }
}
</style>