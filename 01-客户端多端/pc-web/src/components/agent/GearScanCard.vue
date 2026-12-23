<!-- 识别结果对话卡片（components/agent/GearScanCard.vue）
  职责：在 Agent 对话流中展示一次拍照识别装备的结果摘要（数量、条目、不确定项与入库状态标签）。
  隐私：不保存、不展示原始图片数据（仅用内联 SVG 相机插画作缩略图），避免把照片写进对话历史。 -->
<template>
  <view class="scan-card">
    <view class="scan-thumb" aria-hidden="true">
      <svg viewBox="0 0 64 64" width="40" height="40"><rect x="8" y="16" width="48" height="36" rx="9" fill="none" stroke="currentColor" stroke-width="3" /><circle cx="32" cy="34" r="9" fill="none" stroke="currentColor" stroke-width="3" /><path d="M22 16l3-6h14l3 6" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round" /></svg>
    </view>
    <view class="scan-main">
      <view class="scan-top">
        <text class="scan-title">{{ title }}</text>
        <text class="scan-status" :class="statusTone">{{ statusLabel }}</text>
      </view>
      <text v-if="card.sceneNote" class="scan-note">{{ card.sceneNote }}</text>
      <view v-for="(item, index) in card.items.slice(0, 6)" :key="index" class="scan-row">
        <text class="scan-item-name">{{ item.name }}</text>
        <text class="scan-item-meta">{{ item.category }} · {{ Math.round((item.confidence || 0) * 100) }}%</text>
      </view>
      <text v-if="card.uncertain?.length" class="scan-uncertain">不确定项：{{ card.uncertain.join('；') }}</text>
      <view v-if="savedCount > 0" class="scan-actions">
        <AppButton variant="ghost" size="sm" icon="gear" @click="goGear">查看我的装备</AppButton>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import AppButton from '@/components/ui/AppButton.vue';
import { navigateSafe } from '@/services/nav';
import type { GearScanItem } from '@/types';

const props = defineProps<{
  card: {
    scanId: string;
    items: GearScanItem[];
    sceneNote: string;
    uncertain: string[];
    savedCount?: number;
    saved?: boolean;
    failed?: boolean;
  };
}>();

const title = computed(() => {
  if (props.card.failed) return '识别未完成';
  const count = props.card.items?.length || 0;
  return count ? `识别到 ${count} 件装备` : '未识别到装备';
});
const savedCount = computed(() => props.card.savedCount || 0);
const statusLabel = computed(() => {
  if (props.card.failed) return '失败';
  if (savedCount.value > 0) return `已入库 ${savedCount.value} 件`;
  return '待确认';
});
const statusTone = computed(() => {
  if (props.card.failed) return 'danger';
  if (savedCount.value > 0) return 'done';
  return 'pending';
});
function goGear(): void { navigateSafe('/pages/gear/gear'); }
</script>

<style scoped>
.scan-card {
  display: flex; gap: 10px; padding: 10px; border-radius: 18px;
  background: var(--he-color-panel); border: 2px solid var(--he-color-border); box-shadow: 2px 2px 0 var(--pop-ink);
}
.scan-thumb {
  width: 64px; height: 64px; flex: none; border-radius: 16px; display: grid; place-items: center;
  background: var(--he-color-surface); color: var(--he-color-text); border: 2px solid var(--he-color-border);
}
.scan-main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 4px; }
.scan-top { display: flex; align-items: center; justify-content: space-between; gap: 6px; flex-wrap: wrap; }
.scan-title { font-size: 13px; font-weight: 800; color: var(--he-color-text); }
.scan-status { font-size: 11px; font-weight: 800; padding: 2px 8px; border-radius: 999px; border: 1.5px solid var(--he-color-border); }
.scan-status.pending { background: var(--he-color-warning, #FFD43B); color: #14261C; }
.scan-status.done { background: var(--he-color-accent); color: var(--he-color-on-accent, #14261C); }
.scan-status.danger { background: var(--he-color-danger, #E5484D); color: #fff; }
.scan-note { font-size: 11px; color: var(--he-color-muted); line-height: 1.5; }
.scan-row { display: flex; justify-content: space-between; gap: 8px; font-size: 12px; }
.scan-item-name { font-weight: 700; color: var(--he-color-text); overflow-wrap: anywhere; }
.scan-item-meta { color: var(--he-color-muted); flex: none; }
.scan-uncertain { font-size: 11px; color: var(--he-color-caution); line-height: 1.5; }
.scan-actions { margin-top: 4px; }
</style>
