<!-- 品牌卡片（components/ui/AppCard.vue）
  职责：自建渐变玻璃卡（L06 品牌级）：160° 渐变 + 描边 + 两层阴影 + 顶部高光/底部暗边；
  selected 角色色 2px 顶边 + 内高光 + 描边亮（稳妥绿/挑战橙/保底蓝）；hoverable 上浮 2px（仅 hover:hover）。
  纪律：同排等高由父级 grid stretch 保证；底部动作用 margin-top:auto（A08/N41）。 -->
<template>
  <view
    class="app-card"
    :class="[roleClass, { selected, hoverable, compact: padding === 'sm', clickable }]"
    :role="clickable ? 'button' : undefined"
    :data-kbd-own="clickable ? 'true' : undefined"
    :tabindex="clickable ? 0 : undefined"
    :aria-disabled="clickable ? 'false' : undefined"
    @click="emit('click', $event)"
    @keydown.enter.prevent="onKeyClick"
    @keydown.space.prevent="onKeyClick"
  >
    <slot />
  </view>
</template>

<script setup lang="ts">
import { computed } from 'vue';

const props = withDefaults(defineProps<{
  selected?: boolean;
  /** 方案角色色：steady 绿 / challenge 橙 / bailout 蓝 */
  role?: 'steady' | 'challenge' | 'bailout' | '';
  hoverable?: boolean;
  /** md=20/14（默认）；sm=12（卡内嵌套块，最多两层 N03） */
  padding?: 'md' | 'sm';
  /** 整卡可点击：补齐 role=button / tabindex / Enter·Space 激活（路线卡、方案卡） */
  clickable?: boolean;
}>(), {
  selected: false,
  role: '',
  hoverable: false,
  padding: 'md',
  clickable: false,
});

const emit = defineEmits<{ (e: 'click', event: unknown): void }>();

function onKeyClick(event: unknown): void {
  emit('click', event);
}

const roleClass = computed(() => (props.role ? `role-${props.role}` : ''));
</script>

<style scoped>
.app-card {
  --card-role: var(--he-color-accent);
  --card-role-rgb: var(--he-color-accent-rgb);
  position: relative;
  display: flex;
  flex-direction: column;
  border-radius: var(--he-card-radius);
  border: 1px solid var(--he-color-border);
  background: var(--he-grad-card);
  padding: var(--he-card-padding);
  box-shadow: var(--he-shadow-sm), var(--he-card-highlight), var(--he-card-bottom-edge);
  transition: transform var(--he-duration-fast) var(--he-ease-out), border-color var(--he-duration-fast) var(--he-ease-out), box-shadow var(--he-duration-fast) var(--he-ease-out);
  min-width: 0;
}
.app-card.compact {
  padding: var(--he-space-3);
}
.app-card.role-challenge {
  --card-role: var(--he-color-caution);
  --card-role-rgb: var(--he-color-caution-rgb);
}
.app-card.role-bailout {
  --card-role: var(--he-color-info);
  --card-role-rgb: var(--he-color-info-rgb);
}
.app-card.selected {
  border-color: rgba(var(--card-role-rgb), 0.4);
  border-top: 2px solid var(--card-role);
  box-shadow: var(--he-shadow-md), inset 0 1px 0 rgba(var(--card-role-rgb), 0.25), var(--he-card-bottom-edge);
}
.app-card:active {
  transform: translateY(1px);
}
.app-card.clickable {
  cursor: pointer;
}
.app-card.clickable:focus-visible {
  outline: none;
  box-shadow: var(--he-focus-ring), var(--he-shadow-sm);
}
@media (hover: hover) {
  .app-card.hoverable:hover {
    transform: translateY(-2px);
    border-color: #3a464f;
    box-shadow: var(--he-shadow-md), var(--he-card-highlight), var(--he-card-bottom-edge);
  }
}
@media (max-width: 560px) {
  .app-card {
    padding: var(--he-card-padding-mobile);
  }
}
</style>