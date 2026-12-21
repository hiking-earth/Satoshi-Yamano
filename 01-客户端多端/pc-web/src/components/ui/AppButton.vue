<!-- 统一按钮（components/ui/AppButton.vue）
  职责：wd-button 薄封装（L05，同角色按钮全站一套）：primary 绿实心 / ghost 幽灵 / danger 危险 / text 文字；
  三档 lg 44 / md 36 / sm 32（圆角 12/10/10 走 themeVars）；loading 宽度锁定（渲染前测宽设 min-width）
  + 事件守卫单飞（disabled/loading 期间重复触发直接忽略，不只是禁用外观，I01/N51）。
  icon 使用本地 uni-icons 字体（离线随包，不请求外链字体），loading 时隐藏图标并锁定宽度。
  变体配色集中在 styles/index.css（.app-btn-ghost/.app-btn-danger），页面不写覆盖。
  用法：<AppButton variant="primary" size="lg" icon="paperplane" :loading="busy" loading-text="生成中…" @click="generate">生成方案</AppButton> -->
<template>
  <view
    class="app-btn-wrap"
    :class="[{ block }, 'vb-' + variant, 'sz-' + size]"
    :style="wrapStyle"
    role="button"
    data-kbd-own="true"
    :tabindex="disabled || loading ? -1 : 0"
    :aria-disabled="disabled || loading ? 'true' : undefined"
    :aria-busy="loading ? 'true' : undefined"
    @click="onClick"
    @keydown.enter.prevent="onKeydown"
    @keydown.space.prevent="onKeydown"
  >
    <wd-button
      :type="wdType"
      :size="wdSize"
      :plain="variant === 'ghost' || variant === 'danger'"
      :round="false"
      :block="block"
      :loading="loading"
      :disabled="disabled || loading"
      :custom-class="variantClass"
    >
      <template v-if="loading && loadingText">
        <text>{{ loadingText }}</text>
      </template>
      <template v-else>
        <!-- #ifndef APP-NVUE -->
        <UniIcons v-if="icon && !loading" :type="icon" :size="iconSize" :color="iconColor" class="app-btn-icon" />
        <!-- #endif -->
        <slot />
      </template>
    </wd-button>
  </view>
</template>

<script setup lang="ts">
import { computed, getCurrentInstance, nextTick, onMounted, ref, watch } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';

const props = withDefaults(defineProps<{
  variant?: 'primary' | 'ghost' | 'danger' | 'text';
  size?: 'lg' | 'md' | 'sm';
  loading?: boolean;
  disabled?: boolean;
  block?: boolean;
  /** 本地 uni-icons 图标名（可选，如 paperplane / trash / checkmarkempty） */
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
const iconSize = computed(() => (props.size === 'sm' ? 13 : props.size === 'lg' ? 16 : 14));
const iconColor = computed(() => {
  if (props.variant === 'primary') return '#14261C';
  if (props.variant === 'danger') return '#FFFDF7';
  if (props.variant === 'text') return '#1D7A45';
  return '#14261C';
});

/** 单飞事件守卫：请求未返回前重复触发直接忽略（disabled 属性 + 守卫双保险） */
function onClick(event: unknown): void {
  if (props.disabled || props.loading) return;
  emit('click', event);
}

/** 键盘 Enter/Space 激活（wrapper role=button；原生 uni-button 本身不可聚焦） */
function onKeydown(event: unknown): void {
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
.app-btn-icon {
  margin-right: 5px;
  vertical-align: -2px;
}
.app-btn-wrap {
  border-radius: var(--he-control-radius);
}
.app-btn-wrap:focus-visible {
  outline: none;
  box-shadow: var(--he-focus-ring);
}
</style>
