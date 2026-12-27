<!-- 外部路线与地点详情。没有审核资格时仅展示证据与可用预览。 -->
<template>
  <view class="record">
    <AppButton size="sm" variant="ghost" @click="back">‹ 返回</AppButton>
    <view v-if="item" class="paper">
      <text class="tag">{{item.status}} · {{item.sportLabel}} {{item.region || item.location}}</text>
      <text class="title">{{item.name}}</text>
      <text class="source" selectable>{{item.id}}</text>
      <text v-if="item.altitudeM!=null">来源海拔 {{item.altitudeM}} m</text>
      <text v-if="item.difficulty && item.kind!=='diveSite'">来源难度 {{sourceLabel(item.difficulty)}}</text>
      <text v-if="item.alias && item.alias!==item.name">{{item.alias}}</text>
      <text v-if="cached">离线缓存 {{cached}} · 审核状态请联网确认</text>
      <view v-if="item.kind==='diveSite'" class="dive">
        <view class="dive-title"><text>潜点资料</text><text class="stamp">来源批次 {{item.batch}}</text></view>
        <view class="metrics">
          <view v-if="item.depthMinM!=null && item.depthMaxM!=null"><text>深度范围</text>{{item.depthMinM}}–{{item.depthMaxM}} m</view>
          <view v-if="item.entryType"><text>入水方式</text>{{sourceLabel(item.entryType)}}</view>
          <view v-if="item.difficulty"><text>来源难度</text>{{sourceLabel(item.difficulty)}}</view>
          <view v-if="item.waterTempMinC!=null && item.waterTempMaxC!=null"><text>水温范围</text>{{item.waterTempMinC}}–{{item.waterTempMaxC}} °C</view>
          <view v-if="item.visibilityMinM!=null && item.visibilityMaxM!=null"><text>能见度</text>{{item.visibilityMinM}}–{{item.visibilityMaxM}} m</view>
          <view v-if="item.current"><text>水流</text>{{sourceLabel(item.current)}}</view>
        </view>
        <text v-if="item.bestMonths?.length">来源所列月份 · {{item.bestMonths.join('、')}} 月</text>
        <text v-if="item.marineLife?.length">记录物种 · {{item.marineLife.join('、')}}</text>
        <text class="disclaimer">以上为收录资料，非实时水况。请向当地管理方及专业潜水机构复核。</text>
      </view>
      <view v-else class="facts">
        <text v-if="item.distanceKm!=null">{{item.distanceKm}} km</text>
        <text v-if="item.durationDays">{{item.durationDays}} 天</text>
        <text v-if="item.durationHours">{{item.durationEstimated?'来源估算 ':''}}{{item.durationHours}} h</text>
        <text v-else-if="['route','itinerary'].includes(item.kind)">活动时长暂无数据</text>
      </view>
      <text v-if="item.center">{{item.coordinateRole}} · {{item.center.lat.toFixed(5)}}, {{item.center.lon.toFixed(5)}} · {{item.coordinateStatus==='verified'?'资料交叉核对，未经实测':'未经实地核验'}}</text>
      <text v-else>暂无可靠位置，不在地图标点</text>
      <text>{{item.trackKind==='mappedGeometry'?'OSM 地图线形 · 非实测 GPS':item.trackKind==='gpsRecorded'?'实测 GPS':item.mapEligible?'仅有参考位置，暂无轨迹':'暂无轨迹'}}</text>
      <view class="actions">
        <AppButton v-if="item.mapEligible" @click="locate(false)">地图预览</AppButton>
        <AppButton v-if="!cached && !item.plannerEligible" variant="ghost" @click="ask">向 AI 询问资料</AppButton>
        <AppButton v-if="item.plannerEligible && !cached" variant="ghost" @click="locate(true)">用此路线规划</AppButton>
      </view>
      <view class="reason">
        <text>{{item.plannerEligible&&!cached?'已通过规划审核':'暂不可规划'}} · 风险{{item.riskStatus==='reviewed'?'已核验':item.riskStatus==='expired'?'已过期':'待核实'}}</text>
        <text v-for="why in item.reasons" :key="why">{{why}}</text>
        <text v-if="item.flags.includes('sharedCoordinates')">多条资料共享位置，保留各自来源。</text>
        <text v-if="item.flags.includes('reviewSource')">来源为估计或待复核数据。</text>
      </view>
      <text v-if="item.summary && item.summary!==item.name">{{item.summary}}</text>
      <text class="sub">来源与核验</text>
      <view v-for="s in item.sources" :key="s.recordId" class="source">
        <text>{{s.label}} · {{s.recordId}} · 收录 {{s.collectedAt?.slice(0,10)}}</text>
        <text selectable>{{s.url.split('?')[0]}}</text>
      </view>
      <view v-for="(e,k) in item.evidence" :key="k" class="source">
        <text>{{e.license}} · {{e.checkedAt}} · {{e.method}} {{ e.version?'v'+e.version:'' }}</text>
        <text selectable>{{e.url}}</text>
      </view>
      <text class="source">非导航用途。开放、预约、天气和限制请向官方复核。</text>
    </view>
    <text v-else>{{error || '正在读取资料…'}}</text>
  </view>
</template>
<script setup lang="ts">
import {sourceLabel} from '@/services/catalog-filters'
import { ref,watch } from 'vue'
import type { CatalogDetail } from '@/types'
import { getCatalog } from '@/api'
import AppButton from './ui/AppButton.vue'
import {navigateBackSafe,navigateSafe,withQuery} from '@/services/nav'
const props=defineProps<{id:string;context:Record<string,string>}>()
const item=ref<CatalogDetail>(),error=ref(''),cached=ref('')
function back(){navigateBackSafe('/pages/routes/routes')}
function ask(){
  if(!item.value || cached.value)return
  const {id,name,region}=item.value
  navigateSafe(withQuery('/pages/index/index',{mode:'ai',routeId:id,routeName:name,region,askCatalog:1}))
}
function locate(plan:boolean){
  navigateSafe(withQuery('/pages/index/index',{...props.context,focusRouteId:props.id,planCatalog:plan?1:undefined}))
}
watch(()=>props.id,async id=>{
  error.value=''
  item.value=undefined
  try{
    const data=await getCatalog(id)
    if(props.id===id){item.value=data.item;cached.value=data.cachedAt || ''}
  }catch(e){
    if(props.id===id)error.value=(e as {status?:number}).status===404?'该资料已下线，请返回路线库查看最新收录。':'资料暂不可用，请联网重试'
  }
},{immediate:true})
</script>
<style scoped>
.dive{display:flex;flex-direction:column;gap:10px;font-size:14px}
.dive-title{display:flex;align-items:center;justify-content:space-between;font-weight:800}
.stamp,.disclaimer,.metrics text{color:#466356;font-size:12px;font-weight:500}
.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.metrics>view{display:flex;flex-direction:column;gap:4px;padding:12px;background:#e9f1e6;color:#142e24;border-radius:12px;font-weight:750;font-size:16px}
@media(max-width:580px){.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.metrics>view{font-size:14px;padding:10px}}
.record{max-width:840px;margin:18px auto;line-height:1.6;font-size:15px}
.paper,.reason,.source{display:flex;flex-direction:column;overflow-wrap:anywhere}
.paper{margin-top:16px;background:var(--he-color-panel);border:1px solid var(--he-line);border-radius:20px;padding:20px;gap:12px}
.title{font-size:24px;font-weight:800;line-height:1.35}
.tag,.sub,.reason>text:first-child{font-weight:750}
.actions,.facts{display:flex;gap:12px;flex-wrap:wrap}
.reason{background:var(--he-color-surface);padding:14px;border-radius:14px;font-size:14px}
.source{color:var(--he-color-muted);font-size:13px}
</style>
