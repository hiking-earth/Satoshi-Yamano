<!-- 版本胶囊（components/ui/VersionPill.vue）
  职责：等宽小胶囊「v0.0.3 · TEST」（视觉规范 §6）：11px mono、描边灰底、
  非交互纯标识；AppNav 与页脚共用。version 不带 v 前缀时自动补。 -->
<template>
  <text class="version-pill">{{ label }}</text>
</template>

<script setup lang="ts">
import { computed } from 'vue';

const props = withDefaults(defineProps<{
  version?: string;
  stage?: string;
}>(), {
  version: '0.0.3',
  stage: 'TEST',
});

const label = computed(() => {
  const v = props.version.startsWith('v') ? props.version : `v${props.version}`;
  return props.stage ? `${v} · ${props.stage}` : v;
});
</script>

<style scoped>
.version-pill {
  display: inline-flex;
  align-items: center;
  font-family: var(--he-font-mono);
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
  border: 1px solid var(--he-color-border);
  background: rgba(255, 255, 255, 0.03);
  border-radius: var(--he-radius-pill);
  padding: 2px 10px;
  white-space: nowrap;
}
</style>