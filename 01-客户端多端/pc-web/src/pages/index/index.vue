<!-- 总览。规划、搜索和榜单共享地图，独立保存各自的状态。 -->
<template>
  <PageShell fluid active="index" :version="version">
    <view class="overview" :class="{expanded,compact:!!focusTarget && !expanded}">
      <view class="workspace">
        <view class="search-line">
          <text class="explore">探索山野</text>
          <input v-model="query" placeholder="搜索山峰、路线、地区" confirm-type="search" @confirm="searchRoute" />
          <button v-if="query" aria-label="清空搜索" @click="query=''">×</button>
          <button @click="searchRoute">搜索</button>
        </view>
        <view class="map-frame">
          <MapStage ref="stageRef" :markers="markers" :selected-id="selectedId" @select="onSelect" />
          <view v-if="term && searchOpen" class="matches">
            <button v-for="r in matches" :key="r.id" @click="locateRoute(r)">{{ r.name }} · {{ r.region }}</button>
            <text v-if="!matches.length">{{ pending?'正在查询…':failed || '没有匹配路线' }}</text>
          </view>
        </view>
        <view v-if="message" class="notice" role="status">{{ message }}<button v-if="retryId" @click="choose(retryId)">重试</button></view>
        <view v-if="focusTarget" class="summary">
          <view role="button" tabindex="0" @click="expanded=!expanded" @keydown.enter="expanded=!expanded">
            <view>{{ focusTarget.name }}</view>
            <text v-if="current">{{ current.distanceKm }} km · {{ current.durationHours }} h · ↑ {{ current.ascentM }} m · 风险{{ current.riskLevel }}</text>
            <text v-else>暂无轨迹，仅显示位置</text>
          </view>
          <button v-if="current" @click="openDetail(current.id)">详情</button>
          <button v-if="current" @click="goPlan(current)">去规划</button>
        </view>
      </view>
      <view ref="side" class="planner-side">
        <button class="grip" @touchstart="startDrag" @touchend="endDrag" @click="expanded=!expanded">{{ expanded ? '收起面板 ↓' : '展开面板 ↑' }}</button>
        <OverviewPlanner ref="planner" @choose="choose" @edit="expanded=true"/>
        <!-- 路线推荐 · 当前季节 -->
        <view class="rec-section">
          <view class="rec-section-head">
            <view class="rec-section-title-wrap">
              <text class="rec-section-title">{{ term ? '搜索结果' : '精选路线' }}</text>
              <text v-if="!term" class="rec-section-sub">季节榜单前 3 · 规则排序，示例档案请向官方复核</text>
            </view>
            <view class="rec-more" role="button" tabindex="0" aria-label="查看全部推荐路线" @click="goRecommended" @keydown.enter.prevent="goRecommended">查看更多路线 →</view>
          </view>

          <AppSkeleton v-if="term ? pending : loadingRoutes" variant="card" :rows="2" :loading="true" />
          <AppError v-else-if="term && failed" :message="failed" title="查询失败" @retry="searchRoute" />
          <AppError v-else-if="!term && routeError" :message="routeError" title="路线推荐加载失败" @retry="reload" />
          <AppEmpty v-else-if="!term && !homeRoutes.length" title="暂无当季推荐" desc="调整条件生成方案，或到路线库浏览全部示例路线。" cta-text="去规划" @cta="goPlan()" />
          <view v-else-if="!previewRoutes.length">路线库暂无匹配，试试其他山名或地区。</view>
          <view v-else class="home-route-list">
            <AppCard v-for="route in previewRoutes" :key="route.id" padding="sm" class="home-route-card" hoverable>
              <view class="atlas-ridge"><AtlasSeries mountain :profile="route.elevationProfile" /></view>
              <!-- v0.9 卡片头部：第一行 [序号][标题 15px/800][分数右对齐]；第二行单独放元信息（nowrap 片段 flex 换行） -->
              <view class="hr-top">
                <view v-if="route.rank" class="hr-rank" aria-hidden="true">#{{ route.rank }}</view>
                <text class="hr-name" role="button" tabindex="0" @click="openDetail(route.id)" @keydown.enter="openDetail(route.id)">{{ route.name }}</text>
                <text v-if="route.recommendScore != null" class="hr-score">{{ route.recommendScore }}<text class="hr-score-unit"> 分</text></text>
              </view>
              <view class="hr-meta-row">
                <text class="hr-meta-item">{{ route.type }}</text>
                <text class="hr-meta-item">{{ route.region }}</text>
                <text class="hr-meta-item">{{ route.distanceKm }} km</text>
                <text class="hr-meta-item">爬升 {{ route.ascentM }} m</text>
                <text class="hr-meta-item">{{ route.durationHours }} h</text>
              </view>
              <view class="hr-tags">
                <AppTag v-if="isCurrentSeason(route)" tone="accent" label="当季" />
                <AppTag :tone="route.riskLevel === '高' ? 'danger' : route.riskLevel === '中' ? 'warn' : 'accent'" :label="'风险 ' + route.riskLevel" />
                <AppTag tone="info" :label="route.difficulty" />
              </view>
              <text class="hr-reason">{{ route.reasons?.[0] || route.summary }}</text>
              <text class="hr-source">来源：{{ route.source?.label || '示例档案' }} · 更新 {{ route.updatedAt }} · {{ route.uncertainty?.[0] || '示例路线，开放/预约/天气请向官方复核' }}</text>
              <TrailProfile :route="route" :key="route.id" /><view class="hr-actions">
                <AppButton variant="primary" size="sm" icon="map-pin" @click="locateRoute(route)">地图预览</AppButton>

                <text class="hr-plan-link" role="button" tabindex="0" @click="goPlan(route)" @keydown.enter.prevent="goPlan(route)" @keydown.space.prevent="goPlan(route)">用此路线规划 ›</text>
              </view>
            </AppCard>
          </view>
        </view>

        <!-- 装备推荐 -->
        <view class="rec-section">
          <view class="rec-section-head">
            <view class="rec-section-title-wrap">
              <text class="rec-section-title">装备推荐</text>
              <text class="rec-section-sub">来源与抓取时间见卡片 · 品类级参考价，非实时价格</text>
            </view>
            <view class="rec-more" role="button" tabindex="0" aria-label="查看全部推荐装备" @click="goGearRecs" @keydown.enter.prevent="goGearRecs">全部 ›</view>
          </view>

          <AppSkeleton v-if="loadingGear" variant="card" :rows="2" :loading="true" />
          <AppError v-else-if="gearError" :message="gearError" title="装备推荐加载失败" @retry="reload" />
          <AppEmpty v-else-if="!homeGear.length" title="暂无装备推荐" desc="到装备库挑选，或在规划页让 AI 助手按场景推荐装备。" cta-text="去装备库" @cta="goGearRecs" />
          <view v-else class="home-gear-list">
            <AppCard v-for="item in previewGear" :key="item.key" padding="sm" class="home-gear-card" hoverable>
              <view class="hg-top">
                <text class="hg-name">{{ item.name }}</text>
                <AppTag :tone="item.sourceType === 'ai' ? 'warn' : item.sourceType === 'forum' ? 'info' : 'accent'" :label="gearSourceLabel(item.sourceType)" />
              </view>
              <text class="hg-meta">{{ item.category }}{{ item.priceRange.length >= 2 ? ' · 参考价 ¥' + item.priceRange[0] + '–' + item.priceRange[1] : ' · 参考价未核实' }}</text>
              <text class="hg-reason">{{ item.reason }}</text>
              <text class="hg-source">抓取/收录：{{ shortTime(item.retrievedAt) }}{{ item.sourceType === 'ai' ? ' · AI 联网检索，以商家页面为准' : item.sourceType === 'forum' ? ' · 来自论坛用户分享' : ' · 未联网内置装备库' }}</text>
              <text class="hg-warn">{{ item.uncertainty || '信息来自推荐来源，价格与库存请以商家页面和自身情况为准。' }}</text>
              <view class="hg-actions">
                <AppButton variant="primary" size="sm" icon="plus" :loading="busyKey === item.key + ':join'" :disabled="joined[item.key] || item.joined" @click="joinGear(item)">{{ joined[item.key] || item.joined ? '已加入' : '加入我的装备' }}</AppButton>
                <AppButton variant="ghost" size="sm" icon="star" :loading="busyKey === item.key + ':wish'" :disabled="wished[item.key] || item.status === 'wishlist'" @click="wishGear(item)">{{ wished[item.key] || item.status === 'wishlist' ? '已想买' : '想买' }}</AppButton>
                <text class="hg-plan-link" role="button" tabindex="0" @click="goGearRecs" @keydown.enter.prevent="goGearRecs" @keydown.space.prevent="goGearRecs">查看详情 ›</text>
              </view>
            </AppCard>
          </view>
        </view>

        <text class="home-foot">地图与地球为扁平示意 · 非导航用途；路线、装备与开放状态请以官方公告和商家页面为准。平台不是导航、向导或救援机构。</text>
      </view>
    </view>
  </PageShell>
</template>

<script setup lang="ts">
import OverviewPlanner from '@/components/OverviewPlanner.vue'
import { getRoute } from '@/api'
import { takePlanningQuery } from '@/services/nav'
import { routeReader, trackOf, validPoint } from '@/services/overview'
import type { GeoPoint } from '@/types'
import AtlasSeries from "@/components/ui/AtlasSeries.vue";
import { computed, watch, nextTick, onMounted, onUnmounted, reactive, ref } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import MapStage from '@/components/map/MapStage.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { showToast } from '@/components/ui/feedback';
import {
  createGear, createGearRecommendation, getMeta, getRecommendedRoutes, listRoutes, listGearLibrary, listGearRecommendations,
  updateGearRecommendationStatus,
} from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import type { StreetMarker } from '@/components/map/street-canvas';
import TrailProfile from "@/components/ui/TrailProfile.vue";
import type { Route, RecommendedRoute } from '@/types';

const version = ref('v0.0.3');
const season = ref('');
const isMobile = ref(uni.getWindowInfo().windowWidth <= 900);
const viewHeight = ref(900);
function syncLayout(): void {
  const info = uni.getWindowInfo();
  isMobile.value = info.windowWidth <= 900;
  viewHeight.value = info.windowHeight || 900;
}

type CardRoute = Route & Partial<Pick<RecommendedRoute,'rank'|'recommendScore'|'reasons'>>;
const homeRoutes = ref<RecommendedRoute[]>([]);
const loadingRoutes = ref(true);
const routeError = ref('');
const selectedId = ref('');

const current=ref<Route>()
const expanded=ref(false)
const searchOpen=ref(false)
const message=ref('')
const retryId=ref('')
const reader=routeReader(getRoute)
const side=ref()
const planner=ref<InstanceType<typeof OverviewPlanner>>()
const stageRef=ref<InstanceType<typeof MapStage>>()
let dragY=0
function startDrag(e:TouchEvent){ dragY=e.touches[0].clientY }
function endDrag(e:TouchEvent){
  const delta=e.changedTouches[0].clientY-dragY
  if(Math.abs(delta)>18) expanded.value=delta<0
}
function toTop(){
  // #ifdef H5
  const el=side.value?.$el || side.value
  if(el) el.scrollTop=0
  window.scrollTo(0,0)
  // #endif
}
const focusTarget = ref<{ routeId: string; name: string; lat: number; lon: number; score?: number } | null>(null);

interface HomeGear {
  key: string;
  recId: string;
  name: string;
  category: string;
  ledgerCategory: string;
  priceRange: number[];
  reason: string;
  sourceType: string;
  retrievedAt: string;
  uncertainty: string;
  status: string;
  joined?: boolean;
}
const homeGear = ref<HomeGear[]>([]);
const loadingGear = ref(true);
const gearError = ref('');
const joined = reactive<Record<string, boolean>>({});
const wished = reactive<Record<string, boolean>>({});
const busyKey = ref('');

const LEDGER_MAP: Record<string, string> = { 背包: '背负', 安全: '急救', 护具: '其他', 配件: '其他', 饮水: '其他', 消耗品: '其他', 推荐: '其他' };
const LEDGER_CATEGORIES = ['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他'];
function ledgerCategoryOf(category: string, provided?: string): string {
  if (provided && LEDGER_CATEGORIES.includes(provided)) return provided;
  if (LEDGER_CATEGORIES.includes(category)) return category;
  return LEDGER_MAP[category] || '其他';
}

/** 地球锚点：当前季节推荐路线前 3 个带有效经纬度的点（v0.8） */
const baseMarkers = computed<StreetMarker[]>(() => previewRoutes.value.filter(validCenter)
  .map((route) => ({
    id: route.id, name: route.name, lat: route.center.lat, lon: route.center.lon,
    score: route.recommendScore ?? 0, selected: route.id === selectedId.value,
  })));
/**
 * 桌面推荐栏每屏可见条数（v0.9）：右栏上下两组都需在首屏出现；
 * 空间不足优先减少预览条数（各 2 条，矮屏各 1 条，高屏各 3 条），保留「全部」入口与来源/风险说明。
 * 移动端保持 3 条并在页面纵向滚动中展示。
 */
function previewCountOf(): number {
  if (isMobile.value) return 3;
  if (viewHeight.value >= 1020) return 3;
  if (viewHeight.value >= 720) return 2;
  return 1;
}
const query = ref('')
const term = computed(() => query.value.trim())
const matches = ref<Route[]>([])
const pending = ref(false)
const failed = ref('')
let sequence = 0
let timer: ReturnType<typeof setTimeout> | undefined
const previewRoutes = computed<CardRoute[]>(() => term.value ? matches.value : homeRoutes.value.slice(0,3))
function validCenter(r: Route) {
  return r.center && Number.isFinite(r.center.lat) && Math.abs(r.center.lat)<=90 &&
    Number.isFinite(r.center.lon) && Math.abs(r.center.lon)<=180
}
function schedule(immediate=false) {
  clearTimeout(timer)
  const ticket = ++sequence
  const q = term.value
  matches.value = []
  failed.value = ''
  searchOpen.value=!!q
  pending.value = !!q
  if (!q) return
  timer = setTimeout(async () => {
    try {
      const data = await listRoutes({q,includeProfile:true})
      if (ticket !== sequence) return
      matches.value = data.routes
      const first = data.routes.find(validCenter)
      if (immediate && first && data.routes.length===1) {
        await nextTick()
        if (ticket === sequence) locateRoute(first)
      }
    } catch {
      if (ticket === sequence) failed.value = '暂时无法查询路线，请重试'
    } finally {
      if (ticket === sequence) pending.value = false
    }
  }, immediate ? 0 : 300)
}
watch(term, () => schedule(), {flush:'sync'})
function searchRoute() { if (term.value) schedule(true) }
onUnmounted(() => { ++sequence; clearTimeout(timer) })
const previewGear = computed(() => homeGear.value.slice(0, previewCountOf()));
const markers = computed<StreetMarker[]>(() => {
  const target = focusTarget.value;
  const list = baseMarkers.value;
  if (!target) return list;
  const exists = list.some((item) => item.id === target.routeId);
  if (exists) return list;
  return [{ id: target.routeId, name: target.name, lat: target.lat, lon: target.lon, score: target.score, selected: target.routeId === selectedId.value }, ...list];
});

/** 是否适配当前季节：用于首页卡片 ≤3 个标签之一（当季/风险/难度），不再重复「最佳 春/秋/冬」 */
function isCurrentSeason(route: CardRoute): boolean {
  return Boolean(season.value) && (route.bestSeasons || []).includes(season.value);
}
function gearSourceLabel(source: string): string {
  if (source === 'ai') return 'AI 联网检索 · 以商家为准';
  if (source === 'forum') return '论坛收录';
  return '内置装备库';
}
function shortTime(value: string): string {
  return (value || '').replace('T', ' ').slice(0, 16) || '时间未记录';
}

function onSelect(id:string){
  if(id==='custom-focus' && focusTarget.value) stageRef.value?.focusRoute(focusTarget.value)
  else void choose(id)
}
function locateRoute(route:CardRoute){ void choose(route.id,route) }
async function choose(id:string, supplied?:CardRoute, editing=false){
  linkSequence++
  if(!id) return
  stageRef.value?.clearFocus()
  // #ifdef H5
  if(document.activeElement instanceof HTMLElement) document.activeElement.blur()
  // #endif
  searchOpen.value=false
  current.value=undefined
  selectedId.value=''
  focusTarget.value=null
  retryId.value=''
  message.value='正在加载路线…'
  try{
    const route=await reader.select(id,supplied)
    if(!route) return
    const track=trackOf(route)
    const point=validPoint(route.center)?route.center:track[0]
    if(!point) throw Error((route.region || '')+' 坐标无效，请补充地点或改选路线')
    current.value=route
    message.value=track.length?'':route.track?.length?'轨迹点不足或无效，仅显示位置':'暂无轨迹，仅显示位置'
    land({routeId:id,name:route.name,lat:point.lat,lon:point.lon,score:supplied?.recommendScore,track})
    if(editing) expanded.value=true
  }catch(err){
    retryId.value=id
    message.value=err instanceof Error ? err.message : '路线不存在或已下线'
  }
}
function land(target:{routeId:string;name:string;lat:number;lon:number;score?:number;track?:GeoPoint[]}){
  selectedId.value=target.routeId
  focusTarget.value=target
  expanded.value=false
  toTop()
  nextTick(()=>{if(selectedId.value===target.routeId) stageRef.value?.focusRoute(target)})
}
function openDetail(id: string): void {
  if (!id) return;
  navigateSafe(withQuery('/pages/route/detail', { id }));
}
function goPlan(route?: CardRoute): void {
  if(route && selectedId.value!==route.id) void choose(route.id,route,true)
  planner.value?.prefill({mode:'ai',routeName:route?.name || '',activity:route?.type || '',routeId:route?.id || ''})
  expanded.value=true
  toTop()
}
function goRecommended(): void { navigateSafe('/pages/routes/routes?tab=recommended'); }
function goGearRecs(): void { navigateSafe('/pages/gear/gear?tab=recommended'); }

async function loadRoutes(): Promise<void> {
  loadingRoutes.value = true;
  routeError.value = '';
  try {
    const data = await getRecommendedRoutes('', 6, true);
    season.value = data.season || '';
    homeRoutes.value = data.items || [];
  } catch (err) {
    routeError.value = err instanceof Error ? err.message : '路线推荐加载失败';
  } finally {
    loadingRoutes.value = false;
  }
}

async function loadGear(): Promise<void> {
  loadingGear.value = true;
  gearError.value = '';
  try {
    const recs = await listGearRecommendations();
    const active = (recs.items || []).filter((item) => item.status !== 'ignored').slice(0, 3);
    if (active.length) {
      homeGear.value = active.map((item) => ({
        key: 'rec-' + item.id, recId: item.id, name: item.name, category: item.category,
        ledgerCategory: ledgerCategoryOf(item.category, item.ledgerCategory), priceRange: item.priceRange || [],
        reason: item.reason, sourceType: item.sourceType, retrievedAt: item.retrievedAt || item.createdAt,
        uncertainty: item.uncertainty, status: item.status,
      }));
      return;
    }
    // 尚无个人推荐装备：展示公共装备库前 3 条（标注内置装备库）作为入门推荐
    const lib = await listGearLibrary();
    homeGear.value = (lib.items || []).slice(0, 3).map((item) => ({
      key: 'lib-' + item.id, recId: '', name: item.name, category: item.category,
      ledgerCategory: ledgerCategoryOf(item.category, item.ledgerCategory), priceRange: item.priceRange || [],
      reason: item.reason, sourceType: 'builtin', retrievedAt: item.updatedAt,
      uncertainty: item.uncertainty, status: 'active',
    }));
  } catch (err) {
    gearError.value = err instanceof Error ? err.message : '装备推荐加载失败';
  } finally {
    loadingGear.value = false;
  }
}

async function reload(): Promise<void> {
  try {
    const meta = await getMeta();
    version.value = meta.version;
  } catch { /* 版本号非阻塞 */ }
  await Promise.all([loadRoutes(), loadGear()]);
}

async function joinGear(item: HomeGear): Promise<void> {
  if (busyKey.value || joined[item.key]) return;
  if (!LEDGER_CATEGORIES.includes(item.ledgerCategory)) {
    showToast('该装备类别暂不支持加入台账', 'warning');
    return;
  }
  busyKey.value = item.key + ':join';
  try {
    const mid = item.priceRange.length >= 2 ? Math.round((item.priceRange[0] + item.priceRange[1]) / 2) : 0;
    await createGear({
      name: item.name, category: item.ledgerCategory, purchasePrice: mid,
      notes: `来自${gearSourceLabel(item.sourceType)}；${item.uncertainty || '参考价以商家页面为准'}`.slice(0, 300),
    });
    joined[item.key] = true;
    showToast('已加入「我的装备」，可在装备页查看与编辑', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '加入失败，请稍后重试', 'error');
  } finally {
    busyKey.value = '';
  }
}

async function wishGear(item: HomeGear): Promise<void> {
  if (busyKey.value || wished[item.key]) return;
  busyKey.value = item.key + ':wish';
  try {
    let id = item.recId;
    if (!id) {
      const created = await createGearRecommendation({
        name: item.name, category: item.category, priceRange: item.priceRange, reason: item.reason,
        sourceType: 'builtin', retrievedAt: item.retrievedAt, uncertainty: item.uncertainty,
      });
      id = created.item.id;
      item.recId = id;
    }
    await updateGearRecommendationStatus(id, 'wishlist');
    wished[item.key] = true;
    showToast('已标记想买，可在「装备 → 推荐装备」查看', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '操作失败，请稍后重试', 'error');
  } finally {
    busyKey.value = '';
  }
}


let initial:Record<string,string>={}
let ready=false
let consumed=''
let linkSequence=0
async function consume(){
  if(!ready) return
  let params=initial
  // #ifdef H5
  const hash=window.location.hash
  if(hash.includes('?')){
    params={}
    new URLSearchParams(hash.slice(hash.indexOf('?')+1)).forEach((value,key)=>{params[key]=value})
  }
  // #endif
  const query=takePlanningQuery()
  if(query) params={mode:'manual',query}
  const key=JSON.stringify(params)
  if(key===consumed && !query) return
  consumed=key
  const token=++linkSequence
  reader.cancel()
  if(params.mode || params.routeName || params.routeId){
    try{
      if(params.routeId){
        const r=await reader.read(params.routeId)
        params={...params,activity:r.type,routeName:r.name}
      }else if(params.routeName){
        const name=params.routeName.trim()
        const {routes}=await listRoutes({q:name})
        const possible=routes.filter(r=>r.name.trim()===name && (!params.region || params.region===r.region) && (!params.activity || params.activity===r.type))
        if(token!==linkSequence) return
        if(possible.length>1){queryText(name);return}
        if(possible.length===1) params={...params,routeId:possible[0].id}
      }
      if(token===linkSequence) planner.value?.prefill(params)
    }catch{message.value='指定路线无法读取，请核对路线或重试'}
  }
  if(token!==linkSequence) return
  if(params.focusRouteId) void choose(params.focusRouteId)
  else if(params.focusName || params.focusLat || params.focusLon){
    const point={lat:Number(params.focusLat),lon:Number(params.focusLon)}
    if(params.focusLat && params.focusLon && validPoint(point)){
      reader.cancel()
      current.value=undefined
      message.value=''
      land({...point,routeId:'custom-focus',name:params.focusName || '我的路线'})
    }else message.value='暂无可靠的路线坐标，请补充地点'
  }
}
function queryText(text:string){query.value=text;searchOpen.value=true}
onLoad(o=>{initial=(o || {}) as Record<string,string>})
onShow(consume)
onMounted(()=>{
  ready=true
  syncLayout()
  uni.onWindowResize(syncLayout)
  void reload()
  void consume()
  // #ifdef H5
  window.addEventListener('hashchange',consume)
  // #endif
})
onUnmounted(()=>{
  reader.cancel()
  linkSequence++
  uni.offWindowResize(syncLayout)
  // #ifdef H5
  window.removeEventListener('hashchange',consume)
  // #endif
})

</script>
<style scoped>
.rec-section { display: flex; flex-direction: column; gap: 8px; }
.rec-section-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.rec-section-title-wrap { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.rec-section-title { font-size: 15px; font-weight: 800; color: var(--he-color-text); line-height: 1.3; }
.rec-section-sub { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.45; text-wrap: pretty; }
/* 文本链「全部 ›」：命中区放大到 44×44（视觉仍小字），颜色走主题链接色 */
.rec-more { flex: none; min-height: 44px; min-width: 44px; display: inline-flex; align-items: center; justify-content: center; font-size: 12.5px; font-weight: 700; color: var(--he-link); cursor: pointer; padding: 0 2px; margin: 0; }
.rec-more:focus-visible, .hr-plan-link:focus-visible, .hg-plan-link:focus-visible { outline: 3px solid var(--he-color-caution); outline-offset: 2px; border-radius: 8px; }
.home-route-list, .home-gear-list { display: flex; flex-direction: column; gap: 10px; }
.home-route-card, .home-gear-card { display: flex; flex-direction: column; gap: 6px; }
.hr-top, .hg-top { display: flex; align-items: flex-start; gap: 8px; }
.hr-rank { flex: none; min-width: 34px; height: 34px; border-radius: 12px; background: var(--he-color-accent); color: var(--he-color-on-accent); border: 2px solid var(--he-color-border); display: grid; place-items: center; font-size: 13px; font-weight: 800; font-family: var(--he-font-num); }
.hr-name { flex: 1; min-width: 0; font-size: 15.5px; font-weight: 800; color: var(--he-color-text); line-height: 1.35; overflow-wrap: anywhere; }
/* 元信息独占一行：每段 nowrap、片段之间 flex 换行，禁止「3」与「h」被拆开 */
.hr-meta-row { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; }
.hr-meta-item { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.5; white-space: nowrap; }
.hr-score { flex: none; font-size: 19px; font-weight: 800; color: var(--he-color-text); font-family: var(--he-font-num); white-space: nowrap; }
.hr-score-unit { font-size: 11px; font-weight: 600; color: var(--he-color-muted); }
.hr-tags { display: flex; flex-wrap: wrap; gap: 5px; }
.hr-reason { font-size: 12.5px; font-weight: 500; color: var(--he-color-text); line-height: 1.55; text-wrap: pretty; }
.hr-source, .hg-source { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.5; text-wrap: pretty; }
.hr-actions, .hg-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 2px; }
.hr-plan-link, .hg-plan-link { margin-left: auto; min-height: 44px; display: inline-flex; align-items: center; padding: 0 4px; font-size: 12.5px; font-weight: 700; color: var(--he-link); cursor: pointer; white-space: nowrap; }
.hg-name { flex: 1; min-width: 0; font-size: 14.5px; font-weight: 700; color: var(--he-color-text); overflow-wrap: anywhere; }
.hg-meta { font-size: 12px; font-weight: 600; color: var(--he-color-text); }
.hg-reason { font-size: 12.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.55; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; text-wrap: pretty; }
.hg-warn { font-size: 11.5px; font-weight: 500; color: var(--he-color-caution); line-height: 1.5; text-wrap: pretty; }
.home-foot { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.55; padding: 2px 2px 6px; text-wrap: pretty; }

@media (max-width: 900px) {
  .rec-section-title { font-size: 14.5px; }
  .hr-actions :deep(.app-btn-wrap), .hg-actions :deep(.app-btn-wrap) { flex: 0 1 auto; }
}
</style>
