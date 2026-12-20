<!-- 页头（components/ui/PageHeader.vue）
  职责：除首页外 7 页统一页头（A01）：eyebrow 11px 大写短词字距 1.6px → 标题 28px/800（移动 22）
  → 说明 13px 次要色 max-width 36em → 右侧动作槽（≤1 主 + 1 次按钮）。 -->
<template>
  <view class="page-header">
    <view class="page-header-main">
      <view v-if="eyebrow" class="page-header-eyebrow">{{ eyebrow }}</view>
      <view class="page-header-title">{{ title }}</view>
      <view v-if="desc" class="page-header-desc">{{ desc }}</view>
    </view>
    <view class="page-header-actions">
      <slot name="actions" />
    </view>
  </view>
</template>

<script setup lang="ts">
defineProps<{
  /** 大写短词 eyebrow，如「GEAR LEDGER」 */
  eyebrow?: string;
  title: string;
  desc?: string;
}>();
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--he-space-4);
  flex-wrap: wrap;
  padding: var(--he-space-4) 0 var(--he-space-6);
}
.page-header-main {
  min-width: 0;
  flex: 1 1 320px;
}
.page-header-eyebrow {
  font-size: var(--he-fs-11);
  letter-spacing: var(--he-tracking-eyebrow);
  text-transform: uppercase;
  color: var(--he-color-muted);
  margin-bottom: var(--he-space-1);
}
.page-header-title {
  font-size: var(--he-fs-28);
  font-weight: 800;
  line-height: var(--he-leading-title);
  letter-spacing: var(--he-tracking-zh-title);
  color: var(--he-color-text);
}
.page-header-desc {
  font-size: var(--he-fs-13);
  color: var(--he-color-muted);
  line-height: var(--he-leading-zh);
  max-width: 36em;
  margin-top: var(--he-space-2);
}
.page-header-actions {
  display: flex;
  align-items: center;
  gap: var(--he-space-2);
  flex-wrap: wrap;
}
@media (max-width: 768px) {
  .page-header-title {
    font-size: var(--he-fs-22);
  }
}
</style>