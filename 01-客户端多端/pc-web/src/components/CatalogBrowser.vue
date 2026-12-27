<!-- 运动项目优先的目录。由服务端完成全库过滤和统计，界面只负责条件、分页与恢复。 -->
<template>
  <view class="directory" @keydown.esc="drawer=''">
    <view class="search">
      <UniIcons type="search" size="20" color="#20372b"/>
      <input class="rt-input" maxlength="90" :value="f.q" :placeholder="placeholder" :aria-label="placeholder" confirm-type="search" @input="input" @confirm="run()"/>
      <button v-if="f.q" class="link" @click="set('q','')">清除关键词</button>
    </view>
    <view class="sport-head"><text>运动项目</text>
      <button class="mobile link" @click="drawer='sports'">全部项目 ⌄</button>
      <button class="mobile filter-btn" @click="drawer='filters'">筛选 {{tags.length||''}}</button>
    </view>
    <view class="strip">
      <button v-for="s in sports" :key="s.sport" class="sport" :class="{active:f.sport===s.sport}" :aria-pressed="f.sport===s.sport" :data-sport="s.sport" @click="choose(s)">
        <image class="glyph" :src="icon(s.sport)"/>{{s.label}}<text class="count">{{s.count}}</text>
      </button>
    </view>
    <view v-if="drawer" class="shade" @click="drawer=''"/>
    <view class="filters" :class="{sheet:drawer}" :role="drawer?'dialog':'group'" :aria-label="drawer==='sports'?'全部项目':'筛选资料'">
      <view v-if="drawer" class="sheet-title">{{drawer==='sports'?'全部项目':'筛选资料'}}<button aria-label="关闭" class="link" @click="drawer=''">关闭 ×</button></view>
      <view v-if="drawer==='sports'" class="sport-grid">
        <button v-for="s in sports" :key="s.sport" class="sport" :class="{active:f.sport===s.sport}" @click="choose(s)">
          <image class="glyph" :src="icon(s.sport)"/>{{s.label}}<text class="count">{{s.count}}</text>
        </button>
      </view>
      <view v-else class="groups">
        <view v-for="g in groups" :key="g.key" class="group" :class="g.key">
          <text class="label">{{g.label}}</text>
          <text v-if="g.key==='kind' && available.length===1 && (!f.kind||available.includes(f.kind))" class="single">{{kinds[available[0]]}}</text>
          <template v-else>
            <button v-for="(label,v) in g.values" :key="v" class="option" :class="{chosen:f[g.key]===v}" :aria-pressed="f[g.key]===v" :data-filter="g.key+'-'+v" @click="set(g.key,f[g.key]===v?'':String(v))">{{label}}</button>
          </template>
        </view>
        <button v-if="!drawer" class="link more" :aria-expanded="more" @click="more=!more">{{more?'收起筛选 −':'更多筛选 ＋'}}</button>
        <view v-if="more || drawer" class="advanced">
          <template v-for="key in advanced" :key="key">
            <picker v-if="options[key].length || f[key]" :range="['全部',...options[key].map(sourceLabel)]" :value="options[key].indexOf(f[key])+1" @change="pick(key,$event)">
              <view class="pick">{{key==='region'?'地区':'难度'}} · {{sourceLabel(f[key]) || '全部'}} ⌄</view>
            </picker>
          </template>
          <view v-for="g in ranges" :key="g.key" class="group">
            <text class="label">{{g.label}}</text>
            <button v-for="(label,v) in g.values" :key="v" class="option" :class="{chosen:f[g.key]===v}" @click="set(g.key,f[g.key]===v?'':String(v))">{{label}}</button>
          </view>
          <text v-if="!ranges.length && !options.region.length && !options.difficulty.length">暂无更多可筛选指标</text>
        </view>
      </view>
      <view v-if="drawer==='filters'" class="sheet-foot"><button @click="reset">重置</button><button class="active" :disabled="loading" @click="drawer=''">{{loading?'筛选中…':'查看 '+total+' 条资料'}}</button></view>
    </view>
    <view v-if="tags.length" class="tags"><button v-for="t in tags" :key="t.key" class="tag" @click="set(t.key,'')">{{t.label}} ×</button></view>
    <view class="heading" aria-live="polite">
      <view><text class="heading-title">{{title}}</text><text class="amount">{{loading?'正在筛选…':error?'加载失败':'共 '+total+' '+unit+' · 可定位 '+mapTotal}}</text></view>
      <button class="link" @click="reset">重置全部</button>
    </view>
    <text v-if="cached" class="note">离线缓存 {{cached}} · 规划资格需联网确认</text>
    <view v-if="error || (!loading && !total)" class="empty">
      <text class="title">{{error || '没有符合条件的资料'}}</text>
      <text>{{[title,f.q,...tags.map(t=>t.label)].filter(Boolean).join(' · ')}}</text>
      <button v-if="error" @click="run()">重新加载</button>
      <button v-else-if="f.q" @click="set('q','')">清除关键词</button>
      <button v-else @click="reset">解除全部条件</button>
    </view>
    <view class="page-results" :class="{paged:pageCount>1 && items.length}">
    <view class="results-anchor" aria-hidden="true"/>
    <view class="grid">
      <view v-for="item in items" :key="item.id" class="entry" :data-id="item.id">
        <view class="meta"><text>{{[item.sportLabel,item.region || item.location].filter(Boolean).join(' · ')}}</text><text class="badge">{{item.status}}</text></view>
        <text class="title">{{item.name}}<text v-if="item.duplicateName" class="short"> · {{item.id.replace(/^ext-/,'').toUpperCase()}}</text></text>
        <text v-if="facts(item)" class="facts">{{facts(item)}}</text>
        <text class="info">{{trackLabel(item)}}{{item.plannerEligible&&!cached?' · 可规划':''}}</text>
        <view class="actions">
          <button @click="detail(item.id)">查看资料</button>
          <button v-if="item.mapEligible" class="map" @click="map(item.id)">地图预览</button>
          <button v-if="item.plannerEligible&&!cached" @click="map(item.id,true)">规划</button>
          <button v-if="item.sourceType==='demo'" class="save" :aria-label="favorites.includes(item.id)?'已收藏':'收藏'" @click="emit('favorite',item.id)">{{favorites.includes(item.id)?'★':'☆'}}</button>
        </view>
      </view>
    </view>
    <view v-if="pageCount>1 && items.length" class="pager" role="group" aria-label="路线列表分页" :aria-busy="loading">
      <view class="page-controls">
        <button class="page-home" aria-label="返回路线列表第一页" :disabled="loading || page===1" @click="goToPage(1)">首页</button>
        <button class="page-prev" :disabled="loading || page===1" @click="goToPage(page-1)">上一页</button>
        <view class="page-progress" aria-live="polite">
          <text class="page-current">{{page}}</text><text> / {{pageCount}}</text>
        </view>
        <button class="page-next" :disabled="loading || page===pageCount" @click="goToPage(page+1)">下一页</button>
      </view>
      <view class="page-jump">
        <text>跳至</text>
        <input v-model="draft" class="page-input" :class="{invalid:invalidPage}"
          :style="{width:Math.min(80,64+Math.max(0,String(pageCount).length-2)*8)+'px'}"
          type="text" inputmode="numeric" confirm-type="done" :disabled="loading"
          aria-label="目标页码" :aria-invalid="invalidPage" aria-describedby="page-feedback"
          :cursor-spacing="100" @input="clearFeedback" @confirm="jump"/>
        <text>页</text>
        <button class="jump-button" :disabled="loading || !draft.trim()" @click="jump">跳转</button>
      </view>
      <view id="page-feedback" class="page-feedback" aria-live="polite">
        <text v-if="pendingPage">正在加载第 {{pendingPage}} 页…</text>
        <text v-else-if="invalidPage" role="alert">请输入 1 到 {{pageCount}} 之间的整数</text>
        <button v-else-if="failedPage" class="page-retry" @click="goToPage(failedPage)">加载失败，重试</button>
      </view>
    </view>
    </view>
    <view class="note">参考位置不代表入口或开放状态。地图线形 © OpenStreetMap contributors · ODbL，非导航用途。请向官方复核。</view>
  </view>
</template>
<script setup lang="ts">
import {getCurrentInstance,ref,computed,watch,nextTick,onUnmounted} from 'vue'
// @ts-ignore uni-ui 组件没有独立类型声明
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue'
import {listCatalog} from '@/api'
import type {SportCount,CatalogRow,CatalogPage} from '@/types'
import {withQuery,navigateSafe} from '@/services/nav'
import {pageSize,catalogPageCount,parsePage,sourceLabel,readFilters,restoreCatalog,changeSport,type Filters} from '@/services/catalog-filters'

const props=defineProps<{initial:Record<string,string>;favorites:string[]}>()
const emit=defineEmits<{(e:'favorite',id:string):void;(e:'remember',state:Record<string,string>):void}>()
const f=ref(readFilters()), page=ref(1), data=ref<CatalogPage>(),items=ref<CatalogRow[]>([])
const cached=ref(''),loading=ref(true),error=ref(''),drawer=ref(''),more=ref(false)
const total=computed(()=>data.value?.total||0),mapTotal=computed(()=>data.value?.mapTotal||0)
const options=computed(()=>data.value?.options||{region:[],difficulty:[],hours:false,distance:false})
const advanced=['region','difficulty'] as const
const kinds:Record<string,string>={route:'路线',itinerary:'行程',peak:'山峰',crag:'岩场',diveSite:'潜点'}
const sports=computed(()=>{
  const rows=data.value?.sports||[]
  return [{sport:'',label:'全部项目',count:rows.reduce((a,s)=>a+s.count,0),kinds:Object.keys(kinds)},...rows]
})
const selected=computed(()=>sports.value.find(s=>s.sport===f.value.sport)||sports.value[0])
const available=computed(()=>Object.keys(kinds).filter(k=>selected.value.kinds.includes(k)))
const type=computed(()=>f.value.kind || (available.value.length===1?available.value[0]:''))
const title=computed(()=>[selected.value.label,kinds[type.value]].filter(Boolean).join(' · '))
const unit=computed(()=>({peak:'座',crag:'个',diveSite:'个',route:'条',itinerary:'条'} as Record<string,string>)[type.value]||'条资料')
const placeholder=computed(()=>f.value.sport?'搜索'+selected.value.label+(kinds[type.value]||'资料')+'、地区或 ID':'搜索名称、地区、别名或 ID')
type Group={key:keyof Filters;label:string;values:Record<string,string>}
const groups=computed(():Group[]=>[
  {key:'kind',label:'资料类型',values:{'':'全部',...Object.fromEntries(available.value.map(k=>[k,kinds[k]]))}},
  ...(type.value==='diveSite'||f.value.entryType?[{key:'entryType' as const,label:'入水方式',values:{'':'全部',shore:'可岸潜',boat:'可船潜',both:'两者均可'}}]:[]),
  {key:'mapInfo',label:'地图信息',values:{'':'全部',track:'有轨迹',point:'仅定位'}},
  {key:'status',label:'核验状态',values:{'':'全部',pending:'待核实',plan:'可规划'}},
  {key:'source',label:'来源',values:{'':'全部',collected:'收录资料',demo:'示例'}}
])
const ranges=computed(()=>[
  {key:'hours',label:'时长',values:{'':'全部',short:'<3 h',medium:'3–<6 h',long:'≥6 h'}},
  {key:'distance',label:'距离',values:{'':'全部',short:'<10 km',medium:'10–<30 km',long:'≥30 km'}}
].filter(g=>options.value[g.key as 'hours'|'distance']||f.value[g.key as keyof Filters]) as Group[])
const tags=computed(()=>[...groups.value,...ranges.value,
  {key:'region',label:'地区',values:{}},{key:'difficulty',label:'难度',values:{}},
  {key:'group',label:'旧分组',values:{routes:'路线与行程',land:'山峰与岩场',dive:'潜点'}},
  {key:'capability',label:'能力',values:{track:'有轨迹',point:'仅定位',pending:'待核实',plan:'可规划'}}
].flatMap(g=>{
  const key=g.key as keyof Filters,v=f.value[key]
  return v?[{key,label:g.label+' · '+((g.values as Record<string,string>)[v]||sourceLabel(v))}]:[]
}))
function trackLabel(r:CatalogRow){
  return ({demo:'示例轨迹',mappedGeometry:'地图线形',gpsRecorded:'实测 GPS'} as Record<string,string>)[r.trackKind]||(r.mapEligible?'仅参考位置':'暂无坐标')
}
function facts(r:CatalogRow){
  const parts:string[]=[]
  if(r.kind==='route'){
    if(r.distanceKm!=null)parts.push(r.distanceKm+' km')
    if(r.durationHours)parts.push((r.durationEstimated?'约 ':'')+r.durationHours+' h')
    if(r.ascentM!=null)parts.push('爬升 '+r.ascentM+' m')
  }else if(r.kind==='itinerary'&&r.durationDays)parts.push(r.durationDays+' 天')
  else if(r.kind==='peak'&&r.altitudeM!=null)parts.push('来源海拔 '+r.altitudeM+' m')
  else if(r.kind==='crag'&&r.difficulty)parts.push('来源难度 '+r.difficulty)
  else if(r.kind==='diveSite'){
    if(r.depthMaxM!=null)parts.push((r.depthMinM!=null?r.depthMinM+'–':'最大 ')+r.depthMaxM+' m')
    else if(r.depthMinM!=null)parts.push('最浅 '+r.depthMinM+' m')
    if(r.entryType)parts.push(sourceLabel(r.entryType))
    if(r.difficulty)parts.push('来源'+sourceLabel(r.difficulty))
  }
  return parts.join(' · ')
}
// 列表与地图保存相同的过滤参数。只有列表恢复分页与滚动位置。
let seq=0,timer:ReturnType<typeof setTimeout>|undefined
function remember(saved?:number){
  let scroll=0
  // #ifdef H5
  scroll=Math.round(window.scrollY)
  // #endif
  const state={tab:'library',...readFilters(f.value),page:String(page.value),scroll:String(saved??scroll)}
  emit('remember',state)
  return state
}
// 详情或地图沿用用户实际看到的页，离开时未完成的翻页响应不得改写历史。
function leaveList(){
  if(!pendingPage.value)return
  ++seq
  pendingPage.value=0
  loading.value=false
  clearDraft()
}
function detail(id:string){leaveList();navigateSafe(withQuery('/pages/route/detail',{id,catalog:1,...remember()}))}
function map(id:string,plan=false){
  leaveList()
  const state=remember()
  navigateSafe(withQuery('/pages/index/index',{...state,catalog:1,focusRouteId:id,planCatalog:plan?1:undefined}))
}
const pageCount=computed(()=>catalogPageCount(total.value))
const draft=ref(''), invalidPage=ref(false)
const pendingPage=ref(0), failedPage=ref(0)
const component=getCurrentInstance()?.proxy
// #ifdef H5
// uni-input 将无障碍属性放在外层，键盘焦点实际落在其内部的原生输入框。
watch([items,loading,invalidPage],()=>{
  const field=document.querySelector('.directory .page-input input')
  if(!field)return
  field.setAttribute('aria-label','目标页码')
  field.setAttribute('aria-describedby','page-feedback')
  field.setAttribute('aria-invalid',String(invalidPage.value))
},{flush:'post'})
// #endif
function clearFeedback(){
  invalidPage.value=false
  failedPage.value=0
}
function clearDraft(){
  draft.value=''
  clearFeedback()
}
function jump(){
  if(loading.value || !draft.value.trim())return
  const target=parsePage(draft.value,pageCount.value)
  if(!target){invalidPage.value=true;return}
  goToPage(target,true)
}
function goToPage(target:number,manual=false){
  if(loading.value || target<1 || target>pageCount.value)return
  if(!manual || target===page.value)clearDraft()
  if(target===page.value)return
  void run(0,target,true)
}
// 测量列表上方的定位点，间距由页面导航高度决定。恢复历史记录时只使用存下的滚动位置。
function scrollToResults(token:number){
  const query=uni.createSelectorQuery().in(component)
  query.select('.results-anchor').boundingClientRect()
  let offset=0
  query.selectViewport().scrollOffset(view=>{
    if(!Array.isArray(view))offset=view.scrollTop||0
  })
  query.exec(([anchor])=>{
    if(token!==seq || !anchor)return
    uni.pageScrollTo({scrollTop:Math.max(0,Math.round(offset+anchor.top)),duration:0})
  })
}
async function run(scroll=0,target=1,turn=false){
  clearTimeout(timer)
  const token=++seq
  loading.value=true
  pendingPage.value=turn?target:0
  clearFeedback()
  error.value=''
  if(!turn){
    clearDraft()
    items.value=[]
    cached.value=''
  }
  const filters=readFilters(f.value)
  try{
    let res=await listCatalog({...filters,page:target,limit:pageSize})
    if(token!==seq)return
    // 数据减少时只补取一次首页；两次请求都成功前保留原来的分页、列表和地址。
    if(target>1 && target>catalogPageCount(res.total)){
      target=1
      scroll=0
      if(turn)pendingPage.value=1
      res=await listCatalog({...filters,page:1,limit:pageSize})
      if(token!==seq)return
    }
    data.value=res
    items.value=res.items
    cached.value=res.cachedAt||''
    page.value=target
    clearDraft()
    remember(scroll)
    await nextTick()
    if(token!==seq)return
    if(turn)scrollToResults(token)
    else if(scroll)uni.pageScrollTo({scrollTop:scroll,duration:0})
    revealSport()
  }catch{
    if(token!==seq)return
    if(turn)failedPage.value=target
    else {data.value=undefined;error.value='无法加载目录，请检查筛选参数或网络'}
  }finally{
    if(token===seq){loading.value=false;pendingPage.value=0}
  }
}
function revealSport(){
  // #ifdef H5
  const rail=document.querySelector('.directory .strip')
  const current=rail?.querySelector('.sport.active')
  if(rail && current){
    const area=rail.getBoundingClientRect(),cell=current.getBoundingClientRect()
    if(cell.left<area.left || cell.right>area.right)rail.scrollLeft+=cell.left-area.left-10
  }
  // #endif
}
function input(e:Event){
  f.value.q=(e as unknown as {detail:{value:string}}).detail.value
  clearDraft()
  pendingPage.value=0
  ++seq
  loading.value=true
  items.value=[]
  clearTimeout(timer)
  timer=setTimeout(()=>run(),300)
}
function set(key:keyof Filters,value:string){
  if(key==='kind'&&value&&value!=='diveSite')f.value.entryType=''
  f.value[key]=value;void run()
}
function pick(key:'region'|'difficulty',event:{detail:{value:number|string}}){set(key,options.value[key][Number(event.detail.value)-1]||'')}
function choose(s:SportCount){
  const next=changeSport(f.value,s.sport,s.kinds)
  if(next.kind!==f.value.kind||next.group!==f.value.group||next.entryType!==f.value.entryType||next.difficulty!==f.value.difficulty||next.region!==f.value.region)uni.showToast({title:'已清除不兼容的筛选条件',icon:'none'})
  drawer.value=''
  f.value=next
  void run()
}
function reset(){f.value=readFilters();more.value=false;void run()}
watch(()=>props.initial,v=>{
  const state=restoreCatalog(v)
  f.value=state.filters
  void run(state.scroll,state.page)
},{immediate:true})
onUnmounted(()=>{++seq;clearTimeout(timer)})
const paths:Record<string,string>={
  hiking:'M14 4a1.5 1.5 0 1 1-3 0 1.5 1.5 0 1 1 3 0M5 13l2-6 3 1-2 6M7 21l5-8 1-5 3 4h4M12 13l3 8M19 9v12',
  mountaineering:'M2 20l8-16 8 16H2M7 10l3 2 3-2M14 11l3-5 6 14h-5',
  trailRunning:'M18 4a1.5 1.5 0 1 1-3 0 1.5 1.5 0 1 1 3 0M5 10l4-3 6 1-4 6 5 2-2 5M14 9l3 3 5-2M10 14l-3 4H2',
  cycling:'M10 16a4 4 0 1 1-8 0 4 4 0 1 1 8 0M22 16a4 4 0 1 1-8 0 4 4 0 1 1 8 0M6 16l5-8 5 1 2 7M9 6l3 10H6M7 6h4M14 5h1l1 4',
  driving:'M3 17v-6l3-6h12l3 6v6H3M4 11h16M6 14h2m8 0h2M5 17v2m14-2v2',
  climbing:'M3 21l3-9-2-4 3-5M17 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0M8 5l2 5 5 1 4-7M14 11l-2 5-4-2-2 2M12 16l5 2-2 4',
  skiing:'M17 5a2 2 0 1 1-4 0 2 2 0 1 1 4 0M14 9l-5 3 6 3-4 3M6 7l8 3 5 3M2 15l16 6 4-1M8 8l-4 5',
  diving:'M3 9h18v6l-5 2-4-4-4 4-5-2zM7 9V6h10v3M21 9V3m-2 0h3M10 20h4',
  surfing:'M2 19c8 0 5-14 14-14q5 0 6 6-7-5-8 3 0 5 7 5M2 22h20',
  all:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z'
}
function icon(code:string){
  return 'data:image/svg+xml;charset=UTF-8,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="'+(paths[code]||paths.all)+'" fill="none" stroke="#193725" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
}
</script>
<style scoped>
.directory{margin:0 0 36px;min-width:0;color:#192f23;--line:#c9cbbd;--lime:#b8f36b}
.directory button,.pick{box-sizing:border-box;display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:44px;margin:0;padding:0 13px;font-size:14px;font-weight:650;color:inherit;background:transparent;line-height:1.35;border:1px solid var(--line);border-radius:12px;cursor:pointer;flex-shrink:0}
.directory button::after{border:none}
.directory button:focus-visible,.pick:focus-visible,.search:focus-within{outline:3px solid #357950;outline-offset:2px}
.directory button[disabled]{opacity:.45;cursor:default}
.search,.sport-head,.strip,.groups,.group,.advanced,.heading,.meta,.actions,.pager,.tags,.sheet-title,.sheet-foot{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.search{border:2px solid #182f22;background:#fffdf6;border-radius:26px;box-shadow:2px 2px #182f22;padding:0 12px 0 16px;min-height:48px;flex-wrap:nowrap}
.rt-input{flex:1;min-width:0;font-size:15px;height:44px}
.sport-head,.heading,.sheet-title{font-weight:800;font-size:17px;justify-content:space-between}
.sport-head{margin:18px 0 10px}
.directory .mobile{display:none}
.strip{gap:8px;margin-bottom:14px}
.directory .sport{flex:1 0 auto;background:#fffdf6;border:1px solid #adb5a5;padding:0 10px;font-size:14px;min-height:50px;white-space:nowrap}
.directory .active{background:var(--lime);border:2px solid #172e22;box-shadow:2px 2px #172e22}
.glyph{height:21px;width:21px;flex:none}
.count,.short{font-size:12px;font-weight:600;color:#506155;font-variant-numeric:tabular-nums}
.groups{gap:2px 22px;padding:6px 0 10px;border-bottom:1px solid var(--line)}
.group{gap:2px}
.label,.single{font-weight:650;font-size:13px;margin-right:7px;color:#526354}
.directory .option,.directory .link,.directory .tag{font-size:13px;border:0;padding:0 10px}
.directory .option{font-weight:500;min-width:44px}
.directory .chosen,.directory .tag{background:#e3ebd9;box-shadow:inset 0 0 0 1px #a9b7a0;font-weight:700}
.directory .link{color:#35553d;text-decoration:underline;text-underline-offset:4px}
.advanced{width:100%;margin-top:5px}
.pick{max-width:265px;overflow:hidden;white-space:nowrap}
.tags{margin-top:10px}
.heading{margin:12px 0 8px}
.amount,.note,.info,.empty{font-size:13px;font-weight:500;color:#526354;line-height:1.55}
.amount{margin-left:14px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.entry,.empty{display:flex;flex-direction:column;gap:10px;padding:18px;border:1px solid #c0c6b5;border-radius:18px;background:#fffdf6;min-width:0;overflow-wrap:anywhere}
.meta{justify-content:space-between;font-weight:700;font-size:13px;color:#36533e}
.meta>text:first-child{flex:1}
.badge{font-size:12px;background:#f0eee2;padding:4px 9px;border-radius:8px}
.title{font-size:19px;font-weight:800;line-height:1.35}
.facts{font-weight:600;font-size:14px}
.actions{margin-top:auto;padding-top:6px;gap:6px}
.actions button{padding:0 10px;font-size:13px;min-width:44px;border-color:#91a18f}
.actions .map{background:#ff793d;border-color:#263a29}
.actions .save{font-size:21px;border:none;margin-left:auto}
.empty{justify-content:center;align-items:center;gap:16px;margin:20px 0}
.page-results{position:relative}
.page-results.paged{min-height:calc(100vh - var(--top-bar,76px) - var(--bottom-bar,0px) - 20px)}
.results-anchor{position:absolute;top:calc(0px - var(--top-bar,76px) - var(--syz-safe-top,0px) - 12px);height:1px;width:1px;pointer-events:none}
.pager{justify-content:center;align-items:center;column-gap:30px;row-gap:10px;margin:24px 0 4px;color:#183527;font-size:14px;font-variant-numeric:tabular-nums}
.page-controls,.page-jump,.page-progress{display:flex;align-items:center;justify-content:center;flex-wrap:nowrap;white-space:nowrap;gap:8px}
.page-progress{min-width:72px;color:#59695e;gap:5px}
.page-current{font-size:17px;font-weight:800;color:#183527}
.directory .pager button,.page-input{min-height:44px;border:1px solid #91a18f;background:#fffdf6;border-radius:12px}
.page-input{height:44px;box-sizing:border-box;text-align:center;font-weight:700;font-size:16px;color:#183527}
.page-input:focus-within,.directory .pager button:focus-visible{outline:3px solid #357950;outline-offset:2px}
.directory .pager .jump-button{background:var(--lime);border-color:#253f2e;padding:0 18px}
.directory .pager button[disabled]{opacity:.5;cursor:default}
.page-feedback{width:100%;text-align:center;min-height:20px;line-height:20px;font-size:13px;color:#526354}
.page-feedback [role=alert],.directory .pager .page-retry{color:#993516}
.page-input.invalid,.directory .pager .page-retry{border-color:#b44e2b}
@media(max-width:650px){
 .pager{flex-direction:column;gap:12px;margin:18px 0 0}
 .page-controls{width:100%;gap:6px}
 .directory .page-controls button{padding:0 10px;min-width:44px}
 .page-progress{min-width:62px;gap:4px}
 .page-jump{gap:10px}
}
@media(max-width:370px){
 .page-controls{gap:4px}
 .directory .page-controls button{padding:0 6px;font-size:13px}
 .page-progress{min-width:52px;font-size:13px}
}
.empty{padding:34px 12px}
.note{margin-top:16px}
@media(max-width:1080px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:760px){
 .grid{grid-template-columns:minmax(0,1fr);gap:12px}
 .sport-head{margin:6px 0;font-size:16px}
 .directory .mobile{display:inline-flex}
 .sport-head .link{margin-left:auto}
 .strip{flex-wrap:nowrap;overflow-x:auto;max-width:100%;padding:3px 3px 6px;box-sizing:border-box;margin-bottom:2px}
 .directory .sport{min-height:46px}
 .filters{display:none}
 .filters.sheet,.shade{display:block;position:fixed;inset:0;z-index:1200;background:#11251966}
 .filters.sheet{top:auto;display:flex;flex-direction:column;background:#fffcf4;border-radius:22px 22px 0 0;max-height:82vh;padding:10px 14px calc(14px + env(safe-area-inset-bottom));z-index:1201}
 .sport-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;padding:10px 3px;overflow:auto}
 .groups{display:block;overflow:auto;min-height:0;border:0}
 .group{margin-bottom:10px}
 .group .label{width:100%;margin:5px 0}
 .sheet-foot{flex-wrap:nowrap;padding-top:10px;border-top:1px solid var(--line)}
 .sheet-foot .active{flex:1}
 .heading{margin:6px 0 10px;font-size:16px}
 .amount{display:block;margin:4px 0 0}
 .entry{padding:15px}
 .actions button{padding:0 9px}
 .actions .save{margin-left:0}
 .tags{gap:5px}
}
</style>
