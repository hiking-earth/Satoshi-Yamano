<!-- 公共装备库面板（components/gear/GearLibraryPanel.vue · v0.8）
  职责：装备页「装备库」分段：展示内置公共装备库（GET /api/gear/library，公开只读，≥18 条），
  支持按品类 chips 过滤 + 关键词（由父页搜索框传入）过滤；卡片显示名称、品类、适用运动、参考价区间
  （明确「品类参考价，非实时价格」）、推荐理由、来源「内置装备库」、更新时间与不确定提示。
  操作：「加入我的装备」（经 ledgerCategory 映射为合法账本类别后 POST /api/gear）、「想买」（写入推荐装备
  并标 wishlist）、「去规划」（跳规划页 AI 模式并预填运动）。红线：不展示虚构品牌型号与购买链接。 -->
<template>
  <view class="lib-panel">
    <view class="lib-toolbar">
      <view class="chip-scroll">
        <view class="chip-row chip-nowrap">
          <AppChip label="全部品类" :selected="category === ''" @change="category = ''" />
          <AppChip v-for="c in categories" :key="c" :label="c" :selected="category === c" @change="category = c" />
        </view>
      </view>
      <text class="lib-count">{{ filtered.length }} 条 · 来源 内置装备库 · 更新 {{ updatedAt || '—' }} · 品类参考价，非实时价格</text>
    </view>

    <AppSkeleton v-if="loading" variant="card" :loading="true" />
    <AppError v-else-if="error" :message="error" title="装备库加载失败" @retry="load" />
    <AppEmpty v-else-if="!filtered.length" title="暂无匹配装备" :desc="query ? '换个关键词，或切换品类查看全部。' : '装备库暂无条目，可稍后重试。'" :cta-text="query || category ? '清除筛选' : '重试'" @cta="clearFilters" />

    <view v-else class="lib-grid">
      <AppCard v-for="item in filtered" :key="item.id" padding="sm" class="lib-card">
        <view class="lib-top">
          <text class="lib-name">{{ item.name }}</text>
          <AppTag tone="accent" :label="item.category" />
        </view>
        <view class="chip-row">
          <AppTag v-for="act in item.activities" :key="act" tone="neutral" :label="act" />
        </view>
        <text class="lib-price">{{ item.priceRange.length >= 2 ? '参考价区间 ¥' + item.priceRange[0] + '–' + item.priceRange[1] : '参考价未核实' }} <text class="lib-price-note">（品类参考价，非实时价格）</text></text>
        <text class="lib-reason">{{ item.reason }}</text>
        <text class="lib-source">来源：{{ item.source }} · 更新 {{ item.updatedAt }}</text>
        <text class="lib-uncertain">{{ item.uncertainty }}</text>
        <view class="lib-actions">
          <AppButton variant="primary" size="sm" icon="plus" :loading="busyId === item.id + ':join'" :disabled="joined[item.id]" @click="joinLedger(item)">{{ joined[item.id] ? '已加入我的装备' : '加入我的装备' }}</AppButton>
          <AppButton variant="ghost" size="sm" icon="star" :loading="busyId === item.id + ':wish'" :disabled="wished[item.id]" @click="wish(item)">{{ wished[item.id] ? '已想买' : '想买' }}</AppButton>
          <AppButton variant="ghost" size="sm" icon="paperplane" @click="goPlan(item)">去规划</AppButton>
        </view>
      </AppCard>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { showToast } from '@/components/ui/feedback';
import { createGear, createGearRecommendation, listGearLibrary, updateGearRecommendationStatus } from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import type { GearLibraryItem } from '@/types';

const props = withDefaults(defineProps<{ query?: string }>(), { query: '' });
const emit = defineEmits<{ (e: 'saved'): void; (e: 'cleared'): void }>();

const items = ref<GearLibraryItem[]>([]);
const categories = ref<string[]>([]);
const category = ref('');
const updatedAt = ref('');
const loading = ref(true);
const error = ref('');
const busyId = ref('');
const joined = reactive<Record<string, boolean>>({});
const wished = reactive<Record<string, boolean>>({});
const LEDGER_CATS = ['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他'];

const filtered = computed(() => {
  const kw = String(props.query || '').trim().toLowerCase();
  return items.value.filter((item) => {
    if (category.value && item.category !== category.value) return false;
    if (kw && !`${item.name} ${item.category} ${item.reason} ${item.activities.join(' ')}`.toLowerCase().includes(kw)) return false;
    return true;
  });
});

function ledgerCategoryOf(item: GearLibraryItem): string {
  if (item.ledgerCategory && LEDGER_CATS.includes(item.ledgerCategory)) return item.ledgerCategory;
  if (LEDGER_CATS.includes(item.category)) return item.category;
  return '其他';
}

async function load(): Promise<void> {
  loading.value = true;
  error.value = '';
  try {
    const data = await listGearLibrary({});
    items.value = data.items || [];
    categories.value = data.categories || [];
    updatedAt.value = data.updatedAt || '';
  } catch (err) {
    error.value = err instanceof Error ? err.message : '装备库加载失败';
  } finally {
    loading.value = false;
  }
}
function clearFilters(): void {
  category.value = '';
  if (props.query) emit('cleared');
  void load();
}
async function joinLedger(item: GearLibraryItem): Promise<void> {
  if (busyId.value || joined[item.id]) return;
  busyId.value = item.id + ':join';
  try {
    const categoryLedger = ledgerCategoryOf(item);
    if (!LEDGER_CATS.includes(categoryLedger)) { showToast('该装备类别暂不支持加入台账', 'warning'); return; }
    const mid = item.priceRange.length >= 2 ? Math.round((item.priceRange[0] + item.priceRange[1]) / 2) : 0;
    await createGear({
      name: item.name, category: categoryLedger, purchasePrice: mid,
      notes: `来自内置装备库；${item.uncertainty}`.slice(0, 300),
    });
    joined[item.id] = true;
    showToast('已加入「我的装备」，可在「我的装备」查看与编辑', 'success');
    emit('saved');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '加入失败，请稍后重试', 'error');
  } finally {
    busyId.value = '';
  }
}
async function wish(item: GearLibraryItem): Promise<void> {
  if (busyId.value || wished[item.id]) return;
  busyId.value = item.id + ':wish';
  try {
    const created = await createGearRecommendation({
      name: item.name, category: item.category, priceRange: item.priceRange, reason: item.reason,
      sourceType: 'builtin', retrievedAt: updatedAt.value, uncertainty: item.uncertainty,
    });
    await updateGearRecommendationStatus(created.item.id, 'wishlist');
    wished[item.id] = true;
    showToast('已标记想买，可在「推荐装备」查看', 'success');
    emit('saved');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '操作失败，请稍后重试', 'error');
  } finally {
    busyId.value = '';
  }
}
function goPlan(item: GearLibraryItem): void {
  navigateSafe(withQuery('/pages/plan/plan', { mode: 'ai', activity: item.activities[0] || '' }));
}

watch(() => props.query, () => { /* 关键词由 computed 过滤，无需重复请求 */ });
onMounted(() => { void load(); });
</script>

<style scoped>
.lib-panel { display: flex; flex-direction: column; gap: 10px; }
.lib-toolbar { display: flex; flex-direction: column; gap: 6px; }
.chip-scroll { width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }
.chip-nowrap { display: flex; flex-wrap: nowrap !important; gap: 6px; padding-bottom: 2px; }
.chip-nowrap > * { flex: none; }
.lib-count { font-size: 12px; color: var(--he-color-muted); line-height: 1.5; }
.lib-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; align-items: start; }
.lib-card { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.lib-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.lib-name { font-size: 15px; font-weight: 800; color: var(--he-color-text); line-height: 1.4; overflow-wrap: anywhere; }
.lib-price { font-size: 13px; font-weight: 800; color: var(--he-color-text); }
.lib-price-note { font-size: 11px; font-weight: 500; color: var(--he-color-muted); }
.lib-reason { font-size: 12.5px; color: var(--he-color-text); line-height: 1.6; }
.lib-source { font-size: 11px; color: var(--he-color-muted); line-height: 1.5; }
.lib-uncertain { font-size: 11px; color: var(--he-color-caution); line-height: 1.5; }
.lib-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 2px; }
@media (max-width: 767px) { .lib-grid { grid-template-columns: 1fr; } }
</style>
