<!-- 路线详情展示档案指标、联动轨迹与海拔、来源与风险边界，允许将路线预填至规划页。 -->
<template>
  <PageShell active="routes" :version="version">
    <CatalogRecord v-if="routeId.startsWith('ext-')" :id="routeId" :context="context"/>
    <template v-else-if="loading">
      <PageHeader icon="location" eyebrow="ROUTE DOSSIER" title="路线详情" desc="正在读取路线档案与海拔剖面…" />
      <AppSkeleton variant="detail" :loading="true" />
    </template>

    <template v-else-if="notFound">
      <PageHeader icon="location" eyebrow="ROUTE DOSSIER" title="路线不存在或已下线" desc="请返回路线库重新选择一条示例路线。" />
      <AppEmpty title="没有找到这条路线" desc="链接可能已失效，或路线编号缺失。返回路线库查看全部示例档案。" cta-text="返回路线库" @cta="goBack" />
    </template>

    <template v-else-if="error">
      <PageHeader icon="location" eyebrow="ROUTE DOSSIER" title="路线详情" />
      <AppError :message="error" title="路线详情加载失败" @retry="load" />
    </template>

    <template v-else-if="route">
      <PageHeader icon="location" eyebrow="ROUTE DOSSIER" :title="route.name" :desc="route.summary">
        <template #actions>
          <AppButton variant="ghost" size="md" icon="location" @click="viewOnGlobe">在地球上查看</AppButton>
          <AppButton variant="ghost" size="md" icon="star" :loading="collecting" :disabled="collected" @click="collectRoute">{{ collected ? '已收录' : '收录到我的路线' }}</AppButton>
          <AppButton class="detail-head-plan" variant="primary" size="md" icon="paperplane" @click="goPlan">带入规划</AppButton>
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
            <MetricTile icon="map-pin" label="里程" :value="route.distanceKm" unit="km" size="lg" />
            <MetricTile icon="top" label="累计爬升" :value="route.ascentM" unit="m" size="lg" />
            <MetricTile icon="calendar" label="预计耗时" :value="route.durationHours" unit="h" size="lg" />
            <MetricTile icon="info" label="风险等级" :value="route.riskLevel" :tone="riskTone(route.riskLevel)" size="lg">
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
          <SectionTitle icon="top" title="路线轨迹与海拔" size="sm" />
          <TrailProfile :route="route" :key="route.id" />
        </AppCard>

        <view class="two-col">
          <AppCard>
            <SectionTitle icon="star" title="亮点与风险点" size="sm" />
            <view class="bullet-list">
              <text v-for="hi in route.highlights" :key="hi" class="bullet-line">· {{ hi }}</text>
            </view>
            <AppNotice v-if="route.riskPoints?.length" tone="warn" :text="'风险点：' + route.riskPoints.join('；')" />
          </AppCard>

          <AppCard>
            <SectionTitle icon="flag" title="补给、下撤与准入" size="sm" />
            <KeyValueRow label="补给点" :value="route.supplies.join('；')" />
            <KeyValueRow label="撤离线" :value="route.exits.join('；')" />
            <KeyValueRow label="准入核验" :value="route.permit" />
            <KeyValueRow label="最近救援" :value="`${route.rescue.name} / ${route.rescue.phone}`" mono />
          </AppCard>
        </view>

        <AppCard class="source-card">
          <SectionTitle icon="info" title="数据来源与不确定项" size="sm" />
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
        <AppButton variant="ghost" size="md" icon="back" @click="goBack">返回路线库</AppButton>
        <AppButton variant="primary" size="md" icon="paperplane" @click="goPlan">带入规划</AppButton>
      </view>
    </template>
  </PageShell>
</template>

<script setup lang="ts">
import TrailProfile from '@/components/ui/TrailProfile.vue';
import { onMounted, onUnmounted, ref } from 'vue';
import { onLoad } from '@dcloudio/uni-app';
import CatalogRecord from '@/components/CatalogRecord.vue'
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
import { getMeta, getRoute, createMyRoute } from '@/api';
import { showToast } from '@/components/ui/feedback';
import { navigateBackSafe, navigateSafe, withQuery } from '@/services/nav';
import type { Route } from '@/types';

const version = ref('v0.0.3');
const route = ref<Route | null>(null);
const routeId = ref('');
const loading = ref(true);
const error = ref('');
const notFound = ref(false);
// v0.4：详情页「收录到我的路线」（source=favorite，同一路线去重）与「在地球上查看」（回首页落点镜头）
const collecting = ref(false);
const collected = ref(false);

function riskTone(level: string): 'accent' | 'warn' | 'danger' {
  return level === '高' ? 'danger' : level === '中' ? 'warn' : 'accent';
}

function goPlan(): void {
  const current = route.value;
  if (!current) return;
  navigateSafe(withQuery('/pages/index/index', {
    routeId: current.id, routeName: current.name,
    activity: current.type,
    region: current.region,
  }));
}
function goBack(): void {
  navigateBackSafe('/pages/routes/routes');
}
function viewOnGlobe(): void {
  const current = route.value;
  if (!current) return;
  navigateSafe(withQuery('/pages/index/index', { ...context.value,focusRouteId: current.id }));
}
async function collectRoute(): Promise<void> {
  const current = route.value;
  if (!current || collecting.value || collected.value) return;
  collecting.value = true;
  try {
    await createMyRoute({
      source: 'favorite', libraryRouteId: current.id, title: current.name, activity: current.type,
      summary: current.summary, distanceKm: current.distanceKm, ascentM: current.ascentM,
      durationHours: current.durationHours, difficulty: current.difficulty,
      lat: current.center.lat, lon: current.center.lon, plan: {},
    });
    collected.value = true;
    showToast('已收录到「我的路线 · 收藏」', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '收录失败，请稍后重试', 'error');
  } finally {
    collecting.value = false;
  }
}

let requestId=0
async function load(): Promise<void> {
  const token=++requestId
  loading.value = true;
  error.value = '';
  notFound.value = false;
  if (!routeId.value) { loading.value = false; notFound.value = true; return; }
  try {
    const [meta, data] = await Promise.all([getMeta(), getRoute(routeId.value)]);
    if(token!==requestId)return
    version.value = meta.version;
    route.value = data.route;
  } catch (err) {
    if(token!==requestId)return
    const message = err instanceof Error ? err.message : '路线详情加载失败';
    if (message.includes('不存在') || message.includes('已下线')) notFound.value = true;
    else error.value = message;
  } finally {
    if(token===requestId) loading.value = false;
  }
}

function showRecord(id:string){
  if(id && routeId.value===id)return
  requestId++
  routeId.value=id
  route.value=null
  collected.value=false
  if(!id.startsWith('ext-')) void load()
}
const context=ref<Record<string,string>>({})
function loadEntry(query:Record<string,string>){
  const {id,...rest}=query
  context.value=query.catalog==='1'?rest:{}
  showRecord(id || '')
}
onLoad(query=>loadEntry((query||{}) as Record<string,string>))
// #ifdef H5
// 同一路径更换参数时页面实例可能被复用，旧详情不能留在新地址下。
function syncDetail(){
  const [path,params]=location.hash.split('?')
  if(path==='#/pages/route/detail'){
    const query:Record<string,string>={}
    new URLSearchParams(params).forEach((v,k)=>{query[k]=v})
    loadEntry(query)
  }
}
onMounted(()=>window.addEventListener('hashchange',syncDetail))
onUnmounted(()=>window.removeEventListener('hashchange',syncDetail))
// #endif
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
.bullet-list { display: flex; flex-direction: column; gap: 4px; margin-bottom: 8px; }
.bullet-line { display: block; font-size: var(--he-fs-13); line-height: var(--he-leading-zh); color: var(--he-color-body-soft); }
.uncertainty { margin-top: 10px; display: flex; flex-direction: column; gap: 4px; }
.uncertainty-label { font-size: var(--he-fs-12); font-weight: 600; color: var(--he-color-caution); }
/* v0.9：桌面只保留页头一处「带入规划」主入口（吸底条仅移动端使用）；移动端相反，保留吸底主操作 */
.sticky-cta { display: none; }
@media (max-width: 900px) {
  .detail-head-plan { display: none !important; }
  /* 固定操作位于导航上方，安全区只计算一次。 */
  .sticky-cta { display: flex; position: fixed; left: 10px; right: 10px; bottom: calc(86px + var(--syz-safe-bottom)); z-index: 30; justify-content: center; align-items: center; padding: 6px; gap: 6px; border: 2px solid var(--he-color-border); border-radius: 24px; background: var(--he-color-panel); border-top: 2px solid var(--he-color-border); backdrop-filter: var(--he-glass-filter); }
}
@media (max-width: 767px) {
  .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .two-col { grid-template-columns: minmax(0, 1fr); }
  .sticky-cta :deep(.app-btn-wrap) { flex: 1; }
  .sticky-cta :deep(.app-btn-wrap .wd-button) { width: 100%; }
}
</style>
