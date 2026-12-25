<!-- 局部路线与海拔联动。只绘制档案节点，不使用路线中心构造缺失轨迹。 -->
<template>
  <view class="profile-panel">
    <view class="profile-meta">
      <text v-if="profile.length">最低 {{ low }} m · 最高 {{ high }} m</text>
      <text v-if="climb">最大分段爬升 {{ climb }}</text>
    </view>
    <view class="plots">
      <view v-if="points.length > 1" class="plot map">
        <canvas :id="mapId" :canvas-id="mapId" class="plot-canvas" :width="width" :height="height" aria-label="按路线节点绘制的局部轨迹，绿色起点，橙色终点" />
        <text class="legend">起点 ● 终点 ◆ · 北向上</text>
      </view>
      <text v-else class="muted">暂无轨迹节点</text>
      <view v-if="profile.length > 1" class="plot elevation" role="slider" tabindex="0" aria-label="海拔节点" :aria-valuenow="index" :aria-valuemax="profile.length-1" @keydown.left.prevent="pick(index-1)" @keydown.right.prevent="pick(index+1)">
        <canvas :id="elevId" :canvas-id="elevId" class="plot-canvas" :width="width" :height="height" @touchstart="inspect" @touchmove="inspect" @tap="inspect" />
        <text class="legend">{{ profile[index]?.km }} km · {{ profile[index]?.elev }} m</text>
      </view>
      <text v-else class="muted">海拔节点不足</text>
    </view>
    <text class="tiny muted">{{ route.source?.label }} · {{ route.updatedAt }} 更新。沿海拔图移动查看节点，轨迹位置按里程比例估算。示意图不可用于导航。</text>
  </view>
</template>
<script setup lang="ts">
import { computed, getCurrentInstance, onMounted, onUnmounted, ref, nextTick } from 'vue';
import type { Route } from '@/types';
import { motionOff } from '@/services/motion';
const props = defineProps<{ route: Route }>();
const instance = getCurrentInstance();
const mapId = 'trail-' + Math.random().toString(36).slice(2);
const elevId = mapId + '-e';
const width = ref(300), height = 184, index = ref(0);
const profile = computed(() => {
  const values = props.route.elevationProfile || [];
  return values.every((p,i) => Number.isFinite(p?.km) && Number.isFinite(p?.elev) &&
    p.km >= 0 && (!i || p.km > values[i-1].km)) ? values : [];
});
const low = computed(() => Math.min(...profile.value.map(n => n.elev)));
const high = computed(() => Math.max(...profile.value.map(n => n.elev)));
const climb = computed(() => {
  let gain = 0, label = '';
  profile.value.slice(1).forEach((p,i) => {
    const prev = profile.value[i];
    if (p.elev - prev.elev > gain) {
      gain = p.elev - prev.elev;
      label = prev.km + '–' + p.km + ' km · +' + gain + ' m';
    }
  });
  return label;
});
type Node = {x:number; y:number; t:number};
const points = computed(() => {
  const data = (props.route.track || []).filter(n => Number.isFinite(n.lat) && Number.isFinite(n.lon));
  if (data.length < 2) return [];
  // 短线使用等距局部投影，经差展开后跨日界线也能保持连续。
  let x = 0, total = 0;
  const nodes: Node[] = [];
  const ratio = Math.cos(data[0].lat * Math.PI / 180);
  data.forEach((n,i) => {
    if (i) {
      const dx = ((n.lon - data[i-1].lon + 540) % 360 - 180) * ratio;
      x += dx;
      total += Math.hypot(dx,n.lat-data[i-1].lat);
    }
    nodes.push({x,y:-n.lat,t:total});
  });
  if (!total) return [];
  const xs=nodes.map(n=>n.x), ys=nodes.map(n=>n.y);
  const minX=Math.min(...xs), minY=Math.min(...ys);
  const w=Math.max(...xs)-minX, h=Math.max(...ys)-minY;
  const k=Math.min((width.value-44)/w,(height-44)/h);
  return nodes.map(n=>({x:(n.x-minX-w/2)*k+width.value/2,y:(n.y-minY-h/2)*k+height/2,t:n.t/total}));
});
const curve = computed(() => profile.value.map(p => {
  const t=p.km/(profile.value[profile.value.length-1].km || 1);
  return {t,x:18+t*(width.value-36),y:height-20-(p.elev-low.value)/Math.max(1,high.value-low.value)*(height-44)};
}));
let timer: ReturnType<typeof setTimeout> | undefined;
let disposed=false;
function draw(id:string, nodes:Node[], progress:number, area:boolean) {
  if (nodes.length<2) return;
  const ctx=uni.createCanvasContext(id,instance?.proxy);
  const at=(t:number) => {
    const i=nodes.findIndex(n=>n.t>=t);
    if (i<1) return i===0 ? nodes[0] : nodes[nodes.length-1];
    const a=nodes[i-1], b=nodes[i], f=(t-a.t)/(b.t-a.t || 1);
    return {x:a.x+f*(b.x-a.x),y:a.y+f*(b.y-a.y)};
  };
  const dot=(p:{x:number;y:number}, color:string, size:number) => {
    ctx.beginPath();ctx.arc(p.x,p.y,size,0,Math.PI*2);ctx.setFillStyle(color);ctx.fill();
    ctx.setStrokeStyle('#FFFDF7');ctx.setLineWidth(2);ctx.stroke();
  };
  const start=nodes[0], end=at(progress);
  ctx.clearRect(0,0,width.value,height);
  ctx.beginPath();ctx.moveTo(start.x,start.y);
  for (const n of nodes) if(n.t<=progress) ctx.lineTo(n.x,n.y);
  ctx.lineTo(end.x,end.y);
  ctx.setLineWidth(area ? 3 : 4);ctx.setStrokeStyle('#196540');ctx.setLineJoin('round');ctx.stroke();
  if(area) {
    ctx.lineTo(end.x,height);ctx.lineTo(start.x,height);ctx.closePath();ctx.setFillStyle('rgba(97,183,96,.24)');ctx.fill();
    nodes.forEach((n,i)=>{if(n.t<=progress) dot(n,profile.value[i].elev===high.value?'#D25A25':'#37755B',5);});
  } else {
    dot(start,'#268951',7);
    if(progress===1) { ctx.setFillStyle('#FF6B3A'); ctx.beginPath();ctx.moveTo(end.x,end.y-8);ctx.lineTo(end.x+8,end.y);ctx.lineTo(end.x,end.y+8);ctx.lineTo(end.x-8,end.y);ctx.closePath();ctx.fill(); }
  }
  if(progress<1) dot(end,'#FF6B3A',6);
  else if(curve.value.length>1) {
    const cursor=at(curve.value[index.value].t);
    dot(cursor,'#14261C',9);dot(cursor,'#C6F36B',5);
  }
  ctx.draw();
}
function paint(t=1) { draw(mapId,points.value,t,false);draw(elevId,curve.value,t,true); }
function pick(i:number) {
  clearTimeout(timer);
  index.value=Math.max(0,Math.min(curve.value.length-1,i));
  paint();
}
function inspect(event:any) {
  let x=event.touches?.[0]?.x ?? event.detail?.x ?? event.offsetX;
  // H5 的 uni-canvas 包含覆盖层，按外层边界换算，避免依赖内部事件目标。
  // #ifdef H5
  if (event.type==='mousemove') x=event.clientX-event.currentTarget.getBoundingClientRect().left;
  // #endif
  if (!Number.isFinite(x)) return;
  const i=curve.value.reduce((best,n,i)=>Math.abs(n.x-x)<Math.abs(curve.value[best].x-x)?i:best,0);
  if (i!==index.value) pick(i);
}
function measure(animate=false) {
  uni.createSelectorQuery().in(instance?.proxy).select('.plot').boundingClientRect(async data=>{
    const rect=Array.isArray(data)?data[0]:data;
    if(!rect?.width || disposed) return;
    width.value=Math.round(rect.width);
    await nextTick();
    clearTimeout(timer);
    const start=Date.now();
    const tick=()=>{
      if(disposed)return;
      const t=animate && !motionOff()? Math.min(1,(Date.now()-start)/800):1;
      paint(t);
      if(t<1) timer=setTimeout(tick,24);
    };
    tick();
  }).exec();
}
const resize=()=>measure();
// #ifdef H5
let hoverCanvas: HTMLElement | null = null;
// #endif
onMounted(()=>{
  index.value=Math.max(0,profile.value.findIndex(p=>p.elev===high.value));
  measure(true);
  uni.onWindowResize(resize);
  // #ifdef H5
  // uni-app 转发的鼠标事件会丢失原生 DOM 坐标，直接监听画布宿主。
  hoverCanvas=document.getElementById(elevId);
  hoverCanvas?.addEventListener('mousemove',inspect);
  // #endif
});
onUnmounted(()=>{
  disposed=true;
  clearTimeout(timer);
  uni.offWindowResize(resize);
  // #ifdef H5
  hoverCanvas?.removeEventListener('mousemove',inspect);
  // #endif
});
</script>
<style scoped>
.profile-meta,.plots { display:flex; flex-wrap:wrap; gap:12px; margin-bottom:12px; font-size:13px; justify-content:space-between; }
.plot { flex:1 1 300px; min-width:0; border-radius:16px; overflow:hidden; background:#F1F6E8; }
.map { background:repeating-radial-gradient(ellipse at 8% 25%,#E1EDD6 0,#E1EDD6 15px,#CDDEC1 16px,#E1EDD6 17px); }
.plot-canvas { width:100%; height:184px; display:block; }
.elevation { cursor:crosshair; touch-action:pan-y; }
.legend { display:block; text-align:center; padding:8px; font-variant-numeric:tabular-nums; font-weight:650; }
</style>
