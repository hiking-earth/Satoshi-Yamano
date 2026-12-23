<!-- 装备账本（pages/gear/gear.vue）
  职责：v4 装备账本（I07）——汇总条（件数/累计投入/需关注，>0 警示色）、分类筛选、需关注置顶卡片；
  卡片含健康徽标（颜色+文字）、带关注/更换阈值刻度的健康进度条、次均/每公里成本、健康说明与编辑/删除；
  新增/编辑走 AppModal（<768 自动底部 sheet）严格校验 name 必填与数值非负，成功用返回 item 就地更新并静默刷新汇总；
  删除二次确认（取消 0 DELETE），失败内联提示。 -->
<template>
  <PageShell active="gear" :version="version">
    <PageHeader icon="gear" eyebrow="GEAR LEDGER" title="装备" desc="记录使用成本与维护进度；检查和更换提示仅供参考，足垫与装备均非医疗器械。">
      <template #actions>
        <AppButton variant="ghost" size="md" icon="camera" @click="openCamera">拍照入库</AppButton>
        <AppButton variant="primary" size="md" icon="plus" @click="openCreate">登记装备</AppButton>
      </template>
    </PageHeader>

    <!-- v0.4 分段：我的装备（原台账全部功能）| 推荐装备库（AI 联网 / 论坛收录 / 内置） -->
    <view class="gear-tabs" role="tablist" aria-label="装备模块">
      <view class="gear-tab" :class="{ on: gearTab === 'mine' }" role="tab" tabindex="0" :aria-selected="gearTab === 'mine' ? 'true' : 'false'" @click="gearTab = 'mine'" @keydown.enter.prevent="gearTab = 'mine'">我的装备</view>
      <view class="gear-tab" :class="{ on: gearTab === 'recs' }" role="tab" tabindex="0" :aria-selected="gearTab === 'recs' ? 'true' : 'false'" @click="gearTab = 'recs'" @keydown.enter.prevent="gearTab = 'recs'">推荐装备库</view>
    </view>
    <!-- 拍照识别入口（库存流程见 AgentCamera：预览→识别→确认卡→批量入库） -->
    <AgentCamera ref="cameraRef" hide-trigger @saved="onScanSaved" />

    <view v-if="gearTab === 'mine'">

    <view v-if="loadedOnce" class="summary-bar">
      <AppCard padding="sm" class="summary-card"><MetricTile icon="list" label="已登记装备" :value="summary.count" unit="件" /></AppCard>
      <AppCard padding="sm" class="summary-card"><MetricTile icon="wallet" label="累计投入" :value="'¥' + summary.totalCost" /></AppCard>
      <AppCard padding="sm" class="summary-card"><MetricTile icon="notification" label="需要关注 / 更换" :value="summary.attention" unit="件" :tone="summary.attention > 0 ? 'warn' : 'accent'" :alert="summary.attention > 0" /></AppCard>
    </view>
    <text v-if="items.length" class="summary-note">关注/更换阈值：鞋靴 450/650km · 鞋垫 70/100 次 · 匹配袜 30/45 洗 · 其他 200 次；次均成本=购入价/使用次数，每公里成本=购入价/累计里程。</text>

    <view v-if="items.length" class="filter-row">
      <AppChip :label="listMode ? '卡片视图' : '列表视图'" @change="listMode=!listMode" />
      <AppChip label="全部" :selected="categoryFilter === ''" @change="categoryFilter = ''" />
      <AppChip v-for="c in categories" :key="c" :label="c" :selected="categoryFilter === c" @change="categoryFilter = c" />
    </view>

    <AppSkeleton v-if="loading" variant="card" :loading="true" />
    <AppError v-else-if="error && !items.length" :message="error" title="装备账本加载失败" @retry="load" />
    <AppEmpty v-else-if="!filteredItems.length" pack :title="categoryFilter ? '该分类暂无装备' : '还没有装备记录'" :desc="categoryFilter ? '切换分类或登记一件新装备。' : '登记鞋靴、鞋垫或匹配袜后，这里会显示成本与健康更换提示。'" :cta-text="categoryFilter ? '' : '登记第一件装备'" @cta="openCreate" />

    <view v-else class="gear-grid" :class="{ rows:listMode }">
      <AppCard v-for="item in filteredItems" :key="item.id" class="gear-card" :class="{ attention: item.health.level !== '良好' }" padding="sm">
        <view class="gear-head">
          <view class="gear-icon"><UniIcons :type="icons[item.category] || 'gear'" size="22" color="#23412A" /></view>
          <view class="gear-title-wrap">
            <text class="gear-name">{{ item.name }}</text>
            <text class="gear-sub">{{ [item.brand, item.size ? '尺码 ' + item.size : '', item.purchaseDate ? '购入 ' + item.purchaseDate : ''].filter(Boolean).join(' · ') || '未填写品牌与尺码' }}</text>
          </view>
          <AppTag :tone="healthTagTone(item.health.level)" :label="item.health.level" />
        </view>
        <view class="chip-row">
          <AppTag tone="neutral" :label="item.category" />
          <AppTag v-if="item.notes" tone="neutral" :label="item.notes" />
        </view>

        <view class="progress-wrap">
          <ProgressBar
            :value="healthState(item).value"
            :max="healthState(item).max"
            :tone="healthTone(item.health.level)"
            :thresholds="healthState(item).thresholds"
            :label="healthState(item).label"
          >
            <template #right><text class="mono progress-right">{{ healthState(item).value }}/{{ healthState(item).max }} {{ healthState(item).unit }}</text></template>
          </ProgressBar>
          <text class="health-text">{{ item.health.text }}</text>
        </view>

        <view class="cost-row">
          <view class="cost-cell"><text class="cost-label">次均成本</text><text class="cost-val">{{ item.metrics.costPerUse === null ? '—' : '¥' + item.metrics.costPerUse }}</text></view>
          <view class="cost-cell"><text class="cost-label">每公里成本</text><text class="cost-val">{{ item.metrics.costPerKm === null ? '—' : '¥' + item.metrics.costPerKm }}</text></view>
          <view class="cost-cell"><text class="cost-label">累计投入</text><text class="cost-val">¥{{ item.metrics.totalCost }}</text></view>
        </view>
        <text class="tiny muted usage-line">使用 {{ item.uses }} 次 · 累计 {{ item.distanceKm }} km · 洗涤 {{ item.washCount }} 次</text>

        <view class="card-actions">
          <AppButton variant="ghost" size="sm" icon="compose" @click="openEdit(item)">编辑</AppButton>
          <AppButton variant="danger" size="sm" icon="trash" @click="remove(item)">删除</AppButton>
        </view>
      </AppCard>
    </view>

    <view v-if="error && items.length" class="inline-error"><text>{{ error }}</text></view>

    <AppModal
      v-model="formOpen"
      :title="editingId ? '编辑装备' : '登记装备'"
      :confirm-text="editingId ? '保存修改' : '登记装备'"
      :confirm-loading="busy"
      :dirty="formDirty"
      :adaptive="true"
      @confirm="submit"
    >
      <view class="form-grid">
        <view class="field span-2">
          <text class="field-label">名称 <text class="required">*</text></text>
          <wd-input v-model="form.name" aria-label="装备名称" placeholder="如：某品牌徒步鞋" :maxlength="80" clearable />
          <text v-if="fieldErrors.name" class="field-error">{{ fieldErrors.name }}</text>
        </view>
        <view class="field span-2">
          <text class="field-label">类别</text>
          <view class="chip-row">
            <AppChip v-for="c in categories" :key="c" :label="c" :selected="form.category === c" @change="form.category = c" />
          </view>
        </view>
        <view class="field">
          <text class="field-label">品牌 / 型号</text>
          <wd-input v-model="form.brand" aria-label="品牌或型号" placeholder="可选" :maxlength="60" clearable />
        </view>
        <view class="field">
          <text class="field-label">尺码</text>
          <wd-input v-model="form.size" aria-label="尺码" placeholder="如 42 / M" :maxlength="30" clearable />
        </view>
        <view class="field">
          <text class="field-label">购入日期</text>
          <wd-input v-model="form.purchaseDate" aria-label="购入日期" placeholder="YYYY-MM-DD" :maxlength="10" clearable />
        </view>
        <view class="field">
          <text class="field-label">购入价格（元）</text>
          <wd-input v-model="form.purchasePrice" type="digit" placeholder="0" />
          <text v-if="fieldErrors.purchasePrice" class="field-error">{{ fieldErrors.purchasePrice }}</text>
        </view>
        <view class="field">
          <text class="field-label">使用次数</text>
          <wd-input v-model="form.uses" type="digit" placeholder="0" />
          <text v-if="fieldErrors.uses" class="field-error">{{ fieldErrors.uses }}</text>
        </view>
        <view class="field">
          <text class="field-label">累计里程（km，鞋靴适用）</text>
          <wd-input v-model="form.distanceKm" type="digit" placeholder="0" />
          <text v-if="fieldErrors.distanceKm" class="field-error">{{ fieldErrors.distanceKm }}</text>
        </view>
        <view class="field">
          <text class="field-label">洗涤次数（匹配袜适用）</text>
          <wd-input v-model="form.washCount" type="digit" placeholder="0" />
          <text v-if="fieldErrors.washCount" class="field-error">{{ fieldErrors.washCount }}</text>
        </view>
        <view class="field span-2">
          <text class="field-label">备注</text>
          <wd-input v-model="form.notes" aria-label="备注" placeholder="使用场景与状态（可选）" :maxlength="300" clearable />
        </view>
      </view>
      <text v-if="formError" class="field-error">{{ formError }}</text>
    </AppModal>
    </view>
    <GearRecommendPanel v-else @saved="onRecSaved" />
  </PageShell>
</template>

<script setup lang="ts">
// @ts-ignore 由 uni-app 编译器解析图标
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import { computed, onMounted, reactive, ref } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AgentCamera from '@/components/agent/AgentCamera.vue';
import GearRecommendPanel from '@/components/gear/GearRecommendPanel.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppModal from '@/components/ui/AppModal.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import MetricTile from '@/components/ui/MetricTile.vue';
import ProgressBar from '@/components/ui/ProgressBar.vue';
import { createGear, deleteGear, getMeta, listGear, updateGear } from '@/api';
import { showConfirm, showToast } from '@/components/ui/feedback';
import { consumeDirty, markDirty } from '@/store/dirty';
import type { GearRecord } from '@/types';

const version = ref('v0.0.3');
// v0.4 装备页分段与拍照入库入口：我的装备（原台账）/ 推荐装备库
const gearTab = ref<'mine' | 'recs'>('mine');
const cameraRef = ref<{ startPick?: () => void } | null>(null);
function openCamera(): void { cameraRef.value?.startPick?.(); }
function onScanSaved(): void { gearTab.value = 'mine'; void load(); }
function onRecSaved(): void { void load(); }
const items = ref<GearRecord[]>([]);
const summary = reactive({ count: 0, totalCost: 0, attention: 0 });
const categories = ref<string[]>(['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他']);
const categoryFilter = ref('');
const listMode = ref(false);
const icons:Record<string,string> = { '鞋靴':'navigate','鞋垫':'heart','匹配袜':'loop','背负':'wallet','服装':'person','照明':'light','导航':'map','急救':'plus','露营':'home' };
const loading = ref(true);
const error = ref('');
const loadedOnce = ref(false);

const EMPTY_FORM = { name: '', category: '鞋靴', brand: '', size: '', purchaseDate: '', purchasePrice: '', uses: '', distanceKm: '', washCount: '', notes: '' };
const form = reactive({ ...EMPTY_FORM });
const snapshot = ref('');
const formOpen = ref(false);
const editingId = ref('');
const busy = ref(false);
const formError = ref('');
const fieldErrors = reactive<Record<string, string>>({});

const formDirty = computed(() => JSON.stringify(form) !== snapshot.value && Boolean(editingId.value || form.name || form.brand || form.purchasePrice || form.uses || form.distanceKm || form.washCount || form.notes));

const sortedItems = computed(() => [...items.value].sort((a, b) => {
  const rank = (level: string) => (level === '建议更换' ? 0 : level === '关注' ? 1 : 2);
  return rank(a.health.level) - rank(b.health.level);
}));
const filteredItems = computed(() => sortedItems.value.filter((item) => !categoryFilter.value || item.category === categoryFilter.value));

function healthTone(level: string): 'green' | 'yellow' | 'red' {
  return level === '建议更换' ? 'red' : level === '关注' ? 'yellow' : 'green';
}

/** 健康等级 → AppTag 语义色（绿=健康、黄=关注、红=建议更换；文字标签同时呈现，N46） */
function healthTagTone(level: string): 'accent' | 'warn' | 'danger' {
  return level === '建议更换' ? 'danger' : level === '关注' ? 'warn' : 'accent';
}

interface HealthCfg { key: 'distanceKm' | 'uses' | 'washCount'; focus: number; replace: number | null; unit: string; label: string }
function cfgOf(category: string): HealthCfg {
  if (category === '鞋靴') return { key: 'distanceKm', focus: 450, replace: 650, unit: 'km', label: '累计里程健康进度' };
  if (category === '鞋垫') return { key: 'uses', focus: 70, replace: 100, unit: '次', label: '使用次数健康进度' };
  if (category === '匹配袜') return { key: 'washCount', focus: 30, replace: 45, unit: '洗', label: '洗涤次数健康进度' };
  return { key: 'uses', focus: 200, replace: null, unit: '次', label: '使用次数健康进度' };
}
function healthState(item: GearRecord): { value: number; max: number; thresholds: number[]; unit: string; label: string } {
  const cfg = cfgOf(item.category);
  const value = Number((item as unknown as Record<string, number>)[cfg.key] || 0);
  const max = cfg.replace ? Math.round(cfg.replace * 1.15) : Math.round(cfg.focus * 1.2);
  const thresholds = cfg.replace ? [cfg.focus, cfg.replace] : [cfg.focus];
  return { value, max, thresholds, unit: cfg.unit, label: cfg.label };
}

function clearErrors(): void {
  Object.keys(fieldErrors).forEach((k) => delete fieldErrors[k]);
  formError.value = '';
}

function resetForm(): void {
  Object.assign(form, EMPTY_FORM);
  snapshot.value = JSON.stringify(form);
  clearErrors();
}

function openCreate(): void {
  editingId.value = '';
  resetForm();
  formOpen.value = true;
}

function openEdit(item: GearRecord): void {
  editingId.value = item.id;
  Object.assign(form, {
    name: item.name, category: item.category, brand: item.brand || '', size: item.size || '',
    purchaseDate: item.purchaseDate || '', purchasePrice: String(item.purchasePrice ?? ''),
    uses: String(item.uses ?? ''), distanceKm: String(item.distanceKm ?? ''),
    washCount: String(item.washCount ?? ''), notes: item.notes || '',
  });
  snapshot.value = JSON.stringify(form);
  clearErrors();
  formOpen.value = true;
}

function validate(): boolean {
  clearErrors();
  let ok = true;
  if (!form.name.trim()) { fieldErrors.name = '请填写装备名称'; ok = false; }
  const numericFields: { key: 'purchasePrice' | 'uses' | 'distanceKm' | 'washCount'; label: string }[] = [
    { key: 'purchasePrice', label: '购入价格' }, { key: 'uses', label: '使用次数' },
    { key: 'distanceKm', label: '累计里程' }, { key: 'washCount', label: '洗涤次数' },
  ];
  for (const item of numericFields) {
    const raw = String(form[item.key] ?? '').trim();
    if (raw === '') { form[item.key] = '0'; continue; }
    const num = Number(raw);
    if (!Number.isFinite(num) || num < 0) { fieldErrors[item.key] = `${item.label}需为不小于 0 的数字`; ok = false; }
  }
  if (form.purchaseDate && !/^\d{4}-\d{2}-\d{2}$/.test(form.purchaseDate.trim())) {
    fieldErrors.purchaseDate = '日期格式应为 YYYY-MM-DD';
    ok = false;
  }
  return ok;
}

async function refreshQuiet(): Promise<void> {
  try {
    const res = await listGear();
    items.value = res.items || [];
    Object.assign(summary, res.summary || { count: 0, totalCost: 0, attention: 0 });
  } catch { /* 保留当前已就地更新的列表 */ }
}

async function submit(): Promise<void> {
  if (busy.value) return;
  if (!validate()) return;
  busy.value = true;
  const payload = {
    name: form.name.trim(), category: form.category, brand: form.brand.trim(), size: form.size.trim(),
    purchaseDate: form.purchaseDate.trim(), purchasePrice: Number(form.purchasePrice) || 0,
    uses: Number(form.uses) || 0, distanceKm: Number(form.distanceKm) || 0,
    washCount: Number(form.washCount) || 0, notes: form.notes.trim(),
  };
  try {
    if (editingId.value) {
      const res = await updateGear(editingId.value, payload);
      const index = items.value.findIndex((i) => i.id === editingId.value);
      if (index >= 0) items.value.splice(index, 1, res.item);
      showToast('装备已更新', 'success');
    } else {
      const res = await createGear(payload);
      items.value.unshift(res.item);
      showToast('已登记到装备账本', 'success');
    }
    markDirty('gear');
    formOpen.value = false;
    void refreshQuiet();
  } catch (err) {
    formError.value = err instanceof Error ? err.message : '保存失败，请稍后重试';
  } finally {
    busy.value = false;
  }
}

async function remove(item: GearRecord): Promise<void> {
  const ok = await showConfirm({
    title: '删除装备记录',
    msg: `确定删除「${item.name}」吗？删除后无法恢复，成本与健康提示将一并移除。`,
    confirmButtonText: '删除',
    cancelButtonText: '取消',
  });
  if (!ok) return;
  try {
    await deleteGear(item.id);
    items.value = items.value.filter((i) => i.id !== item.id);
    showToast('已删除装备记录', 'success');
    markDirty('gear');
    void refreshQuiet();
  } catch (err) {
    error.value = err instanceof Error ? err.message : '删除失败';
    showToast(error.value, 'error');
  }
}

async function load(): Promise<void> {
  loading.value = true;
  error.value = '';
  try {
    const [meta, res] = await Promise.all([getMeta(), listGear()]);
    version.value = meta.version;
    if (meta.gearCategories?.length) categories.value = meta.gearCategories;
    items.value = res.items || [];
    Object.assign(summary, res.summary || { count: 0, totalCost: 0, attention: 0 });
    loadedOnce.value = true;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '装备账本加载失败';
  } finally {
    loading.value = false;
  }
}

onMounted(() => { void load(); });
onShow(() => {
  if (!loadedOnce.value) void load();
  else if (consumeDirty('gear')) void load();
});
</script>

<style scoped>
.summary-bar { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.summary-card { min-width: 0; }
.summary-note { display: block; font-size: var(--he-fs-11); line-height: 1.55; color: var(--he-color-muted); margin: 8px 0 12px; }
.filter-row { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
.gear-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; align-items: stretch; }
.gear-card { min-width: 0; }
.gear-card.attention { border-top: 2px solid var(--he-color-warning); }
.gear-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
.gear-title-wrap { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.gear-name { font-size: var(--he-fs-16); font-weight: 700; line-height: var(--he-leading-title); color: var(--he-color-text); word-break: break-word; }
.gear-sub { font-size: var(--he-fs-11); color: var(--he-color-muted); }
.chip-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
.progress-wrap { display: flex; flex-direction: column; gap: 4px; margin-top: 10px; }
.progress-right { font-size: var(--he-fs-11); color: var(--he-color-muted); }
.health-text { display: block; font-size: var(--he-fs-12); line-height: var(--he-leading-zh); color: var(--he-color-body-soft); }
.cost-row { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; margin-top: 10px; }
.cost-cell { display: flex; flex-direction: column; gap: 2px; padding: 6px 8px; border-radius: 10px; background: rgba(255, 255, 255, 0.025); border: 1px solid rgba(255, 255, 255, 0.04); min-width: 0; }
.cost-label { font-size: var(--he-fs-11); color: var(--he-color-muted); }
.cost-val { font-family: var(--he-font-mono); font-variant-numeric: tabular-nums; font-size: var(--he-fs-14); font-weight: 800; color: var(--he-color-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.usage-line { display: block; margin-top: 6px; }
.card-actions { display: flex; gap: 6px; justify-content: flex-end; margin-top: 10px; padding-top: 8px; border-top: 1px solid rgba(255, 255, 255, 0.06); }
.inline-error { margin-top: 10px; font-size: var(--he-fs-12); color: var(--he-color-danger); }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.field { display: flex; flex-direction: column; gap: 5px; min-width: 0; }
.field-label { font-size: var(--he-fs-12); color: var(--he-color-muted); }
.required { color: var(--he-color-danger); }
.span-2 { grid-column: span 2; }
.field-error { font-size: var(--he-fs-12); color: var(--he-color-danger); display: block; margin-top: 2px; }
@media (max-width: 1199px) and (min-width: 960px) {
  .gear-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 959px) {
  .gear-grid { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 767px) {
  .summary-bar { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }
  .form-grid { grid-template-columns: minmax(0, 1fr); }
  .span-2 { grid-column: span 1; }
}
.gear-grid.rows { grid-template-columns:1fr; }
.gear-title-wrap { flex:1; }
.gear-icon { width:40px; height:40px; display:grid; place-items:center; background:#E4F5CE; border-radius:14px; flex:none; }
.gear-card.attention .gear-icon { background:#FFEDC2; }
.summary-bar { margin-bottom:16px; }
.summary-bar .summary-card { padding:12px !important; box-shadow:none !important; }
.summary-note { font-size:12px; }
@media(min-width:960px){.rows :deep(.gear-card) { display:grid; grid-template-columns:2fr 1fr 2fr; gap:16px; align-items:center; }}
@media(max-width:560px){.summary-bar { grid-template-columns:repeat(2,minmax(0,1fr)); } .summary-card:nth-child(2) { grid-row:1; grid-column:span 2; }}
/* v0.4 装备页分段控件 */
.gear-tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; background: var(--he-color-surface); border: 2px solid var(--he-color-border); border-radius: 18px; padding: 4px; box-shadow: 2px 2px 0 var(--pop-ink); margin-bottom: 14px; max-width: 520px; }
.gear-tab { min-height: 42px; display: flex; align-items: center; justify-content: center; border-radius: 13px; border: 2px solid transparent; font-size: 14px; font-weight: 800; color: var(--he-color-muted); cursor: pointer; }
.gear-tab.on { background: var(--he-color-accent); color: var(--he-color-on-accent, #14261C); border-color: var(--he-color-border); box-shadow: 1.5px 1.5px 0 var(--pop-ink); }
</style>
