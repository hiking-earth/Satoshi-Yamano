<!-- 数据读数从上次已知值过渡到新值，首次展示、无数据及文字状态不补零。 -->
<template><text class="readout" :aria-label="String(value)">{{ shown }}</text></template>
<script setup lang="ts">
import { ref, watch, onUnmounted } from 'vue';
import { motionOff } from '@/services/motion';
const props = defineProps<{ value: number | string }>();
const shown = ref(String(props.value));
let timer: ReturnType<typeof setTimeout> | undefined;
const numeric = /^([¥+]?)(-?\d+(?:\.\d+)?)(%|km|m|h)?$/;
watch(() => props.value, value => {
  clearTimeout(timer);
  const old = shown.value.match(numeric), next = String(value).match(numeric);
  if (!old || !next || old[1] !== next[1] || old[3] !== next[3] || motionOff()) {
    shown.value = String(value);
    return;
  }
  const start = Date.now(), digits = next[2].split('.')[1]?.length || 0;
  const tick = () => {
    const p = Math.min(1, (Date.now() - start) / 480);
    if (p >= 1 || motionOff()) { shown.value = String(value); return; }
    const n = Number(next[2]) + (Number(old[2]) - Number(next[2])) * (1 - p) ** 3;
    shown.value = next[1] + n.toFixed(digits) + (next[3] || '');
    timer = setTimeout(tick, 32);
  };
  tick();
});
onUnmounted(() => clearTimeout(timer));
</script>
<style scoped>
.readout { font-variant-numeric: tabular-nums; }
</style>
