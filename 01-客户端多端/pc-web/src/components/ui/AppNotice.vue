<!-- 语义提示条（components/ui/AppNotice.vue）
  职责：wd-notice-bar 薄封装（视觉规范 §6）：info 蓝 / warn 黄 / danger 红 / ok 绿（官方无 success，
  用 color/backgroundColor props + 集中补丁类 app-notice-ok 实现）。
  规则：wrapable 换行（关键页 notice 不可折叠）、scrollable=false 禁跑马灯（A09 静态可读）、
  12px 文案；closable 才显示关闭。业务页只传 tone/text。 -->
<template>
  <wd-notice-bar
    :type="barType"
    :text="text"
    :wrapable="true"
    :scrollable="false"
    :closable="closable"
    :color="tone === 'ok' ? '#b8f36b' : undefined"
    :background-color="tone === 'ok' ? 'rgba(184, 243, 107, 0.08)' : undefined"
    :custom-class="tone === 'ok' ? 'app-notice-ok' : ''"
    @close="emit('close')"
  />
</template>

<script setup lang="ts">
import { computed } from 'vue';

const props = withDefaults(defineProps<{
  tone?: 'info' | 'warn' | 'danger' | 'ok';
  text: string;
  closable?: boolean;
}>(), {
  tone: 'info',
  closable: false,
});

const emit = defineEmits<{
  (e: 'close'): void;
}>();

/** ok 复用 warning 骨架（图标/布局），配色由 color/backgroundColor + app-notice-ok 覆盖 */
const barType = computed(() => {
  if (props.tone === 'info') return 'info';
  if (props.tone === 'danger') return 'danger';
  return 'warning';
});
</script>