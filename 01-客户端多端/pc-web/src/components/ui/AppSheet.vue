<!-- 底部弹层（components/ui/AppSheet.vue）
  职责：wd-popup position=bottom 薄封装（视觉规范 §5.5）：顶圆角 24 + 抓手 36×4 + safe-area、
  深底 #0b141b（集中补丁类 app-sheet-popup）、遮罩点击/Esc 统一走脏检查关闭。
  焦点（ux I11/N58）：H5 打开移入首字段 + Tab 锁定 + Esc 请求关闭 + 关闭还原焦点（popup-focus.ts）；
  小程序/App 无 DOM 焦点管理，输入 auto-focus 由页面自行传入（N32 降级）。
  dirty=true 时任何关闭请求先弹「放弃修改？」确认，取消则保持打开（0 请求，N54）。 -->
<template>
  <wd-popup
    :model-value="modelValue"
    position="bottom"
    :close-on-click-modal="false"
    :safe-area-inset-bottom="true"
    :z-index="300"
    :lock-scroll="true"
    :lazy-render="true"
    :duration="motionOff() ? 0 : 280"
    custom-class="app-sheet-popup"
    :custom-style="popupStyle"
    @click-modal="requestClose"
    @after-enter="onOpened"
    @update:model-value="onPopupUpdate"
  >
    <view ref="rootRef" class="app-sheet" role="dialog" aria-modal="true" :aria-label="title || '弹层'" tabindex="-1">
      <view class="app-sheet-grip" aria-hidden="true" />
      <view class="app-sheet-head">
        <text class="app-sheet-title">{{ title }}</text>
        <view class="app-sheet-close" role="button" data-kbd-own="true" tabindex="0" aria-label="关闭" @click="requestClose" @keydown.enter.prevent="requestClose" @keydown.space.prevent="requestClose">
          <UniIcons type="close" :size="18" color="currentColor" />
        </view>
      </view>
      <view class="app-sheet-body">
        <slot />
      </view>
      <view v-if="$slots.footer" class="app-sheet-footer">
        <slot name="footer" />
      </view>
    </view>
  </wd-popup>
</template>

<script setup lang="ts">
import { motionOff } from '@/services/motion';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import { computed, onUnmounted, ref, watch } from 'vue';
import { showConfirm } from './feedback';
import { captureFocus, focusFirst, installFocusTrap, restoreFocus } from './popup-focus';

const props = withDefaults(defineProps<{
  modelValue: boolean;
  title?: string;
  /** 弹层高度（CSS 值，如 '70vh'）；缺省自适应内容，最高 80vh */
  height?: string;
  /** 有未保存修改：关闭前二次确认 */
  dirty?: boolean;
}>(), {
  title: '',
  height: '',
  dirty: false,
});

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
  (e: 'close'): void;
}>();

const rootRef = ref<unknown>(null);
let savedFocus: unknown = null;
let uninstallTrap: (() => void) | null = null;
let confirming = false;

const popupStyle = computed(() => (props.height ? `height:${props.height};` : 'max-height:80vh;'));

/* 打开前记录触发控件，关闭后归还焦点 */
watch(() => props.modelValue, (open) => {
  if (open) savedFocus = captureFocus();
});

/** 解析模板 ref 到 DOM 根（H5 下 view 是组件实例，取 $el；其他端返回 null） */
function resolveRoot(): unknown {
  // #ifdef H5
  const raw = rootRef.value as { $el?: unknown } | null;
  return raw && typeof raw === 'object' && '$el' in raw ? raw.$el : raw;
  // #endif
  // #ifndef H5
  return null;
  // #endif
}

function onOpened(): void {
  if (!savedFocus) savedFocus = captureFocus();
  const root = resolveRoot();
  focusFirst(root);
  uninstallTrap = installFocusTrap(root, requestClose);
}

function teardownFocus(): void {
  if (uninstallTrap) {
    uninstallTrap();
    uninstallTrap = null;
  }
  restoreFocus(savedFocus);
  savedFocus = null;
}

/** 统一关闭入口：脏检查 → 确认后才真正关闭 */
async function requestClose(): Promise<void> {
  if (confirming) return;
  if (props.dirty) {
    confirming = true;
    const discard = await showConfirm({
      title: '放弃修改？',
      msg: '当前编辑尚未保存，关闭后修改将丢失。',
      confirmButtonText: '放弃修改',
      cancelButtonText: '继续编辑',
    });
    confirming = false;
    if (!discard) return;
  }
  doClose();
}

function doClose(): void {
  teardownFocus();
  emit('update:modelValue', false);
  emit('close');
}

/** wd-popup 内部关闭（如返回手势）同样走脏检查；未确认时强制回弹为打开 */
function onPopupUpdate(value: boolean): void {
  if (!value) requestClose();
}

onUnmounted(() => {
  if (uninstallTrap) uninstallTrap();
});

defineExpose({ requestClose });
</script>

<style scoped>
.app-sheet {
  display: flex;
  flex-direction: column;
  max-height: 80vh;
}
.app-sheet-grip {
  width: 36px;
  height: 4px;
  border-radius: var(--he-radius-pill);
  background: rgba(255, 255, 255, 0.22);
  margin: 10px auto 0;
  flex: none;
}
.app-sheet-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 16px 6px 20px;
  flex: none;
}
.app-sheet-title {
  font-size: var(--he-fs-16);
  font-weight: 700;
  color: var(--he-color-text);
  line-height: var(--he-leading-title);
}
.app-sheet-close {
  width: var(--he-touch-min);
  height: var(--he-touch-min);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--he-control-radius);
  flex: none;
}
.app-sheet-close:active {
  background: rgba(255, 255, 255, 0.06);
}
.app-sheet-body {
  padding: 8px 20px 16px;
  overflow-y: auto;
  flex: 1 1 auto;
  min-height: 0;
}
.app-sheet-footer {
  padding: 12px 20px 16px;
  border-top: 1px solid var(--he-color-border);
  display: flex;
  gap: 12px;
  justify-content: flex-end;
  flex: none;
}
</style>