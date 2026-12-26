<!-- 推荐装备库面板（components/gear/GearRecommendPanel.vue）
  职责：装备页「推荐装备库」分段：搜索 + 来源筛选（全部 / AI 联网 / 论坛收录 / 内置）+ 类别筛选；
  卡片展示名称、类别、参考价区间、推荐理由、来源徽标与来源链接（外链提示离开本站）、抓取/收录时间、
  不确定项；操作「加入我的台账」「想买」「忽略」。
  来源说明：AI 联网条目标注「AI 联网检索 · 请以商家页面为准」；论坛条目显示作者与帖子入口；
  内置条目标注「未联网 · 来自内置装备库」。所有状态写入 /api/gear/recommendations。 -->
<template>
  <view class="rec-panel">
    <view class="rec-toolbar">
      <view v-if="!hideSearch" class="rec-search">
        <input v-model="keyword" class="rec-input" maxlength="60" placeholder="搜索推荐装备 / 理由" aria-label="搜索推荐装备" confirm-type="search" @input="onSearchInput" @confirm="applySearch" />
        <view v-if="keyword" class="rec-clear" role="button" tabindex="0" aria-label="清空搜索" @click="clearSearch" @keydown.enter.prevent="clearSearch">清空</view>
      </view>
      <view class="chip-row">
        <AppChip v-for="s in sourceFilters" :key="s.value" :label="s.label" :selected="source === s.value" @change="setSource(s.value)" />
      </view>
      <view v-if="categoryOptions.length > 1" class="chip-row">
        <AppChip label="全部类别" :selected="category === ''" @change="setCategory('')" />
        <AppChip v-for="c in categoryOptions" :key="c" :label="c" :selected="category === c" @change="setCategory(c)" />
      </view>
    </view>

    <AppSkeleton v-if="loading" variant="card" :loading="true" />
    <AppError v-else-if="error" :message="error" title="推荐装备库加载失败" @retry="load" />
    <view v-else-if="!items.length" class="rec-empty">
      <AppEmpty title="暂无推荐装备" desc="去规划页用 AI 推荐查找装备，或从论坛的「推荐装备」帖中收录；AI 联网结果也会自动进入这里。" cta-text="去 AI 规划" @cta="goAiPlan" />
      <AppButton variant="ghost" size="md" icon="gear" @click="goLibrary">去装备库</AppButton>
    </view>

    <view v-else class="rec-list">
      <AppCard v-for="item in items" :key="item.id" padding="sm" class="rec-item" :class="{ dim: item.status === 'ignored' }">
        <view class="rec-top">
          <text class="rec-name">{{ item.name }}</text>
          <AppTag :tone="sourceTone(item.sourceType)" :label="sourceLabel(item.sourceType)" />
        </view>
        <text class="rec-meta">{{ item.category }}{{ item.priceRange && item.priceRange.length >= 2 ? ' · 参考价区间 ¥' + item.priceRange[0] + '–' + item.priceRange[1] : ' · 参考价未核实' }}{{ item.status === 'wishlist' ? ' · 已标记想买' : item.status === 'ignored' ? ' · 已忽略' : item.status === 'owned' ? ' · 已拥有' : '' }}</text>
        <text class="rec-reason">{{ item.reason }}</text>
        <view class="rec-source-line">
          <text class="rec-source-text">抓取/收录：{{ (item.retrievedAt || item.createdAt || '').replace('T', ' ').slice(0, 16) }}{{ item.sourceTitle ? ' · ' + item.sourceTitle : '' }}</text>
          <view v-if="item.sourceUrl" class="rec-ext" role="link" tabindex="0" aria-label="打开发布来源链接（外部页面）" @click="openExternal(item.sourceUrl)" @keydown.enter.prevent="openExternal(item.sourceUrl)">来源链接（外部页面，将离开本站）</view>
        </view>
        <view v-if="item.sourceType === 'forum'" class="rec-forum">
          <text class="rec-forum-text">来自论坛 · 作者 {{ item.authorName || '山友' }} · 非平台实测，请结合帖子判断</text>
          <AppButton v-if="item.sourcePostId" variant="ghost" size="sm" icon="chat" @click="openPost(item.sourcePostId)">查看帖子</AppButton>
        </view>
        <text v-if="item.sourceType === 'ai'" class="rec-ai-note">AI 联网检索 · 请以商家页面为准</text>
        <text class="rec-uncertain">{{ item.uncertainty || '信息来自推荐来源，请以商家页面和自身情况为准。' }}</text>
        <view class="rec-actions">
          <AppButton variant="primary" size="sm" icon="plus" :loading="busyId === item.id + ':ledger'" :disabled="item.status === 'ignored'" @click="addToLedger(item)">加入我的台账</AppButton>
          <AppButton variant="ghost" size="sm" icon="star" :loading="busyId === item.id + ':wish'" :disabled="item.status === 'ignored' || item.status === 'wishlist'" @click="setStatus(item, 'wishlist')">{{ item.status === 'wishlist' ? '已想买' : '想买' }}</AppButton>
          <AppButton variant="ghost" size="sm" icon="close" :loading="busyId === item.id + ':ignore'" :disabled="item.status === 'ignored'" @click="setStatus(item, 'ignored')">{{ item.status === 'ignored' ? '已忽略' : '忽略' }}</AppButton>
        </view>
      </AppCard>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { showToast } from '@/components/ui/feedback';
import { createGear, listGearRecommendations, updateGearRecommendationStatus } from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import type { GearRecommendation } from '@/types';

const props = withDefaults(defineProps<{ query?: string; hideSearch?: boolean }>(), { query: '', hideSearch: false });
const emit = defineEmits<{ (e: 'saved'): void }>();
const LEDGER_CATEGORIES = ['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他'];

const items = ref<GearRecommendation[]>([]);
const allCategories = ref<string[]>([]);
const loading = ref(true);
const error = ref('');
const keyword = ref('');
const appliedKeyword = ref('');
const source = ref('');
const category = ref('');
const busyId = ref('');
let searchTimer: ReturnType<typeof setTimeout> | undefined;
const sourceFilters = [
  { value: '', label: '全部来源' },
  { value: 'ai', label: 'AI 联网' },
  { value: 'forum', label: '论坛收录' },
  { value: 'builtin', label: '内置' },
];
const categoryOptions = computed(() => allCategories.value);

function sourceLabel(type: string): string {
  return type === 'ai' ? 'AI 联网' : type === 'forum' ? '论坛收录' : '内置装备库';
}
function sourceTone(type: string): 'info' | 'warn' | 'accent' {
  return type === 'ai' ? 'info' : type === 'forum' ? 'warn' : 'accent';
}
async function load(): Promise<void> {
  loading.value = true;
  error.value = '';
  try {
    const data = await listGearRecommendations({ source: source.value, category: category.value, q: appliedKeyword.value });
    items.value = data.items || [];
    // 类别选项按当前来源下的全量列表提取（首次加载或切换来源时）
    if (!category.value && !appliedKeyword.value) {
      allCategories.value = Array.from(new Set(items.value.map((item) => item.category))).filter(Boolean);
    }
  } catch (err) {
    error.value = err instanceof Error ? err.message : '推荐装备库加载失败';
  } finally {
    loading.value = false;
  }
}
function onSearchInput(): void {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => { appliedKeyword.value = keyword.value; void load(); }, 400);
}
function applySearch(): void {
  clearTimeout(searchTimer);
  appliedKeyword.value = keyword.value;
  void load();
}
function clearSearch(): void {
  keyword.value = '';
  appliedKeyword.value = '';
  void load();
}
function setSource(value: string): void {
  source.value = value;
  category.value = '';
  void load();
}
function setCategory(value: string): void {
  category.value = value;
  void load();
}
function openExternal(url: string): void {
  if (!/^https?:\/\//i.test(url)) return;
  // #ifdef H5
  window.open(url, '_blank', 'noopener,noreferrer');
  // #endif
  // #ifndef H5
  uni.setClipboardData({ data: url, success: () => showToast('来源链接已复制，请在浏览器打开', 'success') });
  // #endif
}
function openPost(postId: string): void {
  navigateSafe(withQuery('/pages/forum/detail', { id: postId }));
}
function goAiPlan(): void {
  navigateSafe('/pages/index/index?mode=ai');
}
function goLibrary(): void {
  navigateSafe('/pages/gear/gear?tab=library');
}
async function addToLedger(item: GearRecommendation): Promise<void> {
  if (busyId.value) return;
  busyId.value = item.id + ':ledger';
  try {
    const ledgerMap: Record<string, string> = { 背包: '背负', 安全: '急救', 护具: '其他', 配件: '其他', 饮水: '其他', 消耗品: '其他', 推荐: '其他' };
    const mapped = item.ledgerCategory && LEDGER_CATEGORIES.includes(item.ledgerCategory) ? item.ledgerCategory
      : (LEDGER_CATEGORIES.includes(item.category) ? item.category : (ledgerMap[item.category] || '其他'));
    const category = mapped;
    const price = item.priceRange && item.priceRange.length >= 2 ? Math.round((item.priceRange[0] + item.priceRange[1]) / 2) : 0;
    await createGear({
      name: item.name, category, brand: '', size: '', purchaseDate: '', notes: `来自推荐装备库：${item.reason}`.slice(0, 300),
      purchasePrice: price, uses: 0, distanceKm: 0, washCount: 0,
    });
    await updateGearRecommendationStatus(item.id, 'owned');
    item.status = 'owned';
    showToast('已加入「我的装备」台账', 'success');
    emit('saved');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '加入台账失败，请稍后重试', 'error');
  } finally {
    busyId.value = '';
  }
}
async function setStatus(item: GearRecommendation, status: 'wishlist' | 'ignored'): Promise<void> {
  if (busyId.value) return;
  busyId.value = item.id + ':' + (status === 'wishlist' ? 'wish' : 'ignore');
  try {
    const result = await updateGearRecommendationStatus(item.id, status);
    item.status = result.item.status;
    showToast(status === 'wishlist' ? '已标记想买' : '已忽略该推荐', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '操作失败，请稍后重试', 'error');
  } finally {
    busyId.value = '';
  }
}

watch(() => props.query, (value) => {
  // v0.8：父页统一搜索框（装备页顶部）传入关键词；400ms 防抖已在父页完成
  const next = String(value || '').trim();
  keyword.value = next;
  if (appliedKeyword.value === next) return;
  appliedKeyword.value = next;
  void load();
});

onMounted(() => {
  if (props.query) { keyword.value = props.query; appliedKeyword.value = props.query; }
  void load();
});
defineExpose({ reload: load });
</script>

<style scoped>
.rec-panel { display: flex; flex-direction: column; gap: 12px; }
.rec-toolbar { display: flex; flex-direction: column; gap: 8px; }
.rec-search { display: flex; align-items: center; gap: 8px; background: var(--he-color-panel); border: 2px solid var(--he-color-border); border-radius: 999px; box-shadow: 2px 2px 0 var(--pop-ink); padding: 0 8px 0 16px; min-height: 46px; }
.rec-input { flex: 1; min-width: 0; border: 0; outline: none; background: transparent; font-size: 14px; font-weight: 600; color: var(--he-color-text); height: 44px; }
.rec-search:focus-within { box-shadow: var(--he-focus-ring), 2px 2px 0 var(--pop-ink); }
.rec-clear { font-size: 12px; font-weight: 700; padding: 6px 10px; border-radius: 999px; background: var(--he-color-surface); color: var(--he-color-text); cursor: pointer; min-height: 44px; display: inline-flex; align-items: center; }
.rec-empty { display: flex; flex-direction: column; align-items: center; gap: 4px; }
.rec-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 12px; align-items: start; }
.rec-item { display: flex; flex-direction: column; gap: 5px; }
.rec-item.dim { opacity: 0.62; }
.rec-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.rec-name { font-size: 15px; font-weight: 800; color: var(--he-color-text); overflow-wrap: anywhere; }
.rec-meta { font-size: 12px; font-weight: 500; color: var(--he-color-muted); }
.rec-reason { font-size: 13px; line-height: 1.65; color: var(--he-color-text); }
.rec-source-line { display: flex; flex-direction: column; gap: 2px; }
.rec-source-text { font-size: 11.5px; color: var(--he-color-muted); line-height: 1.5; }
.rec-ext { font-size: 12px; font-weight: 600; color: var(--he-link); text-decoration: underline; cursor: pointer; min-height: 44px; display: inline-flex; align-items: center; }
.rec-forum { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; padding: 6px 8px; border-radius: 12px; background: var(--he-color-surface); border: 1.5px solid var(--he-line); }
.rec-forum-text { font-size: 11.5px; font-weight: 700; color: var(--he-color-text); flex: 1; min-width: 140px; }
.rec-ai-note { font-size: 11.5px; font-weight: 600; color: var(--he-color-caution); }
.rec-uncertain { font-size: 11.5px; color: var(--he-color-muted); line-height: 1.55; }
.rec-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
@media (max-width: 560px) { .rec-list { grid-template-columns: 1fr; } }
</style>
