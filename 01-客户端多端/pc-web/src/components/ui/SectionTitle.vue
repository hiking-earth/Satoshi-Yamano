<!-- 区块标题（components/ui/SectionTitle.vue）
  职责：4px 强调绿竖条（高 16、圆角 3）+ 可选本地图标 + 18px/700 标题（移动 16），全站区块标题统一（A01）。
  icon 走 @dcloudio/uni-ui 本地 uni-icons 字体（随包打包，不请求外链字体），用于各页卡片区块标识。 -->
<template>
  <view class="ui-section-title" :class="{ sm: size === 'sm' }">
    <!-- #ifndef APP-NVUE -->
    <UniIcons v-if="icon" :type="icon" :size="size === 'sm' ? 15 : 17" color="#b8f36b" class="ui-section-icon" />
    <!-- #endif -->
    <text>{{ title }}</text>
    <slot name="extra" />
  </view>
</template>

<script setup lang="ts">
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';

withDefaults(defineProps<{
  title: string;
  /** md=18px（默认）；sm=16px（卡内小标题） */
  size?: 'md' | 'sm';
  /** uni-icons 本地图标名（如 person / gear / info） */
  icon?: string;
}>(), { size: 'md', icon: '' });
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
.ui-section-icon {
  flex: none;
  margin-right: -2px;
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
