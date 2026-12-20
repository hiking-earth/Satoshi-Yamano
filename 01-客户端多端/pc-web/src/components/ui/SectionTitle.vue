<!-- 区块标题（components/ui/SectionTitle.vue）
  职责：4px 强调绿竖条（高 16、圆角 3）+ 18px/700 标题（移动 16），全站区块标题统一（A01）。 -->
<template>
  <view class="ui-section-title" :class="{ sm: size === 'sm' }">
    <text>{{ title }}</text>
    <slot name="extra" />
  </view>
</template>

<script setup lang="ts">
withDefaults(defineProps<{
  title: string;
  /** md=18px（默认）；sm=16px（卡内小标题） */
  size?: 'md' | 'sm';
}>(), { size: 'md' });
</script>

<style scoped>
.ui-section-title {
  display: flex;
  align-items: center;
  gap: var(--he-space-2);
  font-size: var(--he-fs-18);
  font-weight: 700;
  color: var(--he-color-text);
  letter-spacing: var(--he-tracking-zh-title);
  margin-bottom: 10px;
}
.ui-section-title::before {
  content: "";
  width: 4px;
  height: 16px;
  border-radius: 3px;
  background: var(--he-color-accent);
  flex: none;
}
.ui-section-title.sm {
  font-size: var(--he-fs-16);
}
@media (max-width: 768px) {
  .ui-section-title {
    font-size: var(--he-fs-16);
  }
}
</style>