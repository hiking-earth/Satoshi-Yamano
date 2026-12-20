<!-- 筛选芯片（components/ui/FilterChip.vue）
  职责：AppChip 的筛选场景别名（类型/地区/风险/难度四维筛选条用），行为与 AppChip 完全一致：
  选中绿底深字 + ✓、移动命中 ≥40、纯客户端过滤由页面处理。 -->
<template>
  <AppChip :label="label" :selected="selected" :disabled="disabled" @change="emit('change', $event)" @click="emit('click')" />
</template>

<script setup lang="ts">
import AppChip from './AppChip.vue';

withDefaults(defineProps<{
  label: string;
  selected?: boolean;
  disabled?: boolean;
}>(), {
  selected: false,
  disabled: false,
});

const emit = defineEmits<{
  (e: 'change', selected: boolean): void;
  (e: 'click'): void;
}>();
</script>