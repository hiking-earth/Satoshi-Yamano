<!-- 可选芯片（components/ui/AppChip.vue）
  职责：自建可选芯片（视觉规范 5.3）：default 描边灰底 12px；选中必须绿底深字 700 + ✓（N46 三重编码）；
  视觉高 32、移动命中区 ≥40（min-height）；disabled .45 且阻断；按压 1px 反馈。
  FilterChip 为本组件别名（筛选场景语义化命名）。 -->
<template>
  <view
    class="app-chip"
    :class="{ on: selected, disabled }"
    role="button"
    data-kbd-own="true"
    :tabindex="disabled ? -1 : 0"
    :aria-pressed="selected"
    :aria-disabled="disabled ? 'true' : undefined"
    @click="onClick"
    @keydown.enter.prevent="onClick"
    @keydown.space.prevent="onClick"
  >
    <text v-if="selected" class="app-chip-check">✓</text>
    <text class="app-chip-label">{{ label }}</text>
  </view>
</template>

<script setup lang="ts">
const props = withDefaults(defineProps<{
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

function onClick(): void {
  if (props.disabled) return;
  emit('change', !props.selected);
  emit('click');
}
</script>

<style scoped>
.app-chip {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  gap: 3px;
  min-width: max-content;
  min-height: 32px;
  padding: 5px 12px;
  border-radius: var(--he-radius-pill);
  font-size: var(--he-fs-12);
  color: var(--he-color-muted);
  border: 1px solid var(--he-color-border);
  background: rgba(255, 255, 255, 0.03);
  white-space: nowrap;
  word-break: keep-all;
  overflow-wrap: normal;
  cursor: pointer;
  transition: border-color var(--he-duration-fast) var(--he-ease-out), background var(--he-duration-fast) var(--he-ease-out);
}
.app-chip-label {
  white-space: nowrap;
  word-break: keep-all;
  overflow-wrap: normal;
  flex: 0 0 auto;
}
.app-chip:focus-visible {
  outline: none;
  box-shadow: var(--he-focus-ring);
}
.app-chip.on {
  color: var(--he-color-on-accent);
  background: var(--he-color-accent);
  border-color: var(--he-color-accent);
  font-weight: 700;
}
.app-chip.disabled {
  opacity: 0.45;
  pointer-events: none;
}
.app-chip:active {
  transform: translateY(1px);
}
.app-chip-check {
  font-size: var(--he-fs-11);
  font-weight: 700;
}
@media (hover: hover) {
  .app-chip:not(.on):hover {
    border-color: #3a464f;
  }
}
@media (max-width: 768px) {
  .app-chip {
    min-height: var(--he-touch-chip);
  }
}
</style>