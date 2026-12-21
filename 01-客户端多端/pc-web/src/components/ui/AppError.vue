<!-- 错误态（components/ui/AppError.vue）
  职责：图标 + 标题 + 中文 message + 重试幽灵按钮（视觉规范 §5.7）。
  图标使用本地 uni-icons（离线随包，避免 wd-icon 外链字体被 CSP 拦截）；
  message 必须是中文用户文案（后端/演示层已翻译），不暴露英文堆栈/错误码；
  与空态/骨架共用版式位置，切换不跳动（A09）。 -->
<template>
  <view class="app-error">
    <!-- #ifndef APP-NVUE -->
    <UniIcons type="info" :size="36" color="#ffd166" />
    <!-- #endif -->
    <text class="app-error-title">{{ title }}</text>
    <text class="app-error-msg">{{ message }}</text>
    <AppButton variant="ghost" size="md" icon="loop" class="app-error-retry" @click="emit('retry')">
      {{ retryText }}
    </AppButton>
  </view>
</template>

<script setup lang="ts">
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import AppButton from './AppButton.vue';

withDefaults(defineProps<{
  message: string;
  title?: string;
  retryText?: string;
}>(), {
  title: '加载失败',
  retryText: '重试',
});

const emit = defineEmits<{
  (e: 'retry'): void;
}>();
</script>

<style scoped>
.app-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 32px 16px;
  gap: 8px;
}
.app-error-title {
  font-size: var(--he-fs-16);
  font-weight: 700;
  color: var(--he-color-text);
}
.app-error-msg {
  font-size: var(--he-fs-13);
  color: var(--he-color-muted);
  max-width: 32em;
  line-height: var(--he-leading-zh);
}
.app-error-retry {
  margin-top: 8px;
}
</style>
