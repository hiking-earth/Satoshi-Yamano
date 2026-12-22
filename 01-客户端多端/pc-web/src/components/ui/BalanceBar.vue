<!-- BI 平衡条（components/ui/BalanceBar.vue）
  职责：足垫左右负荷平衡可视化（L06 品牌级自建，视觉规范 §4.6）。
  左绿右蓝渐变、高 14 圆角 999；±threshold（默认 0.1）阈值 = 45%/55% 两条 1px 白 .3 竖线 + 「±0.1」刻度；
  左右数值 11px 等宽（左绿右蓝）+ 状态文字「平衡/偏左/偏右」（颜色+文字双重编码）；
  解释行「BI=(L−R)/(L+R)，仅呈现趋势，不作诊断」11px（N21/N23 演示特征帧边界）。 -->
<template>
  <view class="balance-bar">
    <view class="balance-bar-head">
      <text class="balance-num left"><AnimatedNumber :value="leftText" /></text>
      <text class="balance-status" :class="statusClass">{{ statusText }}</text>
      <text class="balance-num right"><AnimatedNumber :value="rightText" /></text>
    </view>
    <view class="balance-track">
      <view class="balance-left" :style="{ width: leftPct + '%' }" />
      <view class="balance-right" :style="{ width: 100 - leftPct + '%' }" />
      <view class="balance-marker" :style="{ left: leftPct + '%' }" aria-hidden="true" />
      <view class="balance-tick" :style="{ left: lowerTick + '%' }" aria-hidden="true" />
      <view class="balance-tick" :style="{ left: upperTick + '%' }" aria-hidden="true" />
    </view>
    <view class="balance-scale">
      <text class="balance-scale-text">±{{ threshold }}</text>
    </view>
    <text class="balance-explain">BI=(L−R)/(L+R)，仅呈现趋势，不作诊断</text>
  </view>
</template>

<script setup lang="ts">
import AnimatedNumber from './AnimatedNumber.vue';
import { computed } from 'vue';

const props = withDefaults(defineProps<{
  /** 左/右负荷（同单位任意正值，内部归一化） */
  left: number;
  right: number;
  threshold?: number;
}>(), {
  threshold: 0.1,
});

const total = computed(() => Math.max(0, props.left) + Math.max(0, props.right));
const leftPct = computed(() => (total.value > 0 ? (Math.max(0, props.left) / total.value) * 100 : 50));
const bi = computed(() => (total.value > 0 ? (props.left - props.right) / total.value : 0));

/* BI=±threshold ⇔ 左占比 = (1±threshold)/2 */
const lowerTick = computed(() => ((1 - props.threshold) / 2) * 100);
const upperTick = computed(() => ((1 + props.threshold) / 2) * 100);

const statusText = computed(() => {
  if (Math.abs(bi.value) < props.threshold) return '平衡';
  return bi.value > 0 ? '偏左' : '偏右';
});
const statusClass = computed(() => {
  if (Math.abs(bi.value) < props.threshold) return 'ok';
  return 'off';
});

const leftText = computed(() => `${leftPct.value.toFixed(1)}%`);
const rightText = computed(() => `${(100 - leftPct.value).toFixed(1)}%`);
</script>

<style scoped>
.balance-bar {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.balance-bar-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}
.balance-num {
  font-family: var(--he-font-mono);
  font-size: var(--he-fs-11);
}
.balance-num.left { color: var(--he-color-accent); }
.balance-num.right { color: var(--he-color-info); }
.balance-status {
  font-size: var(--he-fs-12);
  font-weight: 700;
}
.balance-status.ok { color: var(--he-color-accent); }
.balance-status.off { color: var(--he-color-warning); }
.balance-track {
  position: relative;
  display: flex;
  height: 14px;
  border-radius: var(--he-radius-pill);
  overflow: hidden;
  background: var(--he-track);
}
.balance-left {
  height: 100%;
  background: var(--he-grad-green);
}
.balance-right {
  height: 100%;
  background: var(--he-grad-blue);
}
.balance-tick {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 1px;
  background: var(--he-threshold-line);
}
.balance-scale {
  display: flex;
  justify-content: center;
}
.balance-scale-text {
  font-family: var(--he-font-mono);
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
}
.balance-explain {
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
  line-height: var(--he-leading-zh);
}
.balance-marker { position:absolute; width:4px; background:#14261C; top:0; bottom:0; transform:translateX(-50%); transition:left .48s ease; }
</style>