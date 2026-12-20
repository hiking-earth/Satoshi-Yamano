<!-- 语义标签（components/ui/AppTag.vue）
  职责：wd-tag 薄封装：语义色走主题变量（绿=稳妥/健康、黄=关注、橙=挑战、红=危险、蓝=信息），
  plain 语义芯片统一 8% 底 + 36% 描边 + 本色字（集中在 index.css）；均带文字（N46）。
  caution 橙与 neutral 灰为 wd-tag 缺失档位，用集中 custom-class 补齐。 -->
<template>
  <wd-tag
    :type="wdType"
    :plain="plain"
    :round="round"
    :custom-class="toneClass"
  >
    <slot>{{ label }}</slot>
  </wd-tag>
</template>

<script setup lang="ts">
import { computed } from 'vue';

const props = withDefaults(defineProps<{
  tone?: 'accent' | 'warn' | 'caution' | 'danger' | 'info' | 'neutral';
  label?: string;
  plain?: boolean;
  round?: boolean;
}>(), {
  tone: 'neutral',
  label: '',
  plain: true,
  round: true,
});

const wdType = computed(() => {
  switch (props.tone) {
    case 'accent': return 'success';
    case 'warn': return 'warning';
    case 'caution': return 'warning';
    case 'danger': return 'danger';
    case 'info': return 'primary'; // wd-tag 无 info 类型，语义色由 .app-tag-info 集中覆盖
    default: return 'default';
  }
});

const toneClass = computed(() => `app-tag-${props.tone}`);
</script>