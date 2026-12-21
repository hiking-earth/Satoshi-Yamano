<!-- 探索地球（ExploreGlobe.vue）
  职责：沿用旧版“徒步地球”的 3D 地球核心交互（拖拽旋转、双指缩放、路线锚点拾取）；
  采用 NASA Blue Marble 纹理的逆正交投影 Canvas 渲染，H5 / App / 微信小程序多端可用（小程序自动降采样）。
  说明：展示为示意地球，不是导航地图；航线与锚点仅用于路线选择。
-->
<template>
 <view class="globe-shell">
  <!-- #ifdef H5 -->
  <!-- H5 纹理层用原生 canvas 容器：uni-canvas 在 Retina(DPR=2) 会把 backing 放大 2 倍，
       putImageData 却按 1x 写入，只填满左上 1/4，导致地球缩小并与锚点错位；原生 canvas 直接按 resolution 写入。 -->
  <view :id="textureId" class="earth-photo" :style="photoStyle" aria-hidden="true"></view>
  <!-- #endif -->
  <!-- #ifndef H5 -->
  <canvas :id="textureId" :canvas-id="textureId" class="earth-photo" :width="photoCanvasSize" :height="photoCanvasSize" :style="photoStyle" />
  <!-- #endif -->
  <canvas :id="id" :canvas-id="id" class="globe-canvas" :width="canvasWidth" :height="height" :style="{height:height+'px'}" @touchstart="start" @touchmove.stop.prevent="move" @touchend="end" @touchcancel="cancel" @longpress="reset" />
  <view v-if="renderNotice" class="globe-render-notice" role="status"><text>{{ renderNotice }}</text><button @click="retryRender">重试</button></view>
  <text class="globe-credit">NASA Earth Observatory Blue Marble（2004年6月历史合成，非实时）</text>
 </view>
</template>
<script setup lang="ts">
import {getCurrentInstance,onMounted,onUnmounted,nextTick,watch,ref} from 'vue';
import {renderEarth} from './earth-texture-renderer';
import {projectGlobe,prioritizeSelectedGlobeRoute,rotateGlobe} from './globe-projection';
import {globePoint,globeTouchDistance,hitGlobePin} from './globe-input';
import {HE_PALETTE} from '@/theme/palette';
import {globeZoomSignal,globeZoomFactor} from '@/services/globe-control';
// 路线锚点数据：center=[经度,纬度]；risk 仅用于标记颜色（低=强调绿、中=路标黄、高=危险红）。
const props=defineProps<{routes:{id:string;center:[number,number];risk?:string}[];selectedId?:string;pageScrollTop?:number;maxDiameter?:number}>();
const emit=defineEmits<{(e:'select',id:string):void}>();
const id='earth-'+Math.random().toString(36).slice(2,9),instance=getCurrentInstance();
// Match the 1024px source texture on capable desktop/tablet screens while
// keeping smaller and low-power devices on bounded raster sizes. Interaction
// frames still use the lower previewResolution below.
const windowInfo=uni.getWindowInfo();let lowPowerDevice=false;
// #ifdef H5
const navigatorInfo=typeof navigator!=='undefined'?navigator as Navigator&{deviceMemory?:number}:undefined;
lowPowerDevice=Boolean(navigatorInfo&&((navigatorInfo.deviceMemory||8)<=4||(navigatorInfo.hardwareConcurrency||8)<=4));
// #endif
const narrowViewport=windowInfo.windowWidth<600;
let resolution=narrowViewport?(lowPowerDevice?512:640):(lowPowerDevice?768:1024);
// Mini Program canvasPutImageData serializes the full RGBA buffer across the
// simulator/native bridge. A 256px raster keeps the initial transfer to 256 KiB
// (about 56% less than the previous 384px payload); H5 and desktop retain their
// higher-resolution adaptive path.
// #ifdef MP-WEIXIN
resolution=Math.min(resolution,256);
// #endif
const preferredResolution=resolution,renderNotice=ref('');
const previewResolution=windowInfo.windowWidth<600?160:224;
const textureId=id+'-photo',photoCanvasSize=ref(resolution),canvasWidth=ref(400),photoStyle=ref<Record<string,string>>({width:resolution+'px',height:resolution+'px',left:'0px',top:'0px'});
const height=ref(400);let width=400,lon=105,lat=28,zoom=1,disposed=false,queued=false,interacting=false,textureGeneration=0;
let wheelPreviewTimer:ReturnType<typeof setTimeout>|undefined;
let touch:{x:number;y:number}|null=null,origin:{x:number;y:number}|null=null,moved=false,pinch=0;
let hits:{id:string;x:number;y:number}[]=[];
let canvasBounds={left:0,top:0};
function point(e:any,ending=false){
 // #ifdef H5
 const rect=nativeCanvas?.getBoundingClientRect();if(rect)canvasBounds={left:rect.left,top:rect.top};
 // #endif
 return globePoint(e,{...canvasBounds,scrollTop:props.pageScrollTop||0},ending);
}
function distance(e:any){return globeTouchDistance(e);}
function start(e:any){if(wheelPreviewTimer)clearTimeout(wheelPreviewTimer);wheelPreviewTimer=undefined;touch=point(e);origin=touch;moved=false;pinch=distance(e);interacting=true;schedule();}
function move(e:any){if(!touch)return;const p=point(e),d=distance(e);if(!p)return;if(d&&pinch){zoom=Math.max(.8,Math.min(3,zoom*d/pinch));moved=true;}else{const v=rotateGlobe(lon,lat,p.x-touch.x,p.y-touch.y,Math.min(width,height.value)/2);lon=v.lon;lat=v.lat;if(origin&&Math.hypot(p.x-origin.x,p.y-origin.y)>5)moved=true;}touch=p;pinch=d;schedule();}
function mouseStart(e:any){start(e);}
function mouseMove(e:any){if(e.buttons===1)move(e);}
function cancel(){touch=null;origin=null;pinch=0;interacting=false;schedule();}
function end(e:any){if(!moved&&touch){const p=point(e,true),hit=p&&hitGlobePin(hits,p);if(hit)emit('select',hit.id);}cancel();}
function wheel(e:any){e.preventDefault?.();zoom=Math.max(.8,Math.min(3,zoom*(e.deltaY>0?.92:1.08)));interacting=true;if(wheelPreviewTimer)clearTimeout(wheelPreviewTimer);wheelPreviewTimer=setTimeout(()=>{wheelPreviewTimer=undefined;interacting=false;schedule();},120);schedule();}
function zoomBy(f:number){zoom=Math.max(.8,Math.min(3,zoom*f));schedule();}
function reset(){lon=105;lat=28;zoom=1;schedule();}
// 顶栏按钮发请求，这里消费；factor=0 为复位信号（ux I04），复用已有 reset()，其余维持乘法缩放。
watch(globeZoomSignal, () => { if (globeZoomFactor.value === 0) reset(); else zoomBy(globeZoomFactor.value); });
function retryRender(){resolution=preferredResolution;renderNotice.value='';schedule();}
function schedule(){if(queued||disposed)return;queued=true;setTimeout(()=>{queued=false;if(!disposed)draw();},16);}
function lowerRenderResolution(size:number,generation:number){
 // #ifdef H5
 // H5 固定纹理画布尺寸，渲染失败时只提示重试，不再动态降分辨率（避免 Safari 画布残影）
 if(disposed||generation!==textureGeneration)return;
 renderNotice.value='地球暂时无法显示，请重试';
 // #endif
 // #ifndef H5
 if(painted)return;
 if(disposed||generation!==textureGeneration||interacting)return;
 if(size>192){resolution=Math.max(192,Math.floor(size/2));renderNotice.value='当前设备渲染资源有限，已降低地球清晰度';schedule();}
 else renderNotice.value='地球暂时无法显示，请重试';
 // #endif
}
function drawRouteMarker(ctx:any,x:number,y:number,route:{id:string;risk?:string}){
 const selected=route.id===props.selectedId;
 if(selected){ctx.beginPath();ctx.arc(x,y-21,16,0,Math.PI*2);ctx.setStrokeStyle(HE_PALETTE.accent);ctx.setLineWidth(2);ctx.stroke();}
 ctx.beginPath();ctx.moveTo(x,y);ctx.bezierCurveTo(x-4,y-5,x-13,y-12,x-13,y-21);ctx.bezierCurveTo(x-13,y-35,x+13,y-35,x+13,y-21);ctx.bezierCurveTo(x+13,y-12,x+4,y-5,x,y);ctx.closePath();
 ctx.setFillStyle(route.risk==='高'?HE_PALETTE.danger:route.risk==='中'?HE_PALETTE.routeMarker:HE_PALETTE.accent);ctx.fill();ctx.setStrokeStyle('rgba(255,255,255,.85)');ctx.setLineWidth(1.6);ctx.stroke();
 ctx.beginPath();ctx.arc(x,y-21,3.5,0,Math.PI*2);ctx.setFillStyle('#132014');ctx.fill();
}
function nativePin(ctx:any,x:number,y:number,route:{id:string;risk?:string}){
 const selected=route.id===props.selectedId,color=route.risk==='高'?HE_PALETTE.danger:route.risk==='中'?HE_PALETTE.routeMarker:HE_PALETTE.accent;
 if(selected){ctx.beginPath();ctx.arc(x,y-21,16,0,Math.PI*2);ctx.strokeStyle=HE_PALETTE.accent;ctx.lineWidth=2;ctx.stroke();}
 ctx.beginPath();ctx.moveTo(x,y);ctx.bezierCurveTo(x-4,y-5,x-13,y-12,x-13,y-21);ctx.bezierCurveTo(x-13,y-35,x+13,y-35,x+13,y-21);ctx.bezierCurveTo(x+13,y-12,x+4,y-5,x,y);ctx.closePath();
 ctx.fillStyle=color;ctx.fill();ctx.strokeStyle='rgba(255,255,255,.85)';ctx.lineWidth=1.6;ctx.stroke();
 ctx.beginPath();ctx.arc(x,y-21,3.5,0,Math.PI*2);ctx.fillStyle='#132014';ctx.fill();
}
let painted=false;
// #ifdef H5
let photoCanvasEl:HTMLCanvasElement|null=null;
let photoCtx:CanvasRenderingContext2D|null=null;
let previewCanvas:HTMLCanvasElement|null=null;
let previewCtx:CanvasRenderingContext2D|null=null;
function ensurePhotoCanvas():CanvasRenderingContext2D|null{
 if(photoCtx&&photoCanvasEl&&photoCanvasEl.isConnected)return photoCtx;
 const host:any=document.getElementById(textureId);
 let el:any=host?.tagName==='CANVAS'?host:host?.querySelector?host.querySelector('canvas'):null;
 // H5 纹理层由本函数创建原生 canvas 并挂到 .earth-photo 容器；不走 uni-canvas 的 hidpi 放大，
 // 保证 backing store 恒为 resolution×resolution，putImageData 与 CSS 缩放一一对应（Retina 下不再缩成 1/4）。
 if(!el&&host&&typeof document!=='undefined'){
  el=document.createElement('canvas');
  el.className='earth-photo-native';
  host.appendChild(el);
 }
 if(!el||typeof el.getContext!=='function')return null;
 if(el.width!==resolution||el.height!==resolution){el.width=resolution;el.height=resolution;}
 photoCanvasEl=el;
 photoCtx=el.getContext('2d');
 return photoCtx;
}
// #endif
function draw(){
 const ctx=uni.createCanvasContext(id,instance?.proxy),h=height.value,cx=width/2,cy=h*0.5,r=Math.min(width*(width<600?.23:.43),h*(width<600?.40:.29),width<600?120:280,(props.maxDiameter??560)/2)*zoom;
 const generation=++textureGeneration;
 ctx.clearRect(0,0,width,h);
 let rgba:Uint8ClampedArray|undefined;
 // #ifdef H5
 // H5 纹理画布尺寸固定为 resolution；交互预览用 previewResolution 渲染后经离屏画布放大到固定画布，
 // 既保留拖拽流畅度，也规避 Safari 动态改 canvas 宽高导致的双地球/残影。
 photoStyle.value={width:resolution+'px',height:resolution+'px',left:(cx-r)+'px',top:(cy-r)+'px',transform:'scale('+2*r/resolution+')'};
 const renderSize=interacting?previewResolution:resolution;
 try{rgba=renderEarth(renderSize,lon,lat);}catch{lowerRenderResolution(renderSize,generation);}
 if(rgba){painted=true;renderNotice.value='';}
 if(rgba){
  try{
   const target=ensurePhotoCanvas();
   if(!target)throw new Error('canvas missing');
   if(renderSize===resolution){
    target.putImageData(new ImageData(rgba,resolution,resolution),0,0);
   }else{
    if(!previewCanvas||!previewCtx){
     previewCanvas=document.createElement('canvas');previewCanvas.width=previewResolution;previewCanvas.height=previewResolution;
     previewCtx=previewCanvas.getContext('2d');
    }
    if(!previewCtx)throw new Error('preview canvas missing');
    previewCtx.putImageData(new ImageData(rgba,previewResolution,previewResolution),0,0);
    target.imageSmoothingEnabled=true;target.imageSmoothingQuality='high';
    target.drawImage(previewCanvas,0,0,previewResolution,previewResolution,0,0,resolution,resolution);
   }
  }catch{lowerRenderResolution(renderSize,generation);}
 }
 // #endif
 // #ifndef H5
 const size=interacting?previewResolution:resolution;
 photoCanvasSize.value=size;
 photoStyle.value={width:size+'px',height:size+'px',left:(cx-r)+'px',top:(cy-r)+'px',transform:'scale('+2*r/size+')'};
 try{rgba=renderEarth(size,lon,lat);}catch{lowerRenderResolution(size,generation);}
 if(rgba){painted=true;renderNotice.value='';}
 if(rgba)void nextTick(()=>{
  if(disposed||generation!==textureGeneration)return;
  try{uni.canvasPutImageData({canvasId:textureId,x:0,y:0,width:size,height:size,data:rgba!,success:()=>{if(!disposed)renderNotice.value='';},fail:()=>lowerRenderResolution(size,generation)},instance?.proxy);}
  catch{lowerRenderResolution(size,generation);}
 });
 // #endif
 const markers:{route:{id:string;center:[number,number];risk?:string};x:number;y:number}[]=[],cells=new Set<string>();for(const route of prioritizeSelectedGlobeRoute(props.routes,props.selectedId)){const v=projectGlobe(route.center[0],route.center[1],lon,lat);if(v.z<.04)continue;const x=cx+v.x*r,y=cy-v.y*r,key=Math.floor(x/18)+':'+Math.floor(y/18);if(cells.has(key)&&route.id!==props.selectedId)continue;cells.add(key);if(markers.length>=240)break;markers.push({route,x,y});}
 const drawOrder=markers.filter(item=>item.route.id!==props.selectedId).concat(markers.filter(item=>item.route.id===props.selectedId));hits=drawOrder.map(({route,x,y})=>({id:route.id,x,y}));
 // H5 使用原生 Canvas2D 绘制路线锚点；延迟到 nextTick 之后，避免 uni-canvas 响应式更新属性时清空画布。
 // #ifdef H5
 void nextTick(()=>setTimeout(()=>{
  if(disposed)return;
  const host:any=document.getElementById(id);
  const canvasEl:any=host?.querySelector?host.querySelector('canvas'):host;
  const nativeCtx:any=canvasEl?.getContext?.('2d');
  if(!nativeCtx)return;
  nativeCtx.clearRect(0,0,width,height.value);
  for(const marker of drawOrder)nativePin(nativeCtx,marker.x,marker.y,marker.route);
   },0));
 // #endif
 // #ifndef H5
 // 小程序与 App 继续使用 uni Canvas 旧接口，保证多端行为一致。
 for(const marker of drawOrder)drawRouteMarker(ctx,marker.x,marker.y,marker.route);
 ctx.draw();
 // #endif
}

async function measure(){await nextTick();uni.createSelectorQuery().in(instance?.proxy).select('#'+id).boundingClientRect((v:any)=>{if(v?.width){width=v.width;canvasWidth.value=Math.max(1,Math.round(v.width));canvasBounds={left:v.left,top:v.top};void nextTick(schedule);}}).exec();}
function resize(){const w=uni.getWindowInfo();height.value=w.windowWidth>=960?w.windowHeight:w.windowWidth>=768?Math.round(w.windowHeight*0.62):Math.max(320,Math.round(w.windowHeight*0.48));void measure();}
// #ifdef H5
let nativeCanvas:HTMLElement|null=null;
const mouseBindings=[['mousedown',mouseStart],['mousemove',mouseMove],['mouseup',end],['mouseleave',cancel],['wheel',wheel]] as const;
// #endif
onMounted(async()=>{resize();uni.onWindowResize(resize);
 // #ifdef H5
 await nextTick();nativeCanvas=document.getElementById(id);for(const [name,handler] of mouseBindings)nativeCanvas?.addEventListener(name,handler as EventListener,{passive:false});
 // #endif
});onUnmounted(()=>{disposed=true;if(wheelPreviewTimer)clearTimeout(wheelPreviewTimer);wheelPreviewTimer=undefined;uni.offWindowResize(resize);
 // #ifdef H5
 for(const [name,handler] of mouseBindings)nativeCanvas?.removeEventListener(name,handler as EventListener);nativeCanvas=null;
 // #endif
});watch(()=>props.routes,schedule,{deep:false});watch(()=>props.selectedId,()=>{const route=props.routes.find(r=>r.id===props.selectedId);if(route){lon=route.center[0];lat=route.center[1];}schedule();});
</script>
<style scoped>
.globe-shell{position:relative;width:100%;overflow:hidden;background:var(--he-bg, var(--he-color-background));border-radius:24px}.earth-photo{position:absolute;z-index:1;transform-origin:top left;pointer-events:none;border-radius:50%;box-shadow:0 0 20px rgba(var(--he-color-accent-rgb),.24),0 15px 45px rgba(1,3,10,.38)}.earth-photo .earth-photo-native,.earth-photo canvas{width:100%;height:100%;display:block;border-radius:50%}.globe-canvas{position:relative;z-index:2;width:100%;touch-action:none}.globe-tools{position:absolute;right:12px;top:calc(var(--he-status-bar, 0px) + 84px);bottom:auto;display:flex;gap:6px}.globe-tool{width:36px;height:36px;line-height:34px;padding:0;margin:0;background:var(--he-overlay, rgba(5,12,18,.84));color:var(--he-text, var(--he-color-text));border:1px solid var(--he-overlay-border, rgba(255,255,255,.12));border-radius:var(--he-control-radius, 12px);font-size:20px;backdrop-filter:blur(12px)}.reset{width:52px;font-size:12px}.globe-credit{position:absolute;bottom:16px;left:20px;font-size:11px;color:var(--he-muted, var(--he-color-muted))}.globe-render-notice{position:absolute;z-index:2;top:calc(var(--he-status-bar, 0px) + 76px);left:12px;right:12px;min-height:36px;box-sizing:border-box;display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 10px;border:1px solid var(--he-overlay-border, rgba(255,255,255,.12));border-radius:var(--he-control-radius, 12px);background:rgba(5,12,18,.97);color:var(--he-text, var(--he-color-text));font-size:12px;box-shadow:0 6px 18px rgba(0,0,0,.45);backdrop-filter:blur(8px)}.globe-render-notice button{flex:none;margin:0;padding:0 10px;min-height:24px;height:24px;line-height:22px;border-radius:999px;background:var(--he-color-accent);color:var(--he-color-on-accent);font-size:11px}
@media(max-width:900px){.globe-tools{top:calc(var(--he-status-bar, 0px) + 124px);right:12px;bottom:auto}.globe-credit{bottom:calc(var(--he-home-mobile-panel-height, 49vh) + 132px);left:14px;text-shadow:0 1px 4px rgba(0,0,0,.85)}}
</style>
