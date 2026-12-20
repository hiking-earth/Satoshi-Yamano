<!-- 路线详情（pages/route/detail.vue）
  职责：v4 路线详情（I06）——PageHeader（芯片/名称/摘要 + 主 CTA）+ 4 指标格 + 跨端 CSS 海拔剖面
  （含 min/max 刻度、总里程刻度、最高点标记与「示意剖面，非实测」说明）+ 亮点/风险点/补给/撤离线/
  信号与许可/最近救援 + 来源卡（来源/核验/更新/置信度/不确定项全部可读不折叠）+ 吸底 CTA；
  404/缺参显示等高线空态「路线不存在或已下线」+ 返回路线库。 -->
<template>
  <PageShell active="routes" :version="version">
    <template v-if="loading">
      <PageHeader eyebrow="ROUTE DOSSIER" title="路线详情" desc="正在读取路线档案与海拔剖面…" />
      <AppSkeleton variant="detail" :loading="true" />
    </template>

    <template v-else-if="notFound">
      <PageHeader eyebrow="ROUTE DOSSIER" title="路线不存在或已下线" desc="请返回路线库重新选择一条示例路线。" />
      <AppEmpty title="没有找到这条路线" desc="链接可能已失效，或路线编号缺失。返回路线库查看全部示例档案。" cta-text="返回路线库" @cta="goBack" />
    </template>

    <template v-else-if="error">
      <PageHeader eyebrow="ROUTE DOSSIER" title="路线详情" />
      <AppError :message="error" title="路线详情加载失败" @retry="load" />
    </template>

    <template v-else-if="route">
      <PageHeader eyebrow="ROUTE DOSSIER" :title="route.name" :desc="route.summary">
        <template #actions>
          <AppButton variant="primary" size="md" @click="goPlan">
            <UniIcons type="paperplane" size="15" color="#061006" />
            <text>用此路线生成规划</text>
          </AppButton>
        </template>
      </PageHeader>
      <view class="chip-row lead-chips">
        <AppTag tone="accent" :label="route.type" />
        <AppTag tone="neutral" :label="route.region" />
        <AppTag :tone="riskTone(route.riskLevel)" :label="'风险 ' + route.riskLevel" />
        <AppTag tone="info" :label="'难度 ' + route.difficulty" />
      </view>

      <view class="detail-stack">
        <AppCard>
          <view class="metric-grid">
            <MetricTile label="里程" :value="route.distanceKm" unit="km" size="lg" />
            <MetricTile label="累计爬升" :value="route.ascentM" unit="m" size="lg" />
            <MetricTile label="预计耗时" :value="route.durationHours" unit="h" size="lg" />
            <MetricTile label="风险等级" :value="route.riskLevel" :tone="riskTone(route.riskLevel)" size="lg">
              <text class="metric-sub">{{ route.difficulty }} · {{ route.packStyle }}</text>
            </MetricTile>
          </view>
          <view class="sub-metrics">
            <KeyValueRow label="信号覆盖" :value="route.signal" />
            <KeyValueRow label="最佳季节" :value="route.bestSeasons.join(' / ')" />
            <KeyValueRow label="装备需求" :value="route.gearNeeds.join('、')" />
            <KeyValueRow label="置信度" :value="route.confidence" mono />
          </view>
        </AppCard>

        <AppCard>
          <SectionTitle title="海拔剖面" size="sm" />
          <view class="elev-box">
            <view class="elev-yaxis">
              <text class="elev-tick">{{ elevMax }} m</text>
              <text class="elev-tick">{{ elevMin }} m</text>
            </view>
            <view class="elev-main">
              <view class="elev-bars" role="img" :aria-label="`海拔剖面示意，最低 ${elevMin} 米，最高 ${elevMax} 米`">
                <view v-for="(bar, index) in elevBars" :key="index" class="elev-bar" :class="{ peak: index === peakIndex }" :style="{ height: bar + '%' }" />
              </view>
              <view v-if="peakPoint" class="elev-peak" :style="{ left: peakPct + '%' }">
                <text class="peak-dot" aria-hidden="true" />
                <text class="peak-text">{{ peakPoint.elev }} m</text>
              </view>
              <view class="elev-axis">
                <text class="elev-tick">0 km</text>
                <text class="elev-tick">{{ route.distanceKm }} km</text>
              </view>
            </view>
          </view>
          <text class="tiny muted">示意剖面，非实测：由路线海拔节点生成，用于判断起伏与体能匹配，不代表现场地形。</text>
        </AppCard>

        <view class="two-col">
          <AppCard>
            <SectionTitle title="亮点与风险点" size="sm" />
            <view class="bullet-list">
              <text v-for="hi in route.highlights" :key="hi" class="bullet-line">· {{ hi }}</text>
            </view>
            <AppNotice v-if="route.riskPoints?.length" tone="warn" :text="'风险点：' + route.riskPoints.join('；')" />
          </AppCard>

          <AppCard>
            <SectionTitle title="补给、下撤与准入" size="sm" />
            <KeyValueRow label="补给点" :value="route.supplies.join('；')" />
            <KeyValueRow label="撤离线" :value="route.exits.join('；')" />
            <KeyValueRow label="准入核验" :value="route.permit" />
            <KeyValueRow label="最近救援" :value="`${route.rescue.name} / ${route.rescue.phone}`" mono />
          </AppCard>
        </view>

        <AppCard class="source-card">
          <SectionTitle title="数据来源与不确定项" size="sm" />
          <AppNotice tone="info" :text="`来源：${route.source.label}${route.source.url ? '（' + route.source.url + '）' : ''} · 核验日期 ${route.source.checkedAt || '待核验'} · 更新 ${route.updatedAt} · 置信度 ${route.confidence}`" />
          <view v-if="route.uncertainty?.length" class="uncertainty">
            <text class="uncertainty-label">不确定项（出发前请向官方复核）：</text>
            <text v-for="line in route.uncertainty" :key="line" class="bullet-line">· {{ line }}</text>
          </view>
          <text class="tiny muted">示例档案不等于官方实时数据；开放范围、预约、天气与救援信息以属地管理方、景区和气象部门最新公告为准。</text>
        </AppCard>

        <view style="height: 84px" />
      </view>

      <view class="sticky-cta">
        <AppButton variant="ghost" size="md" @click="goBack">返回路线库</AppButton>
        <AppButton variant="primary" size="lg" @click="goPlan">
          <UniIcons type="paperplane" size="15" color="#061006" />
          <text>用此路线生成规划</text>
        </AppButton>
      </view>
    </template>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { onLoad } from '@dcloudio/uni-app';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import SectionTitle from '@/components/ui/SectionTitle.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppNotice from '@/components/ui/AppNotice.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import MetricTile from '@/components/ui/MetricTile.vue';
import KeyValueRow from '@/components/ui/KeyValueRow.vue';
import { getMeta, getRoute } from '@/api';
import { navigateBackSafe, navigateSafe } from '@/services/nav';
import type { Route } from '@/types';

const version = ref('v0.0.3');
const route = ref<Route | null>(null);
const routeId = ref('');
const loading = ref(true);
const error = ref('');
const notFound = ref(false);

function riskTone(level: string): 'accent' | 'warn' | 'danger' {
  return level === '高' ? 'danger' : level === '中' ? 'warn' : 'accent';
}

const elevMin = computed(() => Math.min(...(route.value?.elevationProfile || [{ km: 0, elev: 0 }]).map((p) => p.elev)));
const elevMax = computed(() => Math.max(...(route.value?.elevationProfile || [{ km: 0, elev: 0 }]).map((p) => p.elev)));
const elevBars = computed(() => {
  const profile = route.value?.elevationProfile || [];
  if (!profile.length) return [];
  const span = (elevMax.value - elevMin.value) || 1;
  return profile.map((p) => Math.max(10, Math.round(((p.elev - elevMin.value) / span) * 86 + 14)));
});
const peakIndex = computed(() => {
  const profile = route.value?.elevationProfile || [];
  let best = 0;
  profile.forEach((p, i) => { if (p.elev > profile[best].elev) best = i; });
  return profile.length ? best : 0;
});
const peakPoint = computed(() => route.value?.elevationProfile?.[peakIndex.value] || null);
const peakPct = computed(() => {
  const profile = route.value?.elevationProfile || [];
  if (profile.length <= 1) return 50;
  return Math.max(6, Math.min(94, (peakIndex.value / (profile.length - 1)) * 100));
});

function goPlan(): void {
  const current = route.value;
  if (!current) return;
  navigateSafe(`/pages/plan/plan?routeName=${encodeURIComponent(current.name)}&activity=${encodeURIComponent(current.type)}&region=${encodeURIComponent(current.region)}`);
}
function goBack(): void {
  navigateBackSafe('/pages/routes/routes');
}

async function load(): Promise<void> {
  loading.value = true;
  error.value = '';
  notFound.value = false;
  if (!routeId.value) { loading.value = false; notFound.value = true; return; }
  try {
    const [meta, data] = await Promise.all([getMeta(), getRoute(routeId.value)]);
    version.value = meta.version;
    route.value = data.route;
  } catch (err) {
    const message = err instanceof Error ? err.message : '路线详情加载失败';
    if (message.includes('不存在') || message.includes('已下线')) notFound.value = true;
    else error.value = message;
  } finally {
    loading.value = false;
  }
}

onLoad((query) => {
  routeId.value = String(query?.id || '');
  void load();
});
</script>

<style scoped>
.chip-row { display: flex; flex-wrap: wrap; gap: 6px; }
.lead-chips { margin-bottom: 12px; }
.detail-stack { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
.metric-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
.metric-sub { display: block; font-size: var(--he-fs-12); color: var(--he-color-muted); margin-top: 2px; }
.sub-metrics { margin-top: 12px; display: flex; flex-direction: column; gap: 2px; }
.two-col { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; align-items: stretch; }
.two-col > :deep(.app-card) { min-width: 0; }
.elev-box { display: flex; gap: 8px; margin: 4px 0 6px; }
.elev-yaxis { display: flex; flex-direction: column; justify-content: space-between; padding: 2px 0 18px; flex: none; width: 54px; text-align: right; }
.elev-tick { font-family: var(--he-font-mono); font-variant-numeric: tabular-nums; font-size: var(--he-fs-11); color: var(--he-color-muted); }
.elev-main { flex: 1; min-width: 0; position: relative; }
.elev-bars { display: flex; align-items: flex-end; gap: 2px; height: 132px; padding: 6px 2px 0; border-radius: 10px; background: linear-gradient(160deg, rgba(var(--he-color-accent-rgb), 0.06), rgba(var(--he-color-accent-rgb), 0.01)); border-bottom: 1px solid rgba(255, 255, 255, 0.12); }
.elev-bar { flex: 1; min-width: 3px; border-radius: 4px 4px 2px 2px; background: linear-gradient(180deg, #b8f36b, #7fd13f); opacity: 0.78; }
.elev-bar.peak { background: linear-gradient(180deg, #ffd166, #f3c763); opacity: 1; }
.elev-peak { position: absolute; top: 0; transform: translateX(-50%); display: flex; flex-direction: column; align-items: center; pointer-events: none; }
.peak-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--he-color-warning); }
.peak-text { font-family: var(--he-font-mono); font-size: var(--he-fs-11); color: var(--he-color-warning); white-space: nowrap; }
.elev-axis { display: flex; justify-content: space-between; margin-top: 5px; }
.bullet-list { display: flex; flex-direction: column; gap: 4px; margin-bottom: 8px; }
.bullet-line { display: block; font-size: var(--he-fs-13); line-height: var(--he-leading-zh); color: var(--he-color-body-soft); }
.uncertainty { margin-top: 10px; display: flex; flex-direction: column; gap: 4px; }
.uncertainty-label { font-size: var(--he-fs-12); color: var(--he-color-warning); }
.sticky-cta { position: fixed; left: 0; right: 0; bottom: 0; z-index: 30; display: flex; justify-content: center; align-items: center; gap: 10px; padding: 10px 16px calc(10px + env(safe-area-inset-bottom)); background: rgba(5, 12, 18, 0.94); border-top: 1px solid var(--he-color-border); backdrop-filter: var(--he-glass-filter); }
@media (max-width: 767px) {
  .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .two-col { grid-template-columns: minmax(0, 1fr); }
  .sticky-cta :deep(.app-btn-wrap) { flex: 1; }
  .sticky-cta :deep(.app-btn-wrap .wd-button) { width: 100%; }
}
</style>
