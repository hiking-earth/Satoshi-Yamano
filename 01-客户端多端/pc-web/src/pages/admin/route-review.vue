<!-- 路线审查工作台。只在服务端验证会话及角色后加载队列，详情和草稿不持久化到客户端。 -->
<template>
  <view class="review">
    <view class="bar">
      <view class="brand"><image src="/static/icons/tubu-brand.png" class="logo"/>山野智途 <text>/</text> 路线审查</view>
      <view class="identity" v-if="me">{{admin?'管理员':'审查员'}} · {{me.reviewer}}</view>
      <button @click="back">返回个人中心</button>
    </view>
    <view v-if="!me" class="blank">
      <text>{{gate||'正在验证会话…'}}</text>
      <AppButton v-if="gate" @click="authorize">重新验证</AppButton>
    </view>
    <view v-else class="desk">
      <view class="row tabs">
        <button v-for="(label,k) in sections" :key="k" :class="{selected:section===k}" @click="switchTo(k)">{{label}}</button>
        <picker :range="batchOptions" @change="setBatch"><view class="pick">批次 · {{filter.batch||'全部'}} ⌄</view></picker>
      </view>
      <template v-if="section!=='logs'">
        <view class="stats">
          <button v-for="(label,k) in stats" :key="k" :class="{selected:filter.state===k}" @click="filter.state=filter.state===k?'':k;search()">
            <view class="stat-label"><text class="dot" :class="k"/>{{label}}</view>
            <text class="number">{{list?.stats[k]??'—'}}</text>
          </button>
        </view>
        <view class="row tools">
          <input class="search" v-model="filter.q" placeholder="搜索名称、别名、地区或 ID" aria-label="搜索审查资料" confirm-type="search" @input="typing" @confirm="search()"/>
          <picker v-for="k in frequent" :key="k" :range="labels(k)" @change="pick(k,$event)">
            <view class="pick">{{options[k][filter[k]]||fieldLabels[k]}} ⌄</view>
          </picker>
          <button @click="more=true">更多筛选</button>
          <button @click="reset">重置</button>
        </view>
        <view class="row chips" v-if="selectedKeys.length">
          <button v-for="k in selectedKeys" :key="k" @click="filter[k]='';search()">{{fieldLabels[k]}} · {{options[k]?.[filter[k]]||filter[k]}} ×</button>
        </view>
        <AppSheet v-model="more" title="筛选审查资料">
          <view class="sheet-body">
            <picker v-for="k in Object.keys(options)" :key="k" :range="labels(k)" @change="pick(k,$event)">
              <view class="pick">{{fieldLabels[k]}} · {{options[k][filter[k]]}} ⌄</view>
            </picker>
            <input v-model="filter.reviewer" placeholder="负责人编号后 8 位"/>
            <picker mode="date" @change="since"><view class="pick">更新自 {{filter.since||'选择日期'}} ⌄</view></picker>
          </view>
          <template #footer><button @click="reset">重置</button><button class="primary" @click="more=false;search()">查看结果</button></template>
        </AppSheet>
      </template>
      <view class="row summary">
        <text>{{section==='logs'?'操作记录':'审查队列'}} · {{count}} {{section==='logs'?'次':'条'}}</text>
        <text v-if="section!=='logs'" class="muted">当前项目共 {{list?.scopeTotal??0}} 条 · {{list?.examples??0}} 条示例只读，已排除</text>
        <button @click="load()">刷新</button>
      </view>
      <view v-if="problem && !d" class="error" role="alert">{{problem}}</view>
      <view v-if="busy && !count" class="blank">正在读取…</view>
      <view v-else-if="!count && !problem" class="blank">暂无匹配记录</view>
      <view v-else-if="section==='logs'" class="table">
        <view class="event" v-for="event in logs" :key="event.id">
          <view class="row"><b>{{actions[event.action]}} · {{parts[event.part]}}</b><text>{{event.created.slice(0,19)}} UTC · {{event.actor}} · v{{event.version}} {{event.seq?' · #'+event.seq:''}}</text><button @click="open(event.record)">{{event.record}} ›</button></view>
          <text>{{event.reason}}</text><text class="muted">{{diffText(event.diff)}}</text>
        </view>
      </view>
      <view v-else class="table">
        <view class="line columns"><text>名称 / 资料编号</text><text>项目 · 地区</text><text>核验提示</text><text>地图能力</text><text>任务 / 有效期</text><text>操作</text></view>
        <view v-for="item in list?.items" :key="item.id" class="line" :class="{active:item.id===selected}">
          <view><view class="name">{{item.name}}</view><text class="muted">{{item.batch}} · {{item.id.slice(-10)}}</text></view>
          <view>{{item.sportLabel}} · {{kinds[item.kind]}}<view class="muted">{{item.region||'地区待核实'}}</view></view>
          <view class="hint">{{warnings(item)||item.reasons[0]||'暂无阻断'}}</view>
          <view>{{track(item)}}</view>
          <view><text class="badge" :class="item.state">{{states[item.state]}}</text><view class="muted">{{item.expiresAt||'未设期限'}}</view></view>
          <button class="start" @click="open(item.id)">开始审查 ›</button>
        </view>
      </view>
      <view class="row paging">
        <button :disabled="page===1||busy" @click="page--;load()">上一页</button>{{page}} / {{Math.max(1,Math.ceil(count/limit))}}
        <button :disabled="page*limit>=count||busy" @click="page++;load()">下一页</button>
        <button @click="limit=limit===20?50:20;search()">每页 {{limit}} 条 ⌄</button>
      </view>
    </view>
    <view v-if="me && d" ref="panel" role="dialog" aria-modal="true" aria-label="审查详情" tabindex="-1" class="panel">
      <view class="review-header row">
        <button @click="close">‹ 队列</button>
        <view class="heading"><view class="name">{{d.current.name}}</view><text class="muted">{{d.current.id}} · {{d.current.batch}} · v{{d.version}}</text></view>
        <text class="badge" :class="d.state">{{states[d.state]}}</text>
        <button class="claim" @click="act('claim')">{{d.assignee?'负责人 '+d.assignee:'领取任务'}}</button>
      </view>
      <view class="workspace">
        <view class="left-col">
          <view class="row caps"><text v-for="c in capabilities(d.current)" :key="c">{{c}}</text></view>
          <view v-if="mapPoints.length" class="map-box"><MapStage ref="map" :markers="mapPoints" :selected-id="mapPoints[0].id"/></view>
          <view v-else class="no-map">缺少可靠坐标，暂不标点</view>
          <view class="muted">示意底图 · 仅用于比对，不能据此核验真实位置或导航</view>
          <view class="block">
            <view class="sub">来源与空间核对</view>
            <view v-for="s in d.sources" :key="s.recordId" class="source">
              <b>{{s.label}} · {{s.recordId}}</b><text>{{s.collectedAt?.slice(0,10)}}</text>
              <text selectable class="muted">{{s.url.split('?')[0]}}</text>
            </view>
            <view>原始点 · {{point(d.original.center)}}</view>
            <view>生效点 · {{point(d.current.center)}} · {{d.current.coordinateRole}}</view>
            <view v-if="geoHint" class="warning">{{geoHint}}</view>
            <view v-if="flags" class="warning">{{flags}}</view>
            <view>{{track(d.current)}} · {{d.current.segments.length}} 段</view>
            <view v-if="d.effective.geometry">{{d.effective.geometry.distanceMeasured}} km · 段间距 {{format(d.effective.geometry.gapKm)}} km</view>
            <view v-for="(seg,i) in d.current.segments" :key="i" class="muted">{{i+1}} · {{point(seg[0])}} → {{point(seg[seg.length-1])}} {{d.effective.geometry?.segmentDays?.[i]?'第 '+d.effective.geometry.segmentDays[i]+' 天':''}}</view>
          </view>
          <view class="block">
            <view class="sub">用户端卡片 · {{impact?'拟生效':'当前'}}</view>
            <b>{{shown?.name}} · {{shown?.sportLabel}}</b>
            <view>{{shown?.region}} {{shown?.distanceKm!=null?shown.distanceKm+' km':''}} {{shown?.durationHours?shown.durationHours+' h':''}}</view>
            <view class="row caps"><text v-for="c in capabilities(shown)" :key="c">{{c}}</text></view>
            <picker mode="date" @change="tryDay"><view class="pick">出发试算 · {{departure||'选择日期'}} ⌄</view></picker>
            <view class="warning" v-for="why in shown?.blocked" :key="why">{{why}}</view>
          </view>
        </view>
        <view class="right-col">
          <view class="row part-tabs">
            <button v-for="key in allowed" :key="key" :class="{selected:part===key}" @click="switchPart(key)">{{parts[key]}}{{d.drafts[key]?' •':''}}</button>
          </view>
          <view class="block">
            <view class="sub">{{parts[part]}} · 资料比对</view>
            <view class="matrix muted"><text>核验字段</text><text>原始值</text><text>生效值</text><text>拟修改值</text></view>
            <view v-for="key in compareKeys" :key="key" class="matrix">
              <text>{{labelsByField[key]||key}}</text><text>{{display(d.original,key,true)}}</text><text>{{display(d.current,key,false)}}</text>
              <text :class="{changed:proposal(key)!==display(d.current,key,false)}">{{proposal(key)}}</text>
            </view>
            <view class="muted">生效证据 · {{d.effective[part]?.url||'暂无'}} {{d.effective[part]?.checkedAt}} {{d.effective[part]?.method}}</view>
          </view>
          <view class="block">
            <view class="sub">提交{{parts[part]}}</view>
            <view class="form-grid">
              <label v-for="key in editKeys" :key="key">
                <text>{{labelsByField[key]||key}}</text>
                <picker v-if="pickers[key]" :range="pickers[key]" @change="chooseValue(key,$event)"><view class="pick">{{form[key]||'请选择'}} ⌄</view></picker>
                <input v-else v-model="form[key]" :placeholder="placeholders[key]||'请输入'" :aria-label="labelsByField[key]" :maxlength="1200"/>
              </label>
            </view>
            <view v-if="part==='geometry'" class="source">
              <button @click="upload">选择已授权轨迹</button>
              <text class="muted">GPX / KML / GeoJSON · 512 KiB 内，最多 5000 点、300 段。多日按段填写天次。</text>
              <textarea v-model="form.content" :maxlength="524288" placeholder="也可粘贴轨迹文件内容"/>
            </view>
            <view v-if="part==='review'" class="muted">列表项请用顿号分隔。季节填春、夏、秋、冬。通信可填良好、一般、较差、弱、无信号或差。请逐项复核，未知指标留空。</view>
          </view>
          <view class="block">
            <view class="sub">来源证据与意见</view>
            <view class="form-grid">
              <label v-for="key in proofKeys" :key="key"><text>{{labelsByField[key]}}</text><input v-model="form[key]" :maxlength="1500" :placeholder="placeholders[key]||'请输入'"/></label>
            </view>
            <view class="row chips omissions">
              <button v-for="item in omissions" :key="item" :class="{selected:split(missing).includes(item)}" @click="toggleMissing(item)">{{item}}</button>
            </view>
            <input v-model="missing" placeholder="退回缺项，多个用顿号分隔"/>
            <textarea v-model="reason" :maxlength="800" placeholder="审核意见，退回、驳回、暂停、恢复和撤销须填写理由"/>
            <button @click="act('submit')">提交复核</button>
          </view>
          <view class="block">
            <view class="sub">操作记录 · {{d.historyTotal}}</view>
            <view v-for="h in d.history" :key="h.id" class="event">
              <b>{{actions[h.action]}} · {{parts[h.part]}} {{h.seq?'#'+h.seq:''}}</b>
              <text>{{h.actor}} · {{h.created.slice(0,19)}} UTC · v{{h.version}}</text>
              <text>{{h.reason}}</text><text class="muted">{{diffText(h.diff)}}</text>
            </view>
          </view>
        </view>
      </view>
      <view v-if="problem || conflict" class="error" role="alert">{{problem}} {{conflict}}<button v-if="conflict" @click="open(selected)">放弃本地修改并重新读取</button></view>
      <view class="footer row">
        <button @click="extra=true">更多</button>
        <button @click="act('draft')">保存草稿</button>
        <button @click="act('return')">退回补充</button>
        <button class="primary" :disabled="saving" @click="act('approve')">{{approveLabel}}</button>
        <button @click="next">下一条 ›</button>
      </view>
    </view>
    <AppSheet v-if="d" v-model="extra" title="更多审查操作">
      <view class="sheet-body">
        <text>{{d.current.name}} · v{{d.version}}</text>
        <textarea v-model="reason" placeholder="填写操作理由"/>
        <button class="danger" @click="danger('reject')">驳回本次申请</button>
        <button v-if="admin" class="danger" @click="danger(d.state==='paused'?'resume':'pause')">{{d.state==='paused'?'恢复规划审核':'暂停规划'}}</button>
        <template v-if="admin"><button v-for="c in activeChanges" :key="c.seq" class="danger" @click="danger('undo',c.seq)">撤销 #{{c.seq}} · {{parts[c.kind]}}</button></template>
      </view>
    </AppSheet>
    <AppModal v-model="confirming" :title="confirmTitle" :danger="dangerous" confirm-text="确认操作" :confirm-loading="saving" @confirm="commit">
      <view v-if="d && impact" class="impact">
        <b>{{d.current.name}} · v{{d.version}}</b><view>{{d.current.id}} · {{d.current.batch}}</view>
        <view>{{actionHint}}</view><view>{{diffText(impact.diff)}}</view>
        <view v-if="impact.metrics.distanceMeasured">段内合计 {{impact.metrics.distanceMeasured}} km · 间隔 {{format(impact.metrics.gapKm)}} km</view>
        <view>{{capabilities(impact.after).join(' · ')}}</view>
        <text class="warning">{{impact.after.blocked.join('；')}}</text>
      </view>
    </AppModal>
  </view>
</template>
<script setup lang="ts">
import {ref,computed,watch,nextTick,onUnmounted} from 'vue'
import {onShow,onHide,onBackPress} from '@dcloudio/uni-app'
import * as api from '@/api/review'
import type {Part,Proof,Snapshot,ReviewDetail,ReviewItem,Log} from '@/api/review'
import MapStage from '@/components/map/MapStage.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppSheet from '@/components/ui/AppSheet.vue'
import AppModal from '@/components/ui/AppModal.vue'
import {captureFocus,focusFirst,installFocusTrap,restoreFocus} from '@/components/ui/popup-focus'
import {showConfirm,showToast} from '@/components/ui/feedback'
import {navigateSafe} from '@/services/nav'
import {session} from '@/store/session'

const me=ref<api.Identity>(),admin=computed(()=>me.value?.role==='admin')
const gate=ref(''),problem=ref(''),conflict=ref(''),busy=ref(false),saving=ref(false)
const sections={routes:'路线与行程',places:'地点资料',logs:'操作记录'}
const stats={pending:'待审',returned:'待补资料',expiring:'即将到期 · 7 天内',paused:'已暂停'}
const states:Record<string,string>={...stats,working:'审核中',submitted:'已提交',approved:'本项通过',rejected:'已驳回',expired:'到期复审'}
const actions:Record<string,string>={claim:'领取',draft:'保存草稿',return:'退回补充',submit:'提交复核',approve:'通过',reject:'驳回',pause:'暂停',resume:'恢复',undo:'撤销'}
const parts:Record<string,string>={basic:'基本资料',position:'坐标',geometry:'轨迹',review:'风险与规划',hold:'规划状态'}
const kinds:Record<string,string>={route:'路线',itinerary:'行程',peak:'山峰',crag:'岩场',diveSite:'潜点'}
const tracks:Record<string,string>={none:'无轨迹',gpsRecorded:'实测 GPS',mappedGeometry:'地图线形'}
const section=ref('routes'),page=ref(1),limit=ref(20),filter=ref<Record<string,string>>({})
const list=ref<api.Queue>(),logs=ref<Log[]>([]),count=ref(0),more=ref(false),extra=ref(false)
const frequent=['sport','state']
const fieldLabels:Record<string,string>={q:'关键词',sport:'运动项目',kind:'资料类型',state:'任务状态',coordinate:'坐标',track:'轨迹',planning:'规划资格',reviewer:'负责人',since:'更新自'}
const options=computed<Record<string,Record<string,string>>>(()=>({
  sport:{'':'全部项目',...list.value?.sports},state:{'':'全部状态',...states},
  kind:section.value==='routes'?{'':'全部路线',route:'路线',itinerary:'行程'}:{'':'全部地点',peak:'山峰',crag:'岩场',diveSite:'潜点'},
  coordinate:{'':'全部坐标',reference:'参考点',verified:'已核验',unavailable:'无坐标'},
  track:{'':'全部轨迹',...tracks},planning:{'':'全部资格',yes:'可规划',no:'不可规划'}
} as Record<string,Record<string,string>>))
function labels(k:string){return Object.values(options.value[k])}
function pick(k:string,e:any){filter.value[k]=Object.keys(options.value[k])[Number(e.detail.value)];search()}
function since(e:any){filter.value.since=e.detail.value;search()}
const selectedKeys=computed(()=>Object.keys(filter.value).filter(k=>k!=='batch' && !!filter.value[k]))
const batchOptions=computed(()=>['全部批次',...(list.value?.batches||[])])
function setBatch(e:any){filter.value.batch=Number(e.detail.value)?batchOptions.value[Number(e.detail.value)]:'';search()}
let seq=0,authNo=0,recordNo=0,delay:ReturnType<typeof setTimeout>
function reset(){filter.value={};search()}
function switchTo(k:string){section.value=k;filter.value={batch:filter.value.batch||''};search()}
function search(){page.value=1;void load()}
function typing(){++seq;clearTimeout(delay);delay=setTimeout(search,300)}
function fail(e:any){
  if(e.status===401 || e.status===403){
    lock()
    gate.value=e.status===401?'请先登录，或重新验证已过期的会话':'当前账号没有路线审查权限'
  }else problem.value=e.message||'网络异常，请重试'
}
function lock(){
  ++seq;++recordNo;++authNo;me.value=undefined;list.value=undefined;logs.value=[];count.value=0
  confirming.value=more.value=extra.value=false;closeNow()
}
async function authorize(){
  lock();gate.value=''
  const n=authNo
  try{
    const access=await api.permissions()
    if(n!==authNo)return
    me.value=access;await load()
  }catch(e){if(n===authNo){fail(e);if(!gate.value)gate.value='无法连接审查服务，请检查网络'}}
}
async function load(){
  if(!me.value)return
  clearTimeout(delay)
  const n=++seq
  busy.value=true;problem.value=''
  try{
    const common={page:page.value,limit:limit.value,batch:filter.value.batch||''}
    if(section.value==='logs'){
      const result=await api.history(common)
      if(n!==seq)return
      logs.value=result.items;count.value=result.total
    }else{
      const result=await api.queue({...filter.value,...common,section:section.value})
      if(n!==seq)return
      list.value=result;count.value=result.total
    }
    if(page.value>1 && !((page.value-1)*limit.value<count.value)){page.value--;void load()}
  }catch(e){if(n===seq)fail(e)}finally{if(n===seq)busy.value=false}
}

const d=ref<ReviewDetail>(),selected=ref(''),part=ref<Part>('basic'),panel=ref(),map=ref<InstanceType<typeof MapStage>>()
const form=ref<Record<string,string>>({}),reason=ref(''),missing=ref(''),departure=ref('')
const impact=ref<api.Impact>(),confirming=ref(false),request=ref<Proof>({}),clean=ref('')
const activeChanges=computed(()=>d.value?.changes.filter(x=>x.active)||[])
const allowed=computed<Part[]>(()=>d.value && ['route','itinerary'].includes(d.value.current.kind)?['basic','position','geometry',...(d.value.activity?['review' as Part]:[])]:['basic','position'])
const shown=computed(()=>impact.value?.after||d.value?.current)
const approveLabel=computed(()=>part.value==='review'?(admin.value?'批准风险核验':'提交风险审核'):'通过'+parts[part.value]+'核验')
const dangerous=computed(()=>['pause','undo','reject'].includes(request.value.action))
const confirmTitle=computed(()=>request.value.action==='approve'?approveLabel.value:actions[request.value.action]+' '+(request.value.changeId?'#'+request.value.changeId:''))
const actionHint=computed(()=>({reject:'仅驳回申请，不撤销已发布版本',pause:'阻止新增规划，收藏与已发布地图保留',resume:'重新按当前生效证据计算规划资格',undo:'仅撤销指定变更，重新计算生效版本',approve:'本项将立即更新到公开目录'} as Record<string,string>)[request.value.action])
const warningNames:Record<string,string>={missingCoordinates:'缺少坐标',missingDistance:'缺少里程',zeroDuration:'零时长',sharedCoordinates:'共享点位',checkRegion:'地区疑点',checkHemisphere:'半球疑点',checkAxis:'轴序疑点',reviewSource:'来源待核',broadRegion:'区域较宽',unnamed:'名称待核',zeroCoordinates:'零坐标'}
function warnings(item:ReviewItem){return item.warnings.map(x=>warningNames[x]||x).join(' · ')}
const flags=computed(()=>list.value?.items.find(x=>x.id===selected.value)?.warnings.map(x=>warningNames[x]||x).join(' · ')||d.value?.flags.map(x=>warningNames[x]||x).join(' · '))
function point(p:any){return p?p.lat+', '+p.lon:'无坐标'}
function track(s:Snapshot|ReviewItem){return s.trackKind==='none'?(s.mapEligible?'仅定位':'不可定位'):tracks[s.trackKind]}
function capabilities(s?:Snapshot){return s?[s.mapEligible?'可标点':'不可标点',s.trackKind==='none'?'无线形':'可展示线路',s.plannerEligible?'可规划':'不可规划']:[]}
const mapPoints=computed(()=>{
  const s=shown.value
  if(!s)return []
  const points=s.center?[{id:s.id,name:s.name,...s.center}]:[]
  const old=d.value?.original.center
  if(old && point(old)!==point(s.center))points.push({id:'original',name:'来源点',...old})
  return points
})
async function draw(){
  await nextTick()
  const s=shown.value
  const center=s?.center||s?.segments?.[0]?.[0]
  if(center && s)map.value?.focusRoute({...center,routeId:s.id,name:s.name,segments:s.segments,trackKind:s.trackKind})
}
const geoHint=computed(()=>{
  if(part.value!=='position')return ''
  const lat=Number(form.value.lat),lon=Number(form.value.lon),o=d.value?.original.center
  if(!form.value.lat||!form.value.lon)return '请对照来源核实半球、行政区和原坐标系'
  if(!Number.isFinite(lat+lon)||Math.abs(lat)>90||Math.abs(lon)>180||(!lat&&!lon))return '坐标越界或零坐标'
  if(!o)return '缺少来源点，须补充独立位置依据'
  const r=Math.PI/180
  const a=Math.sin((lat-o.lat)*r/2)**2+Math.cos(lat*r)*Math.cos(o.lat*r)*Math.sin((lon-o.lon)*r/2)**2
  return (lat*o.lat<0||lon*o.lon<0?'半球变更 · ':'')+'距来源点约 '+(12742*Math.asin(Math.min(1,Math.sqrt(a)))).toFixed(3)+' km，请记录区域与偏移依据'
})
const proofKeys=['url','checkedAt','expiresAt','method','license','authority','scope']
const labelsByField=computed<Record<string,string>>(()=>({...d.value?.fields,name:'名称',alias:'别名',region:'地区',lat:'纬度 WGS84',lon:'经度 WGS84',originalCrs:'原坐标系',role:'位置角色',locationBasis:'地区及偏移依据',trackKind:'线形类型',objectId:'地图对象 ID',version:'地图版本',expectedKm:'核对里程 km',segmentDays:'分段天次',format:'文件格式',activity:'适用运动',riskBasis:'风险依据',closedDates:'禁行日期',closed:'是否封闭',conflict:'来源冲突',contact:'应急机构',phone:'应急电话',url:'HTTPS 来源',method:'核验方式',checkedAt:'核验日期',expiresAt:'有效期至',license:'授权说明',authority:'依据机构',scope:'适用范围'}))
const placeholders:Record<string,string>={url:'https://',checkedAt:'YYYY-MM-DD',expiresAt:'YYYY-MM-DD',closedDates:'YYYY-MM-DD，多个用顿号分隔',segmentDays:'例如 1、1、2',activity:'须与运动类型一致',originalCrs:'例如 WGS84'}
const pickers:Record<string,string[]>={role:['路线中心','入口','山顶','岩场','潜点','行程参考点','山体参考点','山峰参考点'],trackKind:['gpsRecorded','mappedGeometry'],format:['gpx','kml','geojson','json'],closed:['是','否'],conflict:['是','否'],difficulty:['新手','进阶','挑战'],riskLevel:['低','中','高'],signal:['良好','一般','较差','弱','无信号','差']}
function chooseValue(key:string,e:any){form.value[key]=pickers[key][Number(e.detail.value)]}
const compareKeys=computed(()=>({basic:['name','alias','region'],position:['lat','lon','role','originalCrs'],geometry:['trackKind','objectId','version','segmentDays'],review:Object.keys(d.value?.fields||{})}[part.value]))
const editKeys=computed(()=>({basic:compareKeys.value,position:[...compareKeys.value,'locationBasis'],geometry:[...compareKeys.value,'format','expectedKm'],review:[...compareKeys.value.filter(k=>k!=='rescue'),'contact','phone','riskBasis','activity','closed','conflict','closedDates']}[part.value]))
function format(v:any):string{return v==null||v===''?'—':Array.isArray(v)?v.join('、'):typeof v==='object'?JSON.stringify(v):String(v)}
function diffText(diff:Log['diff']){return Object.entries(diff).map(([k,v])=>(labelsByField.value[k]||k)+' '+format(v[0])+' → '+format(v[1])).join(' · ')}
function display(s:Snapshot,key:string,raw:boolean){
  const evidence=raw?{}:d.value?.effective[part.value]||{}
  if(key==='lat'||key==='lon')return format(s.center?.[key])
  return format(evidence.fields?.[key]??evidence[key]??(s as any)[key]??s.planning[key])
}
function proposal(key:string){return key==='rescue'?format({name:form.value.contact,phone:form.value.phone}):format(form.value[key])}
function split(v:string){return (v||'').split(/[、,，\n]/).map(x=>x.trim()).filter(Boolean)}
const omissions=computed(()=>['来源依据','行政区','坐标依据',...(section.value==='routes'?['轨迹文件','风险依据','开放与限制']:['地点类型'])])
function toggleMissing(item:string){
  const values=new Set(split(missing.value))
  if(values.has(item))values.delete(item)
  else values.add(item)
  missing.value=Array.from(values).join('、')
}
const numeric=['lat','lon','distanceKm','ascentM','durationHours','objectId','version','expectedKm']
function proof(){
  const out:Proof={},fields:Proof={}
  for(const k of [...proofKeys,...editKeys.value]){
    const v=form.value[k]?.trim()
    if(!v||['lat','lon','contact','phone'].includes(k))continue
    if(numeric.includes(k)&&!Number.isFinite(Number(v)))throw new Error(labelsByField.value[k]+'须填写数字')
    const value=numeric.includes(k)?Number(v):['closed','conflict'].includes(k)?v==='是':
      ['bestSeasons','supplies','exits','riskPoints','gearNeeds','closedDates'].includes(k)?split(v):k==='segmentDays'?split(v).map(Number):v
    if(part.value==='review'&&k in (d.value?.fields||{}))fields[k]=value
    else out[k]=value
  }
  if(part.value==='geometry')out.content=form.value.content||''
  if(part.value==='position'){
    out.center={}
    for(const k of ['lat','lon'])if(form.value[k]?.trim())out.center[k]=Number(form.value[k])
  }
  if(part.value==='review'){
    fields.rescue={name:form.value.contact||'',phone:form.value.phone||''}
    out.fields=fields;out.center=d.value?.current.center
  }
  return out
}
function signature(){return JSON.stringify([form.value,reason.value,missing.value])}
const dirty=computed(()=>!!d.value && clean.value!==signature())
function fill(){
  const info=d.value
  if(!info)return
  const s=info.current
  const v=info.drafts[part.value]||info.effective[part.value]||{}
  const fields=v.fields||{}
  const initial:Proof={name:s.name,region:s.region,alias:s.alias,role:s.coordinateRole,activity:info.activity,
    trackKind:'gpsRecorded',format:'gpx',...v,...fields,contact:fields.rescue?.name,phone:fields.rescue?.phone,
    lat:(v.center||s.center)?.lat,lon:(v.center||s.center)?.lon}
  form.value=Object.fromEntries([...editKeys.value,...proofKeys,'content'].map(k=>{
    const x=initial[k]
    return [k,x==null?'':typeof x==='boolean'?(x?'是':'否'):format(x)==='—'?'':format(x)]
  }))
  reason.value=missing.value=problem.value=conflict.value=''
  impact.value=undefined
  clean.value=signature()
}
async function allowLeave(){
  return !dirty.value||await showConfirm({title:'有未保存的内容',msg:'离开会丢弃本次修改，是否继续？',confirmButtonText:'丢弃修改'})
}
let saved:unknown,release:(()=>void)|undefined,nextId=''
async function open(id:string){
  const n=++recordNo
  const first=!d.value
  if(first)saved=captureFocus()
  problem.value=''
  try{
    const result=await api.detail(id)
    if(n!==recordNo||!me.value)return
    departure.value=''
    d.value=result;selected.value=id;part.value='basic'
    nextId=list.value?.items[(list.value?.items.findIndex(i=>i.id===id)??-1)+1]?.id||''
    fill()
    await nextTick()
    if(first){
      focusFirst(panel.value)
      release=installFocusTrap(panel.value?.$el||panel.value,()=>void close())
    }
    await draw()
  }catch(e){if(n===recordNo)fail(e)}
}
async function tryDay(e:any){
  if(!d.value)return
  const n=++recordNo
  departure.value=e.detail.value
  try{
    const result=await api.detail(selected.value,departure.value)
    if(n!==recordNo||!d.value)return
    if(result.version!==d.value.version){conflict.value='当前版本已变化，请重新读取';return}
    d.value.current=result.current;impact.value=undefined;await draw()
  }catch(err){fail(err)}
}
async function switchPart(key:Part){
  if(part.value===key || saving.value || !(await allowLeave()))return
  part.value=key;fill();await draw()
}
function closeNow(){
  ++recordNo;release?.();release=undefined;d.value=undefined
  request.value={};form.value={};impact.value=undefined
  reason.value=missing.value=conflict.value=problem.value=''
  restoreFocus(saved);saved=undefined
}
async function close(){
  if(!saving.value&&!confirming.value&&!extra.value&&await allowLeave())closeNow()
}
async function next(){
  if(saving.value||!(await allowLeave()))return
  if(nextId && nextId!==selected.value){await open(nextId);return}
  if(section.value!=='logs'&&page.value*limit.value<count.value){
    page.value++;await load()
    if(list.value?.items.length){await open(list.value.items[0].id);return}
  }
  closeNow();showToast('当前队列已到末尾','success')
}
function danger(action:string,seq?:number){extra.value=false;void act(action,seq)}
async function act(action:string,changeId?:number){
  if(!d.value||saving.value||conflict.value)return
  if(action==='approve'&&part.value==='review'&&!admin.value)action='submit'
  if(action==='claim'&&dirty.value&&!(await allowLeave()))return
  const n=recordNo
  saving.value=true;problem.value=''
  try{
    const body={action,changeId,part:part.value,reason:reason.value,missing:split(missing.value),
      requestId:Date.now().toString(36)+'-'+Math.random().toString(36).slice(2),
      proof:['claim','pause','resume','reject','undo'].includes(action)?{}:proof(),
      expectedVersion:d.value.version,batch:d.value.current.batch,departure:departure.value}
    request.value=body
    if(['approve','pause','resume','undo','reject'].includes(action)){
      const result=await api.preview(selected.value,body)
      if(n!==recordNo)return
      impact.value=result;request.value.previewId=result.previewId
      confirming.value=true
      await draw()
    }else await persist()
  }catch(e){await handleError(e)}finally{saving.value=false}
}
async function handleError(e:any){
  if(e.status===409 && me.value && d.value){
    try{
      const latest=await api.detail(selected.value)
      if(!d.value)return
      const changed=latest.history.filter(h=>h.version>d.value!.version).map(h=>actions[h.action]+' '+diffText(h.diff))
      conflict.value='最新版本 v'+latest.version+' · '+changed.join(' / ')
    }catch(err){fail(err)}
  }
  fail(e)
}
async function persist(){
  const n=recordNo,id=selected.value
  const action=request.value.action
  await api.write(id,request.value)
  if(n!==recordNo||!me.value)return
  confirming.value=false
  const latest=await api.detail(id,departure.value)
  if(n!==recordNo||!me.value)return
  d.value=latest;fill();await draw();await load()
  showToast(actions[action]+'成功','success')
}
async function commit(){
  if(saving.value||!me.value)return
  saving.value=true
  try{await persist()}catch(e){confirming.value=false;await handleError(e)}finally{saving.value=false}
}
watch(confirming,v=>{if(!v){impact.value=undefined;void draw()}})
function upload(){
  const apply=(name:string,content:string)=>{
    const ext=name.split('.').pop()?.toLowerCase()
    if(!ext||!pickers.format.includes(ext)){problem.value='文件格式不支持';return}
    form.value.format=ext;form.value.content=content;problem.value=''
  }
  // #ifdef H5
  const input=document.createElement('input')
  input.type='file';input.accept='.gpx,.kml,.json,.geojson'
  input.onchange=async()=>{
    const file=input.files?.[0]
    if(!file)return
    if(file.size>524288){problem.value='轨迹超过 512 KiB';return}
    try{apply(file.name,await file.text())}catch{problem.value='文件读取失败'}
  }
  input.click()
  // #endif
  // #ifdef MP-WEIXIN
  uni.chooseMessageFile({count:1,type:'file',success:r=>{
    const file=r.tempFiles[0]
    if(file.size>524288){problem.value='轨迹超过 512 KiB';return}
    uni.getFileSystemManager().readFile({filePath:file.path,encoding:'utf8',success:r=>apply(file.name,String(r.data)),fail:()=>{problem.value='文件读取失败'}})
  }})
  // #endif
  // #ifdef APP-PLUS
  problem.value='请在下方粘贴已授权文件的 UTF-8 文本'
  // #endif
}
async function back(){if(await allowLeave())navigateSafe('/pages/account/account')}
function unload(e:BeforeUnloadEvent){if(dirty.value){e.preventDefault();e.returnValue=''}}
onBackPress(()=>{if(d.value){void close();return true}return false})
watch(()=>session.token,()=>{lock();gate.value='请重新验证会话'})
onShow(()=>{if(!me.value)void authorize()})
onHide(()=>{if(!dirty.value)lock()})
// #ifdef H5
window.addEventListener('beforeunload',unload)
// #endif
onUnmounted(()=>{
  clearTimeout(delay);release?.();++recordNo;++authNo;++seq
  // #ifdef H5
  window.removeEventListener('beforeunload',unload)
  // #endif
})
</script>
<style scoped>
.review{min-height:100vh;background:#f6f3e9;color:#193629;font-size:14px;line-height:1.55;--lime:#b8f36b;--paper:#fffef8;--border:#d9dccf;--muted:#5a6e61}
.review view,.review button,.review input,.review textarea{box-sizing:border-box}
.review button,.review input,.review textarea,.pick{margin:0;display:flex;align-items:center;justify-content:center;min-height:40px;border:1px solid #b9c3b6;background:var(--paper);color:inherit;font-size:14px;border-radius:10px;line-height:1.4;padding:8px 13px}
.review button,.pick{cursor:pointer;font-weight:650}
.review button:after{border:none}
.review button:hover,.pick:hover{border-color:#2a513c}
.review button:focus-visible,.review input:focus-within,.review textarea:focus-within{outline:3px solid #497751;outline-offset:1px}
.review button[disabled]{opacity:.45}
.review .primary,.review .selected{background:var(--lime);border-color:#27482f;color:#173322}
.row,.bar,.brand{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.bar{position:sticky;top:0;z-index:8;background:var(--paper);padding:calc(13px + env(safe-area-inset-top)) 4vw 13px;border-bottom:1px solid var(--border)}
.brand,.heading{flex:1;min-width:0}
.brand{font-size:18px;font-weight:800}
.brand text{color:#9ba99d;font-weight:400}
.logo{width:34px;height:34px}
.identity,.muted,.stat-label,.summary,.source{color:var(--muted);font-size:13px}
.desk{width:92%;max-width:1500px;margin:22px auto;padding-bottom:80px}
.tabs picker,.summary button{margin-left:auto}
.tabs button{font-size:15px;padding:10px 20px}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:18px 0}
.review .stats button{display:flex;flex-direction:column;align-items:flex-start;border:1px solid var(--border);padding:16px 20px;gap:6px;border-radius:15px}
.review .stats button.selected{border-color:#426238}
.number{font-size:30px;line-height:1.2;font-weight:800;font-variant-numeric:tabular-nums}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:8px;background:#ffa044}
.dot.returned{background:#cf8b29}.dot.expiring{background:#4e7d6a}.dot.paused{background:#ad4738}
.tools .search{flex:1;min-width:190px;justify-content:flex-start}
.tools picker .pick{min-width:132px}
.chips{margin-top:10px}
.omissions{flex-wrap:wrap}
.omissions button.selected{background:#244c36;color:white}
.chips button{font-size:12px;background:#e6eedb;min-height:32px}
.summary{padding:14px 0 10px}
.summary text:first-child{font-size:17px;font-weight:800;color:#193629}
.table,.block,.sheet-body{background:var(--paper);border-radius:14px;overflow:hidden}
.table,.block{border:1px solid var(--border)}
.line{display:grid;grid-template-columns:1.7fr 1fr 1.3fr .7fr .75fr 112px;align-items:center;gap:16px;padding:14px 18px;border-bottom:1px solid var(--border);overflow-wrap:anywhere}
.line:hover,.line.active{background:#f0f6e5}
.line:last-child{border:none}
.columns{background:#e5ebdf;font-size:13px;font-weight:700}
.name{font-size:16px;font-weight:750;overflow-wrap:anywhere}
.hint{font-size:13px;color:#80501d}
.badge{display:inline-flex;align-items:center;background:#ffebd0;color:#83430b;border-radius:7px;padding:3px 9px;font-size:13px;font-weight:650}
.badge.approved{background:#e2f3d4;color:#234633}
.badge.paused,.badge.rejected,.error{background:#fff0e8;color:#982d20}
.review .danger{border-color:#b65e51;color:#982d20}
.line .start{background:#f1f7e8;color:#24482d}
.paging,.blank{justify-content:center;margin:26px 0}
.blank{display:flex;flex-direction:column;align-items:center;gap:16px;padding:70px 12px}
.panel{position:fixed;inset:0;z-index:50;background:#f5f2e8;display:flex;flex-direction:column;outline:none}
.review-header,.footer{flex:none;background:var(--paper);padding:12px 3%;border-bottom:1px solid var(--border)}
.review-header{padding-top:calc(10px + env(safe-area-inset-top))}
.footer{justify-content:flex-end;border-top:1px solid var(--border);padding-bottom:calc(12px + env(safe-area-inset-bottom))}
.footer button:first-child{margin-right:auto}
.workspace{flex:1;min-height:0;display:grid;grid-template-columns:minmax(0,4fr) minmax(0,6fr);gap:18px;padding:16px 3%;overflow:auto;overscroll-behavior:contain}
.left-col,.right-col{min-width:0;display:flex;flex-direction:column;gap:12px}
.block,.sheet-body,.event,.source{display:flex;flex-direction:column;gap:9px;overflow-wrap:anywhere}
.block,.sheet-body{padding:16px;flex-shrink:0}
.map-box{height:282px;flex:none}
.caps text{background:#dfebd8;color:#224530;border-radius:7px;padding:6px 10px;font-weight:700;font-size:13px}
.no-map{background:#e5e9de;padding:32px;text-align:center;border-radius:12px}
.sub{font-size:16px;font-weight:800}
.part-tabs button{flex:1;white-space:nowrap}
.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.form-grid label{display:flex;flex-direction:column;gap:5px;font-weight:650;font-size:13px;min-width:0}
.review input,.review textarea{width:100%;background:white;font-weight:400}
.review textarea{height:76px;display:block}
.matrix{display:grid;grid-template-columns:1fr repeat(3,minmax(0,1.5fr));gap:8px;border-bottom:1px solid var(--border);padding-bottom:7px;font-size:13px}
.changed{background:#e0f6c7;font-weight:650}
.event{padding:12px 16px;border-bottom:1px solid var(--border);font-size:13px}
.impact{max-height:54vh;overflow:auto;overflow-wrap:anywhere;line-height:1.8}
.warning{font-size:13px;color:#8a4d17;overflow-wrap:anywhere}
.error{padding:10px 3%;max-height:20vh;overflow:auto;overflow-wrap:anywhere}
@media(min-width:901px){
 .workspace{overflow:hidden}
 .left-col,.right-col{overflow:auto;overscroll-behavior:contain;padding:2px 6px 32px}
}
@media(max-width:900px){
 .desk{margin:12px auto}
 .review button,.pick,.review input{min-height:44px;font-size:13px;padding:8px 10px}
 .bar{gap:7px;padding:calc(9px + env(safe-area-inset-top)) 4% 9px}
 .brand{font-size:15px;gap:6px}.logo{width:27px;height:27px}
 .identity{order:3;width:100%;font-size:12px}
 .stats{grid-template-columns:1fr 1fr;gap:8px;margin:10px 0}
 .review .stats button{padding:10px 12px;gap:2px}
 .number{font-size:23px}
 .tools .search{min-width:100%}
 .row{gap:6px}
 .tools picker .pick{min-width:auto}
 .summary .muted{order:3;width:100%}
 .line{grid-template-columns:1fr 1fr;gap:8px;padding:14px;font-size:13px}
 .line>view:first-child,.line .hint{grid-column:1/-1}
 .line .start{grid-column:2}
 .columns{display:none}
 .workspace{display:block;padding:12px}
 .right-col{margin-top:12px}
 .part-tabs{position:sticky;top:0;background:#f5f2e8;z-index:3;padding:4px 0}
 .part-tabs button,.footer button{font-size:12px;padding:6px;min-width:44px}
 .form-grid{grid-template-columns:1fr}
 .review-header .heading{order:-1;flex-basis:100%}
 .review-header .name{font-size:14px}
 .footer{gap:5px;padding:8px 8px calc(8px + env(safe-area-inset-bottom))}
 .footer button{flex:auto}
 .matrix{font-size:12px;gap:4px}
 .block{padding:12px}
}
</style>
