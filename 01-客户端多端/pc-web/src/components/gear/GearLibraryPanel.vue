<!-- 公共装备库面板（components/gear/GearLibraryPanel.vue · v0.8）
  职责：装备页「装备库」分段：展示内置公共装备库（GET /api/gear/library，公开只读，≥18 条），
  支持按品类 chips 过滤 + 关键词（由父页搜索框传入）过滤；卡片显示名称、品类、适用运动、参考价区间
  （明确「品类参考价，非实时价格」）、推荐理由、来源「内置装备库」、更新时间与不确定提示。
  操作：「加入我的装备」（经 ledgerCategory 映射为合法账本类别后 POST /api/gear）、「想买」（写入推荐装备
  并标 wishlist）、「去规划」（跳规划页 AI 模式并预填运动）。红线：不展示虚构品牌型号与购买链接。 -->
<template>
  <view class="lib-panel">
    <!-- v0.9 顺序：分类 chips（横向滑动+渐隐）→ 统计/唯一免责说明行 → 列表 -->
    <view class="lib-toolbar">
      <text class="swipe-tip">左右滑动查看更多品类 →</text>
      <view class="chip-scroll">
        <view class="chip-row chip-nowrap">
          <AppChip label="全部品类" :selected="category === ''" @change="category = ''" />
          <AppChip v-for="c in categoryChips" :key="c" :label="c" :selected="category === c" @change="category = c" />
        </view>
      </view>
      <text class="lib-count">{{ filtered.length }} 条 · 来源 内置装备库 · 更新 {{ updatedAt || '—' }} · 品类参考价，非实时价格；不含具体品牌型号与购买链接，以商家页面与自身需求为准</text>
    </view>

    <AppSkeleton v-if="loading" variant="card" :loading="true" />
    <AppError v-else-if="error" :message="error" title="装备库加载失败" @retry="load" />
    <AppEmpty v-else-if="!filtered.length" title="暂无匹配装备" :desc="query || category ? '换个关键词，或切换品类查看全部。' : '装备库暂无条目，可稍后重试。'" :cta-text="query || category ? '清除筛选' : '重试'" @cta="clearFilters" />

    <view v-else class="lib-grid">
      <AppCard v-for="item in filtered" :key="item.id" padding="sm" class="lib-card">
        <view class="lib-top">
          <text class="lib-name">{{ item.name }}</text>
          <AppTag tone="accent" :label="item.category" />
        </view>
        <view class="chip-row lib-act-row">
          <AppTag v-for="act in item.activities.slice(0, 2)" :key="act" tone="neutral" :label="act" />
          <AppTag v-if="item.activities.length > 2" tone="neutral" :label="'+' + (item.activities.length - 2)" />
        </view>
        <text class="lib-price">{{ item.priceRange.length >= 2 ? '参考价 ¥' + item.priceRange[0] + '–' + item.priceRange[1] : '参考价未核实' }}<text class="lib-price-note"> · 品类参考价</text></text>
        <text class="lib-reason">{{ item.reason }}</text>
        <text class="lib-source">来源：{{ item.source }} · 更新 {{ item.updatedAt }}</text>
        <view class="lib-actions">
          <AppButton variant="primary" size="sm" icon="plus" :loading="busyId === item.id + ':join'" :disabled="joined[item.id]" @click="joinLedger(item)">{{ joined[item.id] ? '已加入我的装备' : '加入我的装备' }}</AppButton>
          <AppButton variant="ghost" size="sm" icon="star" :loading="busyId === item.id + ':wish'" :disabled="wished[item.id]" @click="wish(item)">{{ wished[item.id] ? '已想买' : '想买' }}</AppButton>
          <text class="lib-go" role="button" tabindex="0" @click="goPlan(item)" @keydown.enter.prevent="goPlan(item)" @keydown.space.prevent="goPlan(item)">去规划 ›</text>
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

/**
 * 分类 chips 按 API 实际返回顺序（贴合数据原有排列），只保留有数据的原始分类值（含饮水/消耗品），
 * 不合并安全/护具、不新增空分类；若个别数据分类不在 API 列表尾部补齐，避免漏项。
 */
const categoryChips = computed(() => {
  const present = new Set(items.value.map((item) => item.category).filter(Boolean));
  const ordered = categories.value.filter((c) => present.has(c));
  for (const c of present) if (!ordered.includes(c)) ordered.push(c);
  return ordered;
});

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
  navigateSafe(withQuery('/pages/index/index', { mode: 'ai', activity: item.activities[0] || '' }));
}

watch(() => props.query, () => { /* 关键词由 computed 过滤，无需重复请求 */ });
onMounted(() => { void load(); });
</script>

<style scoped>
.lib-panel { display: flex; flex-direction: column; gap: 10px; }
.lib-toolbar { display: flex; flex-direction: column; gap: 6px; }
.lib-count { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.55; text-wrap: pretty; }
.lib-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; align-items: start; }
.lib-card { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.lib-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.lib-name { font-size: 15px; font-weight: 700; color: var(--he-color-text); line-height: 1.4; overflow-wrap: anywhere; }
.lib-act-row { gap: 5px; }
.lib-price { font-size: 13px; font-weight: 700; color: var(--he-color-text); font-family: var(--he-font-num); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.lib-price-note { font-family: var(--he-font-sans); font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); white-space: nowrap; }
.lib-reason { font-size: 12.5px; font-weight: 500; color: var(--he-color-text); line-height: 1.6; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; text-wrap: pretty; }
.lib-source { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.5; }
.lib-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 4px; padding-top: 8px; border-top: 1px solid var(--he-line); }
.lib-go { margin-left: auto; min-height: 44px; display: inline-flex; align-items: center; padding: 0 4px; font-size: 12.5px; font-weight: 700; color: var(--he-link); cursor: pointer; white-space: nowrap; }
.lib-go:focus-visible { outline: 3px solid var(--he-color-caution); outline-offset: 2px; border-radius: 8px; }
/* 装备库列数（v0.9）：≤767 单列；768–1023 两列；1024–1399 两列（窄）/三列；1400–1679 三列；≥1680 四列（四列时卡片更紧凑） */
@media (max-width: 1399px) and (min-width: 1024px) { .lib-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (min-width: 1400px) and (max-width: 1679px) { .lib-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (min-width: 1680px) { .lib-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
@media (min-width: 768px) and (max-width: 1023px) { .lib-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 767px) { .lib-grid { grid-template-columns: 1fr; } .lib-card { padding: 12px !important; } }
</style>
