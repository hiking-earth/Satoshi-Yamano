<!-- 键值行（components/ui/KeyValueRow.vue）
  职责：键 74px 11px 次要 / 值 13px 正文（视觉规范 §4.4/§6）；
  mono=true 值走等宽（电话/坐标/日期/金额）；值可换行，键顶对齐。 -->
<template>
  <view class="kv-row">
    <text class="kv-key">{{ label }}</text>
    <view class="kv-val" :class="{ mono }">
      <slot>
        <text>{{ value }}</text>
      </slot>
    </view>
  </view>
</template>

<script setup lang="ts">
withDefaults(defineProps<{
  label: string;
  value?: string | number;
  mono?: boolean;
}>(), {
  value: '',
  mono: false,
});
</script>

<style scoped>
.kv-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 3px 0;
}
.kv-key {
  flex: none;
  width: 74px;
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
  line-height: var(--he-leading-zh);
}
.kv-val {
  flex: 1 1 auto;
  min-width: 0;
  font-size: var(--he-fs-13);
  color: var(--he-color-text);
  line-height: var(--he-leading-zh);
  word-break: break-all;
}
.kv-val.mono {
  font-family: var(--he-font-mono);
}
</style>