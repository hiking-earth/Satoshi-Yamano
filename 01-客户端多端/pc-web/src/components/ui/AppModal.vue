<!-- 居中模态（components/ui/AppModal.vue）
  职责：wd-popup position=center 薄封装（视觉规范 §5.5）：宽 ≤480、圆角 24、深底 #0b141b、
  shadow-lg（集中补丁类 app-modal-popup）、关闭按钮 ≥44×44。
  断点选型（ux §5.5 / 视觉 §9-16 增补）：adaptive=true 时「打开瞬间」按 768px 选型——
  ≥768 居中模态、<768 自动变为底部 sheet（顶圆角+抓手+safe-area，共用同一深底/焦点令牌）；
  已打开的弹层在窗口尺寸变化时不强制关闭、不切换形态，仅下次打开按新断点选型。
  焦点管理与脏检查同 AppSheet（H5 Tab 锁定/Esc/还原，小程序降级）。
  纯确认场景请直接用 feedback.showConfirm（wd-message-box），不要用本组件。 -->
<template>
  <wd-popup
    :model-value="modelValue"
    :position="asSheet ? 'bottom' : 'center'"
    :close-on-click-modal="false"
    :safe-area-inset-bottom="asSheet"
    :z-index="300"
    :lock-scroll="true"
    :lazy-render="true"
    :duration="motionOff() ? 0 : 280"
    :custom-class="asSheet ? 'app-sheet-popup' : 'app-modal-popup'"
    :custom-style="popupStyle"
    @click-modal="requestClose"
    @after-enter="onOpened"
    @update:model-value="onPopupUpdate"
  >
    <view ref="rootRef" class="app-modal" :class="{ 'as-sheet': asSheet }" role="dialog" aria-modal="true" :aria-label="title" tabindex="-1">
      <view v-if="asSheet" class="app-modal-grip" aria-hidden="true" />
      <view class="app-modal-head">
        <text class="app-modal-title">{{ title }}</text>
        <view class="app-modal-close" role="button" data-kbd-own="true" tabindex="0" aria-label="关闭" @click="requestClose" @keydown.enter.prevent="requestClose" @keydown.space.prevent="requestClose">
          <UniIcons type="close" :size="18" color="currentColor" />
        </view>
      </view>
      <view class="app-modal-body">
        <slot />
      </view>
      <view v-if="!hideFooter" class="app-modal-footer">
        <slot name="footer">
          <AppButton variant="ghost" size="md" @click="onCancel">{{ cancelText }}</AppButton>
          <AppButton
            :variant="danger ? 'danger' : 'primary'"
            size="md"
            :loading="confirmLoading"
            @click="emit('confirm')"
          >{{ confirmText }}</AppButton>
        </slot>
      </view>
    </view>
  </wd-popup>
</template>

<script setup lang="ts">
import { motionOff } from '@/services/motion';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import { computed, onUnmounted, ref, watch } from 'vue';
import AppButton from './AppButton.vue';
import { showConfirm } from './feedback';
import { captureFocus, focusFirst, installFocusTrap, restoreFocus } from './popup-focus';

const props = withDefaults(defineProps<{
  modelValue: boolean;
  title: string;
  /** 模态宽度 px（上限 480，视觉规范硬约束） */
  width?: number;
  confirmText?: string;
  cancelText?: string;
  /** 确认按钮走危险变体 */
  danger?: boolean;
  confirmLoading?: boolean;
  hideFooter?: boolean;
  /** <768 打开时自动切换底部 sheet（仅打开瞬间判定，已打开不切换） */
  adaptive?: boolean;
  /** 有未保存修改：关闭前二次确认 */
  dirty?: boolean;
}>(), {
  width: 480,
  confirmText: '确定',
  cancelText: '取消',
  danger: false,
  confirmLoading: false,
  hideFooter: false,
  adaptive: true,
  dirty: false,
});

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
  (e: 'confirm'): void;
  (e: 'cancel'): void;
  (e: 'close'): void;
}>();

const rootRef = ref<unknown>(null);
const asSheet = ref(false);
let savedFocus: unknown = null;
let uninstallTrap: (() => void) | null = null;
let confirming = false;

/* 打开瞬间按当前窗口宽度选型；打开期间尺寸变化不影响已打开弹层（§9-16） */
watch(() => props.modelValue, (open) => {
  if (open) {
    // 在弹层 DOM 插入前记录触发控件，关闭后可准确归还焦点
    savedFocus = captureFocus();
    let width = 1280;
    try {
      width = uni.getWindowInfo().windowWidth || width;
    } catch {
      // getWindowInfo 不可用时按桌面处理
    }
    asSheet.value = props.adaptive && width < 768;
  }
});

const popupStyle = computed(() => {
  if (asSheet.value) return 'max-height:80vh;';
  const width = Math.min(props.width, 480);
  return `width:${width}px;max-width:92vw;`;
});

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

function onPopupUpdate(value: boolean): void {
  if (!value) requestClose();
}

function onCancel(): void {
  emit('cancel');
  requestClose();
}

onUnmounted(() => {
  if (uninstallTrap) uninstallTrap();
});

defineExpose({ requestClose });
</script>

<style scoped>
.app-modal {
  display: flex;
  flex-direction: column;
  max-height: 80vh;
}
.app-modal-grip {
  width: 36px;
  height: 4px;
  border-radius: var(--he-radius-pill);
  background: rgba(255, 255, 255, 0.22);
  margin: 10px auto 0;
  flex: none;
}
.app-modal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 16px 12px 6px 20px;
  flex: none;
}
.app-modal.as-sheet .app-modal-head {
  padding-top: 10px;
}
.app-modal-title {
  font-size: var(--he-fs-16);
  font-weight: 700;
  color: var(--he-color-text);
  line-height: var(--he-leading-title);
}
.app-modal-close {
  width: var(--he-touch-min);
  height: var(--he-touch-min);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--he-control-radius);
  flex: none;
}
.app-modal-close:active {
  background: rgba(255, 255, 255, 0.06);
}
.app-modal-body {
  /* 底部弹层：正文底部预留 16px，确保滚动到底时提交/取消按钮完整可见（安全区由 wd-popup safe-area 统一让一次） */
  padding: 8px 20px 16px;
  overflow-y: auto;
  flex: 1 1 auto;
  min-height: 0;
}
.app-modal-footer {
  /* 底部弹层吸底按钮区：z-index 300 的弹层整体高于底栏(80)，底栏不会遮挡点击 */
  padding: 12px 20px calc(16px + var(--syz-safe-bottom));
  border-top: 1px solid var(--he-color-border);
  display: flex;
  gap: 12px;
  justify-content: flex-end;
  flex: none;
}
</style>