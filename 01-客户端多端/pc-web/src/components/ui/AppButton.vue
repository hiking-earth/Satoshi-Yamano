<!-- 统一按钮（components/ui/AppButton.vue）
  职责：wd-button 薄封装（L05，同角色按钮全站一套）：primary 绿实心 / ghost 幽灵 / danger 危险 / text 文字；
  三档 lg 44 / md 36 / sm 32（圆角 12/10/10 走 themeVars）；loading 宽度锁定（渲染前测宽设 min-width）
  + 事件守卫单飞（disabled/loading 期间重复触发直接忽略，不只是禁用外观，I01/N51）。
  变体配色集中在 styles/index.css（.app-btn-ghost/.app-btn-danger），页面不写覆盖。
  用法：<AppButton variant="primary" size="lg" :loading="busy" loading-text="生成中…" @click="generate">生成方案</AppButton> -->
<template>
  <view class="app-btn-wrap" :class="{ block }" :style="wrapStyle">
    <wd-button
      :type="wdType"
      :size="wdSize"
      :plain="variant === 'ghost' || variant === 'danger'"
      :round="false"
      :block="block"
      :loading="loading"
      :disabled="disabled || loading"
      :icon="icon"
      :custom-class="variantClass"
      @click="onClick"
    >
      <text v-if="loading && loadingText">{{ loadingText }}</text>
      <slot v-else />
    </wd-button>
  </view>
</template>

<script setup lang="ts">
import { computed, getCurrentInstance, nextTick, onMounted, ref, watch } from 'vue';

const props = withDefaults(defineProps<{
  variant?: 'primary' | 'ghost' | 'danger' | 'text';
  size?: 'lg' | 'md' | 'sm';
  loading?: boolean;
  disabled?: boolean;
  block?: boolean;
  /** wd-icon 图标名（可选） */
  icon?: string;
  /** loading 时替换文案，如「生成中…」「保存中…」 */
  loadingText?: string;
}>(), {
  variant: 'primary',
  size: 'md',
  loading: false,
  disabled: false,
  block: false,
  icon: '',
  loadingText: '',
});

const emit = defineEmits<{ (e: 'click', event: unknown): void }>();

const wdType = computed(() => {
  if (props.variant === 'ghost') return 'default';
  if (props.variant === 'danger') return 'error';
  if (props.variant === 'text') return 'text';
  return 'primary';
});
const wdSize = computed(() => (props.size === 'lg' ? 'large' : props.size === 'sm' ? 'small' : 'medium'));
const variantClass = computed(() => {
  if (props.variant === 'ghost') return 'app-btn-ghost';
  if (props.variant === 'danger') return 'app-btn-danger';
  return '';
});

/** 单飞事件守卫：请求未返回前重复触发直接忽略（disabled 属性 + 守卫双保险） */
function onClick(event: unknown): void {
  if (props.disabled || props.loading) return;
  emit('click', event);
}

/* loading 宽度锁定：缓存非 loading 态实测宽度，进入 loading 时设 min-width，避免按钮跳动（N51） */
const instance = getCurrentInstance();
const measuredWidth = ref(0);
const lockWidth = ref(0);

function measure(): void {
  nextTick(() => {
    try {
      const query = uni.createSelectorQuery().in(instance?.proxy);
      query.select('.app-btn-wrap').boundingClientRect((rect) => {
        const width = (rect as { width?: number } | null)?.width;
        if (width && width > 0) measuredWidth.value = Math.ceil(width);
      }).exec();
    } catch {
      // 查询不可用时退化为固定 min-width（下方 wrapStyle 兜底）
    }
  });
}

onMounted(measure);
watch(() => props.loading, (loading) => {
  if (loading) {
    lockWidth.value = measuredWidth.value;
  } else {
    lockWidth.value = 0;
    measure();
  }
});

const wrapStyle = computed(() => {
  if (lockWidth.value) return { minWidth: `${lockWidth.value}px` };
  return undefined;
});
</script>

<style scoped>
.app-btn-wrap {
  display: inline-flex;
  min-width: 0;
}
.app-btn-wrap.block {
  display: flex;
  width: 100%;
}
</style>