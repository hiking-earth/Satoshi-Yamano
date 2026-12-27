<!-- 官网 AI 首页。地球和规划共享选中路线，推荐列表在首屏下方独立展示。 -->
<template>
  <PageShell fluid active="index" :version="version">
    <view class="ai-home" :class="{expanded,typing:keyboardHeight>0}" :style="keyboardHeight ? {height:keyboardHeight+'px'} : {}">
      <view class="ai-workspace">
        <view class="map-column">
          <view class="map-box">
            <MapStage ref="stageRef" :markers="markers" :selected-id="selectedId" @select="onSelect" @viewport="refreshPoints" />
          </view>
          <view v-if="notice" class="status" role="status">{{ notice }}</view>
          <view v-if="focusTarget" class="route-bar">
            <view class="route-title">
              <text>{{ temporary ? '正在预览 · ' : '' }}{{ focusTarget.name }}</text>
              <text class="route-note">{{ current ? current.distanceKm+' km · '+current.durationHours+' h · 风险'+current.riskLevel : catalogItem?.category || '仅显示位置' }}</text>
            </view>
            <button v-if="choiceIndex>=0 && choices.length>1" @click="cycle">{{ choiceIndex+1 }}/{{ choices.length }}　下一条</button>
            <button v-if="current || catalogItem" @click="openDetail(selectedId)">详情</button>
          </view>
        </view>
        <view class="plan-column">
          <button v-if="!overlay" class="drawer-toggle" :aria-expanded="expanded" @click="expanded=!expanded">{{expanded?'收起规划 ↓':'展开规划 ↑'}}</button>
          <view v-if="overlay" class="preview-panel" role="status">
            <template v-if="cluster.length">
              <text class="preview-title">此区域有 {{ cluster.length }} 条资料</text>
              <button v-for="member in cluster" :key="member.id" class="restore" @click="focus(member.id)">{{member.name}} · {{member.region}}{{member.id.startsWith('ext-') ? ' · '+member.id.slice(4).toUpperCase() : ''}} ›</button>
            </template>
            <template v-else-if="catalogItem && !current">
              <text class="preview-title">{{catalogItem.name}}</text>
              <text>{{catalogItem.region}} · {{catalogItem.category}} · {{catalogItem.coordinateRole}}</text>
              <text>{{notice}} · 非导航用途</text>
              <text>{{catalogItem.sources[0]?.label}} · {{catalogItem.sources[0]?.collectedAt?.slice(0,10)}} · {{catalogItem.status}}</text>
              <text>{{catalogItem.reasons.join('；')}}</text>
              <AppButton @click="openDetail(catalogItem.id)">查看资料与来源</AppButton>
            </template>
            <template v-else-if="current && temporary">
              <text class="preview-title">{{ current.region }} · {{ current.type }}</text>
              <text>{{ current.source?.label || '示例路线' }} · 更新 {{ current.updatedAt }}</text>
              <text>风险{{ current.riskLevel }} · 请向官方复核开放、预约和天气。仅供行前参考。</text>
              <AppButton :loading="planning" :disabled="planning" @click="useRoute(current)">用这条路线规划</AppButton>
            </template>
            <text v-if="!current && !catalogItem && !cluster.length">{{ notice || focusTarget?.name }}</text>
            <button v-if="scope" class="restore" @click="returnToLibrary">返回筛选结果</button>
            <button class="restore" role="button" tabindex="0" @keydown.enter.prevent="restore" @click="restore">{{ activePlan ? '返回'+activePlan.name+'方案' : '返回规划' }}</button>
          </view>
          <PlanningPanel v-show="!overlay" :expanded="expanded" ref="panel" @routes="showChoices" @expand="expandPanel"/>
        </view>
      </view>
      <view class="earth-rec-col">
        <!-- 路线推荐 · 当前季节 -->
        <view class="rec-section">
          <view class="rec-section-head">
            <view class="rec-section-title-wrap">
              <text class="rec-section-title">路线推荐 · 当前季节{{ season ? `（${season}季）` : '' }}</text>
              <text class="rec-section-sub">季节榜单前 3 · 规则排序，示例档案请向官方复核</text>
            </view>
            <view class="rec-more" role="button" tabindex="0" aria-label="查看全部推荐路线" @click="goRecommended" @keydown.enter.prevent="goRecommended">全部 ›</view>
          </view>

          <AppSkeleton v-if="loadingRoutes" variant="card" :rows="2" :loading="true" />
          <AppError v-else-if="routeError" :message="routeError" title="路线推荐加载失败" @retry="reload" />
          <AppEmpty v-else-if="!homeRoutes.length" title="暂无当季推荐" desc="调整条件生成方案，或到路线库浏览全部示例路线。" cta-text="去规划" @cta="goPlan()" />
          <view v-else class="home-route-list">
            <AppCard v-for="route in previewRoutes" :key="route.id" padding="sm" class="home-route-card" hoverable>
              <view class="hr-top">
                <view class="hr-rank" aria-hidden="true">#{{ route.rank }}</view>
                <button role="button" tabindex="0" @keydown.enter.prevent="openDetail(route.id)" class="hr-name" @click="openDetail(route.id)">{{ route.name }} ›</button>
                <text class="hr-score"><text class="hr-score-unit">当季推荐分 </text>{{ route.recommendScore }}</text>
              </view>
              <view class="hr-meta-row">
                <text class="hr-meta-item">{{ route.type }}</text>
                <text class="hr-meta-item">{{ route.region }}</text>
                <text class="hr-meta-item">{{ route.distanceKm }} km</text>
                <text class="hr-meta-item">{{ route.durationHours }} h</text>
              </view>
              <view class="hr-summary">
                <AppTag :tone="route.riskLevel === '高' ? 'danger' : route.riskLevel === '中' ? 'warn' : 'accent'" :label="'风险 ' + route.riskLevel" />
                <button class="hr-source" :aria-expanded="!!details[route.id]" @click="details[route.id]=!details[route.id]">{{ route.source?.label || '示例档案' }} · {{ route.updatedAt }} {{ details[route.id]?'−':'＋' }}</button>
              </view>
              <view v-if="details[route.id]" class="hr-reason">
                {{ route.difficulty }} · 爬升 {{ route.ascentM }} m · {{ route.reasons.join('。') || route.summary }}
                {{ route.uncertainty?.join('。') || '示例路线，开放、预约及天气请向官方复核' }}
              </view>
              <view class="hr-actions">
                <AppButton variant="primary" size="sm" icon="location" @click="locateRoute(route)">地图预览</AppButton>
                <AppButton variant="ghost" size="sm" @click="useRoute(route)">用此路线规划</AppButton>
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
import PlanningPanel from '@/components/PlanningPanel.vue'
import type { CatalogDetail, CatalogPoint } from '@/types'
import { catalogPoints,getCatalog,getRoute } from '@/api'
import { takePlanningQuery } from '@/services/nav'
import type { Route, AgentRecommendationRoute } from '@/types'
import { computed, nextTick, onMounted, onUnmounted, reactive, ref } from 'vue';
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
  createGear, createGearRecommendation, getMeta, getRecommendedRoutes, listGearLibrary, listGearRecommendations,
  updateGearRecommendationStatus,
} from '@/api';
import {readFilters} from '@/services/catalog-filters'
import { navigateSafe, navigateBackSafe, withQuery } from '@/services/nav';
import type { StreetMarker } from '@/components/map/street-canvas';
import type { RecommendedRoute } from '@/types';

const version = ref('v0.0.3');
const season = ref('');
const homeRoutes = ref<RecommendedRoute[]>([]);
const loadingRoutes = ref(true);
const routeError = ref('');
const selectedId = ref('');

const stageRef=ref<InstanceType<typeof MapStage>>()
const panel=ref<InstanceType<typeof PlanningPanel>>()
const current=ref<Route>()
const catalogItem=ref<CatalogDetail>()
const buckets=ref<CatalogPoint[]>([])
const cluster=ref<CatalogPoint['members']>([])
const scope=ref<Record<string,string>>()
let lastBox:Record<string,number>={}
function returnToLibrary(){
  navigateBackSafe(withQuery('/pages/routes/routes',{...scope.value,tab:'library'}))
}
let viewportNo=0
async function refreshPoints(box:Record<string,number>){
  lastBox=box
  const seq=++viewportNo
  try{
    const data=await catalogPoints({...readFilters(scope.value),...box})
    if(seq===viewportNo)buckets.value=data.items
  }catch{ if(seq===viewportNo)buckets.value=[] }
}
const choices=ref<AgentRecommendationRoute[]>([])
const choiceIndex=computed(()=>choices.value.findIndex(r=>r.routeId===selectedId.value))
const focusTarget=ref<{routeId:string;name:string;lat:number;lon:number;score?:number}>()
const activePlan=ref<AgentRecommendationRoute>()
const temporary=ref(false)
const planning=ref(false)
const waiting=ref(false)
const overlay=computed(()=>temporary.value || waiting.value)
const details=reactive<Record<string,boolean>>({})
const expanded=ref(false)
const keyboardHeight=ref(0)
// #ifdef H5
function keyboardResize(){
  const screen=window.visualViewport
  const input=/INPUT|TEXTAREA/.test(document.activeElement?.tagName || '')
  keyboardHeight.value=screen && input && innerHeight-screen.height>120 ? screen.height : 0
}
// #endif
const notice=ref('')
let requestNo=0
function reveal(){
  uni.pageScrollTo({scrollTop:0,duration:0})
}
function expandPanel(){
  expanded.value=true
  reveal()
}
// 规划响应已有完整档案时复用同一份轨迹，离线返回也不会混用另一版数据。
let planRoutes:Route[]=[]
function showChoices(items:AgentRecommendationRoute[],id:string,routes:Route[]=[]){
  if(scope.value){scope.value=undefined;buckets.value=[];void refreshPoints(lastBox)}
  planRoutes=routes
  choices.value=items
  activePlan.value=items.find(r=>r.routeId===activePlan.value?.routeId) || items.find(r=>r.routeId===id)
  if(!id) return restore()
  void focus(id)
}
function cycle(){
  const choice=choices.value[(choiceIndex.value+1)%choices.value.length]
  void focus(choice.routeId)
}
function valid(lat:unknown,lon:unknown){
  return typeof lat==='number' && Math.abs(lat)<=90 && typeof lon==='number' && Math.abs(lon)<=180
}
async function focus(id:string,point?:{lat:number;lon:number;name:string}){
  // 每次交互撤销之前的请求，地图和方案在同一次校验通过后更新。
  panel.value?.cancelGeneration()
  planning.value=false
  waiting.value=true
  temporary.value=false
  const token=++requestNo
  expanded.value=false
  // #ifdef H5
  if(document.activeElement instanceof HTMLTextAreaElement) document.activeElement.blur()
  // #endif
  reveal()
  stageRef.value?.stopPreview()
  current.value=undefined
  catalogItem.value=undefined
  cluster.value=[]
  focusTarget.value=undefined
  selectedId.value=''
  notice.value='正在读取路线…'
  try{
    if(id.startsWith('ext-')){
      const data=await getCatalog(id)
      if(token!==requestNo)return
      const item=data.item
      catalogItem.value=item
      if(!item.plannerEligible || data.cachedAt){
        waiting.value=false
        temporary.value=true
        selectedId.value=id
        const line=item.trackKind==='mappedGeometry'?'OSM 地图线形，非实测 GPS':item.trackKind==='gpsRecorded'?'实测 GPS':item.center?'仅有参考位置，暂无轨迹':'暂无可靠坐标'
        notice.value=(data.cachedAt?'离线缓存 '+data.cachedAt+' · ':'')+line
        if(item.center){
          const target={routeId:id,name:item.name,...item.center}
          focusTarget.value=target
          await nextTick()
          if(token===requestNo)stageRef.value?.focusRoute({...target,segments:item.segments,trackKind:item.trackKind})
        }else stageRef.value?.go3d()
        return
      }
    }
    const snapshot=id.startsWith('ext-')?undefined:planRoutes.find(item=>item.id===id)
    const route=id ? snapshot || (await getRoute(id)).route : undefined
    if(token!==requestNo) return
    if(id && route?.id!==id) throw Error('路线已下线')
    const center=route?.center || point
    if(!center || !valid(center.lat,center.lon)) throw Error('缺少有效位置，请选择其他路线')
    const track=route?.track
    const usable=track && track.length>2 && track.every(p=>valid(p.lat,p.lon)) ? track : []
    const target={routeId:id || 'local-point',name:route?.name || point?.name || '路线位置',lat:center.lat,lon:center.lon}
    const candidate=choices.value.find(item=>item.routeId===id)
    if(candidate){
      if(route && !snapshot) planRoutes.push(route)
      activePlan.value=candidate
      panel.value?.syncOption(id)
    }
    temporary.value=!candidate && (!!route || !!activePlan.value)
    waiting.value=false
    current.value=route
    selectedId.value=target.routeId
    focusTarget.value=target
    notice.value=usable.length || route?.segments?.length?'':'暂无轨迹，仅展示落点'
    await nextTick()
    if(token===requestNo) stageRef.value?.focusRoute({...target,track:usable,segments:route?.segments,trackKind:route?.trackKind})
  }catch(e){
    if(token!==requestNo) return
    catalogItem.value=undefined
    waiting.value=false
    temporary.value=true
    notice.value=e instanceof Error?e.message:'无法读取路线'
  }
}

function restore(){
  if(activePlan.value && !scope.value) return void focus(activePlan.value.routeId)
  ++requestNo
  panel.value?.cancelGeneration()
  stageRef.value?.stopPreview()
  stageRef.value?.go3d()
  waiting.value=temporary.value=planning.value=false
  notice.value=selectedId.value=''
  current.value=focusTarget.value=undefined
  catalogItem.value=undefined
  cluster.value=[]
}
async function useRoute(route:Route){
  if(planning.value) return
  if(current.value?.id!==route.id){
    const expected=requestNo+1
    await focus(route.id)
    if(requestNo!==expected || selectedId.value!==route.id) return
  }
  if(choiceIndex.value>=0){ panel.value?.syncOption(route.id);return reveal() }
  const token=requestNo
  planning.value=true
  try{ await panel.value?.planRoute(route) }
  catch(e){ if(token===requestNo) notice.value=e instanceof Error?e.message:'规划失败，请重试' }
  finally{ if(token===requestNo) planning.value=false }
}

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
const baseMarkers = computed<StreetMarker[]>(() => homeRoutes.value
  .filter((route) => route.center && Number.isFinite(route.center.lat) && Number.isFinite(route.center.lon))
  .slice(0, 3)
  .map((route) => ({
    id: route.id, name: route.name, region:route.region, lat: route.center.lat, lon: route.center.lon,
    score: route.recommendScore, selected: route.id === selectedId.value,
  })));

const previewRoutes=computed(()=>homeRoutes.value.slice(0,3))
const previewGear=computed(()=>homeGear.value.slice(0,3))
const markers = computed<StreetMarker[]>(() => {
  const target = focusTarget.value;
  const list:StreetMarker[] = scope.value || target?.routeId.startsWith('ext-') ? [] : [...baseMarkers.value]
  if(!target || scope.value){
    buckets.value.forEach(({lat,lon,members},idx)=>{
      const first=members[0]
      if(!first || (members.length===1 && first.id===target?.routeId) || (members.length===1 && list.some(m=>m.id===first.id)))return
      list.push({lat,lon,count:members.length,id:members.length>1?'cluster-'+idx:first.id,name:members.length>1?members.length+' 条资料':first.name,region:first.region})
    })
  }
  if (!target) return list;
  const exists = list.some((item) => item.id === target.routeId);
  if (exists) return list;
  return [{ id: target.routeId, name: target.name, lat: target.lat, lon: target.lon, score: target.score, selected: target.routeId === selectedId.value }, ...list];
});

function gearSourceLabel(source: string): string {
  if (source === 'ai') return 'AI 联网检索 · 以商家为准';
  if (source === 'forum') return '论坛收录';
  return '内置装备库';
}
function shortTime(value: string): string {
  return (value || '').replace('T', ' ').slice(0, 16) || '时间未记录';
}

function onSelect(id:string){
  if(id.startsWith('cluster-')){
    ++requestNo
    panel.value?.cancelGeneration()
    waiting.value=planning.value=expanded.value=false
    cluster.value=buckets.value[Number(id.slice(8))]?.members || []
    temporary.value=true
    notice.value=''
    return
  }
  if(id==='local-point' && focusTarget.value) return void focus('',focusTarget.value)
  void focus(id)
}
function locateRoute(route:RecommendedRoute){ onSelect(route.id) }
function openDetail(id: string): void {
  if (!id) return;
  navigateSafe(withQuery('/pages/route/detail', { ...scope.value,id }));
}

function goPlan(route?:Route){
  panel.value?.prefill({mode:'ai',routeId:route?.id || '',activity:route?.type || '',routeName:route?.name || ''})
  expandPanel()
}
function goRecommended(): void { navigateSafe('/pages/routes/routes?tab=recommended'); }
function goGearRecs(): void { navigateSafe('/pages/gear/gear?tab=recommended'); }

async function loadRoutes(): Promise<void> {
  loadingRoutes.value = true;
  routeError.value = '';
  try {
    const data = await getRecommendedRoutes('', 6);
    season.value = data.season || '';
    homeRoutes.value = (data.items || []).slice(0, 3);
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

let entry:Record<string,string>={}
let lastEntry=''
let mounted=false
function applyEntry(){
  if(!mounted) return
  const params:Record<string,string>={}
  // #ifndef H5
  Object.assign(params,entry)
  // #endif
  // #ifdef H5
  const hash=window.location.hash
  if(hash && !/^#\/(pages\/index\/index)?(\?|$)/.test(hash)) return
  if(hash.includes('?')) new URLSearchParams(hash.split('?')[1]).forEach((v,k)=>{params[k]=v})
  // #endif
  // 部分旧分享链接经 uni.redirectTo 二次转义。只还原仍含 UTF-8 转义的文本字段。
  for(const key of ['routeName','activity','focusName','region']){
    const value=params[key]
    if(value && /%[c-f][0-9a-f]%[89ab][0-9a-f]/i.test(value)){
      try{params[key]=decodeURIComponent(value)}catch{ /* 保留原文本 */ }
    }
  }
  const query=takePlanningQuery()
  const key=JSON.stringify(params)
  if(!query && key===lastEntry && (!params.focusRouteId || params.focusRouteId===selectedId.value)) return
  lastEntry=key
  if(params.catalog==='1' || scope.value){
    choices.value=[]
    activePlan.value=undefined
    planRoutes=[]
    scope.value=params.catalog==='1'?{...readFilters(params),page:params.page,scroll:params.scroll,catalog:'1'}:undefined
    buckets.value=[]
    cluster.value=[]
    void refreshPoints(lastBox)
  }
  if(query || params.mode || params.activity || params.routeName){
    panel.value?.prefill(query?{mode:'manual',query}:params)
    expandPanel()
  }
  if(params.focusRouteId){
    const id=params.focusRouteId
    void focus(id).then(()=>{
      if(params.planCatalog && current.value?.id===id)void useRoute(current.value)
    })
  }
  else if(params.focusLat && params.focusLon) void focus('',{lat:Number(params.focusLat),lon:Number(params.focusLon),name:params.focusName})
}
onLoad(options=>{entry=(options||{}) as Record<string,string>})
onShow(applyEntry)
onMounted(()=>{
  mounted=true
  applyEntry()
  void reload()
  // #ifdef H5
  window.addEventListener('hashchange',applyEntry)
  window.visualViewport?.addEventListener('resize',keyboardResize)
  // #endif
})
onUnmounted(()=>{
  requestNo++
  // #ifdef H5
  window.removeEventListener('hashchange',applyEntry)
  window.visualViewport?.removeEventListener('resize',keyboardResize)
  // #endif
})
</script>
<style scoped>
.ai-home{max-width:1504px;padding:16px 24px 32px;margin:auto;box-sizing:border-box}
.ai-workspace{display:grid;grid-template-columns:minmax(0,1fr) clamp(360px,34vw,460px);gap:22px;height:calc(100vh - 120px);height:calc(100dvh - 120px);min-height:490px}
.map-column,.plan-column{display:flex;flex-direction:column;min-width:0;min-height:0}
.map-box,.plan-column :deep(.planner){min-height:0;flex:1}
.map-box{position:relative}
.map-box :deep(.map-stage){position:absolute;inset:0;box-sizing:border-box;min-height:0}
.route-bar{display:flex;align-items:center;gap:8px;padding:13px 0 0}
.route-title{display:flex;flex:1;min-width:0;flex-direction:column;font-size:15px;font-weight:800}
.route-note,.status{font-size:12px;color:var(--he-color-muted);padding-top:4px}
.route-bar button,.drawer-toggle{font-size:13px;font-weight:bold;color:var(--he-color-text);background:var(--he-color-panel);line-height:44px;border-radius:16px;padding:0 12px;margin:0}
.drawer-toggle{display:none}
.earth-rec-col{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:28px}
.home-foot{grid-column:1/-1}
.rec-section{min-width:0}
@media(max-width:900px) and (max-height:740px) and (orientation:portrait){
 .ai-workspace .map-column{height:34dvh;min-height:196px}
 .ai-home.expanded .map-column{height:154px;min-height:154px}
 .ai-workspace :deep(.agent-foot){display:none}
}
@media(max-width:900px) and (orientation:landscape){
 .ai-home .ai-workspace{min-height:0;height:calc(100dvh - 164px)}
 .ai-home .ai-workspace .map-column{min-height:0}
 .ai-home .ai-workspace .map-column :deep(.map-credit){right:56px}
 .ai-home .ai-workspace :deep(.agent-input-row){padding:3px 9px}
 .ai-home .ai-workspace :deep(.agent-row-line){grid-template-areas:"cam text voice send";grid-template-columns:48px 1fr 48px 48px}
 .ai-home .ai-workspace :deep(.agent-foot){display:none}
 .ai-home .ai-workspace :deep(.map-ctrl){width:30px;height:30px}
}

@media(max-width:900px){
 .ai-home{padding:8px 12px 16px}
 .ai-workspace{display:flex;flex-direction:column;gap:4px;height:calc(100vh - 166px);height:calc(100dvh - 166px - var(--syz-safe-bottom) - var(--syz-safe-top));min-height:450px}
 .map-column{height:36vh;height:36dvh;flex:none;min-height:216px}
 .plan-column{flex:1}
 .drawer-toggle{display:block;flex:none;line-height:44px;background:transparent;font-size:12px}
 .drawer-toggle:after{border:0}
 .expanded .map-column{height:22dvh;min-height:148px}
 .expanded :deep(.map-credit){bottom:5px}
 .expanded :deep(.map-tools){display:grid;grid-template-columns:44px 44px;right:4px}
 .expanded :deep(.map-ctrl){height:44px;width:44px}
 .expanded :deep(.map-scale){bottom:4px}
 .expanded :deep(.pin-actions){display:none}
 .expanded :deep(.map-credit){right:4px}
 .ai-home.typing .ai-workspace{height:calc(100% - 80px);min-height:220px}
 .typing .map-column,.typing .drawer-toggle{display:none}
 .expanded .route-bar,.expanded .status{display:none}
 .route-bar{padding:8px 2px 0}
 .route-bar button{padding:0 9px}
 .route-title{font-size:13px}
 .earth-rec-col{grid-template-columns:100%;gap:18px}
}
@media(max-height:540px) and (min-width:650px){
 .ai-workspace{display:grid;grid-template-columns:1fr 330px;min-height:360px;gap:14px}
 .ai-workspace .map-column{height:auto}
 .drawer-toggle{display:none}
}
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


.preview-panel{display:flex;flex:1;min-height:0;flex-direction:column;justify-content:safe center;padding:16px;gap:12px;overflow:auto;background:var(--he-color-panel);border:1px solid var(--he-line);border-radius:20px;font-size:13px;line-height:1.5}
.preview-panel>*{flex:none}
.preview-title{font-weight:800;font-size:17px}
.restore,.home-route-card button{color:inherit;background:transparent;line-height:1.5;padding:0;min-height:44px;margin:0;display:flex;align-items:center;text-align:left}
.restore{justify-content:center;font-size:14px;font-weight:700;background:var(--he-color-surface);width:100%}
.home-route-card button:after{border:none}
.hr-summary{display:flex;align-items:center;gap:8px}
.home-route-card .hr-source{white-space:nowrap;overflow:hidden;font-size:12px}
.home-route-card .hr-meta-item{font-size:13px}
.home-route-card .hr-top{align-items:center}
.ai-home .home-route-card,.ai-home .home-gear-card{box-shadow:none!important;border:1px solid var(--he-line)!important;border-radius:14px!important}
.ai-home .hr-actions :deep(.wd-button){min-height:44px}
.ai-home .drawer-toggle,.route-bar button{min-height:44px;min-width:44px}
</style>
