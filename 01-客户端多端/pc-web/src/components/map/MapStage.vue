<!-- 官网地球和二维示意图。地球选点由首页解析，二维轨迹仅绘制有效示例点。 -->
<template>
  <view class="map-stage" :class="{ 'is-map': showMap, 'is-flying': flying }" @wheel.prevent="onWheel3d">
    <!-- 3D 地球层（2D 模式下卸载以暂停球体 rAF） -->
    <view v-if="!showMap" class="stage3d" :class="{ faded: fadeOut }">
      <ExploreGlobe
        ref="globeRef"
        :routes="globeRoutes"
        :selected-id="selectedId"
        :max-diameter="960" :zoom-level="z3d"
        @select="onGlobeSelect"
        @zoom="onGlobeZoom"
        @zoom-max="enterMap"
        @center="onGlobeCenter"
      />
    </view>

    <!-- 地理轨迹共用经纬度投影。H5 叠加模拟街区，小程序只绘制轨迹与落点。 -->
    <view v-if="showMap" class="stage2d" :class="{ fadeIn: !fadeOut }">
      <!-- #ifdef H5 -->
      <view :id="hostId" class="street-host" />
      <canvas
        :id="canvasId"
        class="street-canvas"
        tabindex="0"
        role="application"
        aria-label="2D 示意街道地图：拖拽平移，双指或滚轮缩放，方向键平移，加减键缩放，0 复位，G 切换 3D/2D"
        @keydown="onMapKey"
      />
      <!-- #endif -->
      <!-- #ifndef H5 -->
      <canvas class="street-canvas" :canvas-id="canvasId" :id="canvasId" @touchstart="touchOrigin" @touchmove.stop.prevent="touchDrag" />
      <!-- #endif -->
    </view>

    <!-- 右侧贴纸控件 -->
    <view class="map-tools" role="group" aria-label="地图控制">
      <view class="map-ctrl" role="button" data-kbd-own="true" tabindex="0" aria-label="放大地图" @click="zoomBy(1.35)" @keydown.enter.prevent="zoomBy(1.35)">
        <UniIcons type="plus" size="18" color="currentColor" />
      </view>
      <view class="map-ctrl" role="button" data-kbd-own="true" tabindex="0" aria-label="缩小地图" @click="zoomBy(0.74)" @keydown.enter.prevent="zoomBy(0.74)">
        <UniIcons type="minus" size="18" color="currentColor" />
      </view>
      <view class="map-ctrl map-toggle" role="button" data-kbd-own="true" tabindex="0" :aria-label="showMap ? '返回 3D 地球' : '切换到 2D 示意图'" @click="toggleMode" @keydown.enter.prevent="toggleMode">
        <text>{{ showMap ? '3D' : '2D' }}</text>
      </view>
      <view class="map-ctrl" role="button" data-kbd-own="true" tabindex="0" aria-label="复位视角" @click="resetView" @keydown.enter.prevent="resetView">
        <UniIcons type="refreshempty" size="16" color="currentColor" />
      </view>
    </view>

    <!-- 左下比例尺 + 指北针（2D 模式） -->
    <view v-if="showMap" class="map-scale" aria-hidden="true">
      <view class="scale-compass"><text>N</text><view class="compass-arrow" /></view>
      <view class="scale-bar">
        <view class="scale-line" :style="{ width: scale.px + 'px' }" />
        <text class="scale-label">{{ scale.meters >= 1000 ? (scale.meters / 1000) + ' 公里' : scale.meters + ' 米' }}</text>
      </view>
    </view>

    <!-- 常驻署名与提示 -->
    <text class="map-credit">{{ showMap ? (preview?.trackKind==='mappedGeometry' ? '© OpenStreetMap · ODbL · 非导航' : preview?.trackKind==='gpsRecorded'?'实测 GPS · 非导航':preview?.track?.length?'示例轨迹 · 非导航用途':'示意位置 · 非导航用途') : '扁平示意地球 · 非精确地图' }}</text>


    <view v-if="landing && landing.routeId!=='local-point'" class="pin-actions">
      <AppButton variant="ghost" size="sm" :loading="saving" @click="saveToMyRoutes">收藏 · {{ landing.name }}</AppButton>
    </view>
  </view>
</template>

<script setup lang="ts">
import { getCurrentInstance, computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import ExploreGlobe from '@/components/globe/ExploreGlobe.vue';
import AppButton from '@/components/ui/AppButton.vue';
import { showToast } from '@/components/ui/feedback';
import { createMyRoute } from '@/api';
import type { GeoPoint } from '@/types';
import { currentTheme } from '@/store/theme';
import {
  drawStreetMarkers, geoToScreen, mapZoomOf, pxPerDeg, renderStreetMap, scaleBarOf, screenToGeo,
  STREET_MAX_Z, STREET_MIN_Z, type StreetMarker, type StreetView,
} from './street-canvas';

const props = withDefaults(defineProps<{
  markers?: StreetMarker[];
  selectedId?: string;
}>(), { markers: () => [], selectedId: '' });
const emit = defineEmits<{ (e:'viewport', box:Record<string,number>):void; (e: 'select', id: string): void; (e: 'landing', payload: { routeId: string; name: string }): void }>();

/* —— 镜头与缩放常量（调优与自动化验证依据） —— */
const Z_3D_MIN = 1;
const Z_3D_MAX = 5.2;
const Z_SWITCH_IN = 6.4; // 放大超过此值进入 2D
const Z_LANDING = 16.2; // 落地镜头目标缩放
const FLY_MS = 2400; // 落地镜头总时长
const BACK_MS = 1200; // 反向飞回 3D 时长

const hostId = 'map-host-' + Math.random().toString(36).slice(2, 8);
const canvasId = 'street-' + Math.random().toString(36).slice(2, 8);
const globeRef = ref<unknown>(null);
const showMap = ref(false);
const fadeOut = ref(false);
const flying = ref(false);
const saving = ref(false);
const z3d = ref(1);
const zMap = ref(8);
const center = reactive({ lon: 108, lat: 30 });
const size = reactive({ w: 640, h: 360 });
const landing = ref<{ routeId: string; name: string; score?: number; lat: number; lon: number } | null>(null);

const scale = computed(() => scaleBarOf(zMap.value, center.lat));
const globeRoutes = computed(() => props.markers
  .filter((m) => Number.isFinite(m.lat) && Number.isFinite(m.lon))
  .map((m) => ({ id: m.id, name:m.name, region:m.region, count:m.count, center: [m.lon, m.lat] as [number, number], risk: undefined })));

/* —— 工具 —— */
function reduceMotion(): boolean {
  // #ifdef H5
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  // #endif
  return false;
}
function clamp(v: number, min: number, max: number): number { return Math.max(min, Math.min(max, v)); }
function easeInOutCubic(t: number): number { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
function lerp(a: number, b: number, t: number): number { return a + (b - a) * t; }
function frame(fn: FrameRequestCallback): number {
  // #ifdef H5
  if (typeof requestAnimationFrame === 'function') return requestAnimationFrame(fn);
  // #endif
  return setTimeout(() => fn(Date.now()), 16) as unknown as number;
}
function cancelFrame(handle: number): void {
  // #ifdef H5
  if (typeof cancelAnimationFrame === 'function') { cancelAnimationFrame(handle); return; }
  // #endif
  clearTimeout(handle as unknown as ReturnType<typeof setTimeout>);
}

/* —— 3D 事件 —— */
function onGlobeSelect(id: string): void {
  emit('select', id);
}
function onGlobeZoom(z: number): void {
  z3d.value = clamp(z, Z_3D_MIN, Z_3D_MAX);
  if (!showMap.value) zMap.value = Z_SWITCH_IN;
}
function onGlobeCenter(lon: number, lat: number): void {
  center.lon = lon; center.lat = lat;
}
function onWheel3d(e: WheelEvent): void {
  // 3D 模式滚轮由 ExploreGlobe 自身处理（原生 canvas 监听），容器层无需重复处理
  if (!showMap.value) return;
  e.preventDefault();
}

/* —— 3D / 2D 切换 —— */
let fadeTimer: ReturnType<typeof setTimeout> | undefined;
function enterMap(): void {
  if (showMap.value) return;
  cancelFlight();
  showMap.value = true;
  zMap.value = Z_SWITCH_IN;
  // 保持中心一致（地球当前经纬度即地图中心），避免视觉跳动
  nextTick(() => { setupCanvas(); requestDraw(); });
  startCrossFade();
}
function startCrossFade(): void {
  fadeOut.value = true;
  clearTimeout(fadeTimer);
  nextTick(() => {
    // 350ms 交叉淡入淡出（reduced-motion 下瞬切）
    fadeTimer = setTimeout(() => { fadeOut.value = false; }, reduceMotion() ? 0 : 30);
  });
}
function go3d(animated = false): void {
  if (!showMap.value && !animated) return;
  cancelFlight();
  landing.value = null;
  if (!showMap.value) return;
  const finish = () => {
    showMap.value = false;
    landing.value = null;
    z3d.value = 1;
    nextTick(syncGlobeView);
  };
  if (!animated || reduceMotion()) { finish(); return; }
  // 反向飞回 1.2s：缩回 3D 缩放层级，保持当前经纬度朝向
  const startZ = zMap.value, startLon = center.lon, startLat = center.lat;
  const startTime = Date.now();
  flying.value = true;
  const tick = () => {
    const t = Math.min(1, (Date.now() - startTime) / BACK_MS);
    const p = easeInOutCubic(t);
    zMap.value = lerp(startZ, 4.4, p);
    center.lon = lerp(startLon, startLon, p); center.lat = lerp(startLat, startLat, p);
    if (t >= 1) { flying.value = false; finish(); return; }
    drawMapFrame();
    rafFlight = frame(tick);
  };
  rafFlight = frame(tick);
}
function toggleMode(): void {
  if (showMap.value) go3d(true); else if(preview.value) flyTo(preview.value); else enterMap();
}

/* —— 3D 定位（回到 3D 时同步视角） —— */
function syncGlobeView(): void {
  // #ifdef H5
  nextTick(() => {
    const globe = globeRef.value as { setView?: (lon: number, lat: number, z: number) => void } | null;
    const target = props.markers.find((m) => m.id === props.selectedId) || props.markers[0];
    if (target) globe?.setView?.(target.lon, target.lat, z3d.value);
    else globe?.setView?.(center.lon, center.lat, z3d.value);
  });
  // #endif
}

/* —— 2D Canvas（H5 原生 canvas，DPR ≤ 2） —— */
let mapObserver:ResizeObserver|undefined
let canvasEl: HTMLCanvasElement | null = null;
let ctx2d: CanvasRenderingContext2D | null = null;
let dpr = 1;
let hits: Array<{ id: string; x: number; y: number }> = [];
let rafDraw = 0;
let rafFlight = 0;
let disposed = false;
let pointers = new Map<number, { x: number; y: number }>();
let drag: { x: number; y: number; moved: boolean; startX: number; startY: number; startTime: number; pinch?: number; mid?: { x: number; y: number }; geoMid?: { lon: number; lat: number } } | null = null;

function palette() { return currentTheme().map; }
function view(): StreetView { return { lon: center.lon, lat: center.lat, z: zMap.value }; }

function setupCanvas(): void {
  // #ifndef H5
  uni.createSelectorQuery().in(owner).select('.street-canvas').boundingClientRect(rect=>{
    if(!rect || Array.isArray(rect) || !rect.width || !rect.height) return
    size.w=rect.width;size.h=rect.height;fitPreview();requestDraw()
  }).exec()
  // #endif
  // #ifdef H5
  if (typeof document === 'undefined') return;
  const host = document.getElementById(hostId);
  if (!host) return;
  let el = host.querySelector('canvas') as HTMLCanvasElement | null;
  if (!el) {
    el = document.createElement('canvas');
    el.className = 'street-native';
    host.appendChild(el);
  }
  const rect = host.getBoundingClientRect();
  const w = Math.max(120, Math.round(rect.width || 640));
  const h = Math.max(120, Math.round(rect.height || 360));
  size.w = w; size.h = h;
  dpr = Math.min(2, (typeof window !== 'undefined' && window.devicePixelRatio) || 1);
  el.width = Math.round(w * dpr);
  el.height = Math.round(h * dpr);
  el.style.width = w + 'px';
  el.style.height = h + 'px';
  if(typeof ResizeObserver!=='undefined' && !mapObserver){
    mapObserver=new ResizeObserver(onResize)
    mapObserver.observe(host)
  }
  canvasEl = el;
  ctx2d = el.getContext('2d');
  bindCanvas();
  requestDraw();
  // #endif
}

function requestDraw(): void {
  if (!showMap.value) return;
  if (rafDraw) cancelFrame(rafDraw);
  rafDraw = frame(() => { rafDraw = 0; if (!disposed && showMap.value) drawMapFrame(); });
}

// #ifndef H5
let origin={x:0,y:0,span:0}
function touchPoint(e:TouchEvent){
  const a=e.touches[0], b=e.touches[1]
  return {x:a.clientX,y:a.clientY,span:b?Math.hypot(b.clientX-a.clientX,b.clientY-a.clientY):0}
}
function touchOrigin(e:TouchEvent){ cancelFlight();origin=touchPoint(e) }
function touchDrag(e:TouchEvent){
  const cursor=touchPoint(e)
  if(cursor.span && origin.span) zoomAround(size.w/2,size.h/2,cursor.span/origin.span)
  else if(!cursor.span && !origin.span) panBy(cursor.x-origin.x,cursor.y-origin.y)
  origin=cursor
}
// #endif
const owner=getCurrentInstance()?.proxy
function drawMapFrame(): void {
  // #ifndef H5
  const surface=uni.createCanvasContext(canvasId,owner)
  surface.setFillStyle(palette().background)
  surface.fillRect(0,0,size.w,size.h)
  if(hasLine()) paintPath(surface)
  else for(const point of props.markers){
    const p=geoToScreen(point.lon,point.lat,view(),size.w,size.h)
    surface.beginPath();surface.arc(p.x,p.y,8,0,Math.PI*2);surface.setFillStyle('#ff6b3a');surface.fill()
  }
  surface.draw()
  // #endif
  // #ifdef H5
  if (!ctx2d || !canvasEl) return;
  ctx2d.setTransform(dpr, 0, 0, dpr, 0, 0);
  hits = renderStreetMap(ctx2d, size.w, size.h, view(), palette(), []);
  // 路线锚点单独绘制（不与路网标注混在一起，便于选中态命中）
  hits = drawStreetMarkers(ctx2d, props.markers.filter(m=>!hasLine() || m.id!==props.selectedId).map((m) => ({ ...m, selected: m.id === props.selectedId })), view(), size.w, size.h, palette());
  paintPath(ctx2d)
  // #endif
}
function hasLine(){return !!(preview.value?.segments?.length || preview.value?.track?.length)}
function paintPath(ctx:CanvasRenderingContext2D | UniApp.CanvasContext){
  const lines=preview.value?.segments
  if(lines?.length){
    // 保留原分段和方向，成员之间即使距离很近也不画连接线或虚构起终点。
    ctx.save()
    for(const line of lines){
      ctx.beginPath()
      line.forEach((point,i)=>{
        const {x,y}=geoToScreen(point.lon,point.lat,view(),size.w,size.h)
        if(i===0) ctx.moveTo(x,y)
        else ctx.lineTo(x,y)
      })
      ctx.strokeStyle='#14261c';ctx.lineWidth=6;ctx.stroke()
      ctx.strokeStyle='#b8f36b';ctx.lineWidth=3;ctx.stroke()
    }
    ctx.restore()
    return
  }
  const points=preview.value?.track || []
  if(points.length<3) return
  const projected=points.map(p=>geoToScreen(p.lon,p.lat,view(),size.w,size.h))
  ctx.save()
  ctx.beginPath()
  projected.forEach(({x,y},i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y))
  ctx.strokeStyle='#14261c';ctx.lineWidth=8;ctx.stroke()
  ctx.strokeStyle='#b8f36b';ctx.lineWidth=4;ctx.stroke()
  // 闭环共用一个标记，短距离端点的文字分别向两侧排列。
  const start=projected[0],end=projected[projected.length-1]
  const loop=Math.hypot(start.x-end.x,start.y-end.y)<14
  projected.forEach(({x,y},i)=>{
    const last=i===points.length-1
    if(loop && last) return
    const endpoint=i===0 || last
    ctx.beginPath()
    if(last) ctx.rect(x-7,y-7,14,14)
    else ctx.arc(x,y,endpoint?7:3,0,Math.PI*2)
    ctx.fillStyle=i===0?'#286548':'#ff6b3a';ctx.fill()
    ctx.strokeStyle='#14261c';ctx.lineWidth=2;ctx.stroke()
    if(endpoint){
      const right=last ? end.x>=start.x : start.x>end.x
      const label=loop?'起终点':last?'终点':'起点'
      const width=loop?48:36
      const left=clamp(right?x+11:x-width-11,4,size.w-62-width)
      const top=clamp(y-11,4,size.h-28)
      ctx.fillStyle='#14261c';ctx.fillRect(left,top,width,22)
      ctx.fillStyle='#fff'
      // #ifdef H5
      ;(ctx as CanvasRenderingContext2D).font='bold 12px sans-serif'
      // #endif
      // #ifndef H5
      ;(ctx as UniApp.CanvasContext).setFontSize(12)
      // #endif
      ctx.fillText(label,left+6,top+15)
    }
  })
  ctx.restore()
}

/* —— 2D 手势 —— */
function localPoint(e: PointerEvent): { x: number; y: number } {
  const rect = canvasEl!.getBoundingClientRect();
  return { x: e.clientX - rect.left, y: e.clientY - rect.top };
}
function zoomAround(px: number, py: number, factor: number): void {
  const before = screenToGeo(px, py, view(), size.w, size.h);
  const nextZ = clamp(zMap.value + Math.log2(factor), STREET_MIN_Z, STREET_MAX_Z);
  zMap.value = nextZ;
  z3d.value = Z_3D_MAX;
  const after = screenToGeo(px, py, view(), size.w, size.h);
  center.lon += before.lon - after.lon;
  center.lat += before.lat - after.lat;
  requestDraw();
}
function panBy(dx: number, dy: number): void {
  const s = pxPerDeg(zMap.value);
  center.lon -= dx / s;
  center.lat += dy / s;
  center.lon = ((center.lon + 540) % 360) - 180;
  center.lat = clamp(center.lat, -80, 80);
  requestDraw();
}
function onPointerDown(e: PointerEvent): void {
  if (!canvasEl) return;
  cancelFlight();
  flightInterrupted = true;
  canvasEl.setPointerCapture?.(e.pointerId);
  const pt = localPoint(e);
  pointers.set(e.pointerId, pt);
  if (pointers.size === 1) {
    drag = { x: pt.x, y: pt.y, moved: false, startX: pt.x, startY: pt.y, startTime: Date.now() };
  } else if (pointers.size === 2) {
    const [a, b] = Array.from(pointers.values());
    const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
    drag = { ...(drag || { x: pt.x, y: pt.y, moved: true, startX: pt.x, startY: pt.y, startTime: Date.now() }), pinch: Math.hypot(a.x - b.x, a.y - b.y), mid, geoMid: screenToGeo(mid.x, mid.y, view(), size.w, size.h) };
  }
}
function onPointerMove(e: PointerEvent): void {
  if (!pointers.has(e.pointerId) || !drag) return;
  const pt = localPoint(e);
  pointers.set(e.pointerId, pt);
  if (pointers.size === 2 && drag.pinch && drag.mid && drag.geoMid) {
    const [a, b] = Array.from(pointers.values());
    const dist = Math.hypot(a.x - b.x, a.y - b.y);
    const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
    const factor = dist / drag.pinch;
    const nextZ = clamp(zMap.value + Math.log2(factor), STREET_MIN_Z, STREET_MAX_Z);
    zMap.value = nextZ;
    // 以双指中点为焦点：缩放后把原中点地理坐标移回新中点
    const s = pxPerDeg(nextZ);
    const midGeoNow = screenToGeo(mid.x, mid.y, view(), size.w, size.h);
    center.lon += drag.geoMid.lon - midGeoNow.lon;
    center.lat += drag.geoMid.lat - midGeoNow.lat;
    void s;
    drag.pinch = dist;
    drag.moved = true;
    requestDraw();
    return;
  }
  if (pointers.size === 1) {
    const dx = pt.x - drag.x;
    const dy = pt.y - drag.y;
    if (Math.hypot(pt.x - drag.startX, pt.y - drag.startY) > 5) drag.moved = true;
    drag.x = pt.x; drag.y = pt.y;
    panBy(dx, dy);
  }
}
function onPointerUp(e: PointerEvent): void {
  pointers.delete(e.pointerId);
  if (pointers.size === 0 && drag) {
    const wasClick = !drag.moved && Date.now() - drag.startTime < 450;
    const pt = localPoint(e);
    drag = null;
    if (wasClick) {
      const hit = hits.find((h) => Math.hypot(h.x - pt.x, h.y - pt.y) <= 24);
      if (hit) {
        emit('select', hit.id);
      }
    }
  } else if (pointers.size === 1) {
    const p = Array.from(pointers.values())[0];
    drag = { x: p.x, y: p.y, moved: true, startX: p.x, startY: p.y, startTime: Date.now() };
  }
}

function onWheelMap(e: WheelEvent): void {
  e.preventDefault();
  if (!canvasEl) return;
  cancelFlight();
  const rect = canvasEl.getBoundingClientRect();
  const factor = Math.exp(-e.deltaY * 0.0016);
  zoomAround(e.clientX - rect.left, e.clientY - rect.top, factor);
}
function onDblClick(e: MouseEvent): void {
  if (!canvasEl) return;
  const rect = canvasEl.getBoundingClientRect();
  zoomAround(e.clientX - rect.left, e.clientY - rect.top, 1.6);
}
function onKeyDown(e: KeyboardEvent): void {
  if (!showMap.value) return;
  if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', '+', '=', '-', '_', '0', 'g', 'G'].includes(e.key)) return;
  e.preventDefault();
  cancelFlight();
  const step = 60;
  if (e.key === 'ArrowLeft') panBy(-step, 0);
  else if (e.key === 'ArrowRight') panBy(step, 0);
  else if (e.key === 'ArrowUp') panBy(0, -step);
  else if (e.key === 'ArrowDown') panBy(0, step);
  else if (e.key === '+' || e.key === '=') zoomAround(size.w / 2, size.h / 2, 1.25);
  else if (e.key === '-' || e.key === '_') zoomAround(size.w / 2, size.h / 2, 0.8);
  else if (e.key === '0') resetView();
  else if (e.key === 'g' || e.key === 'G') toggleMode();
}
function onMapKey(e: KeyboardEvent): void { onKeyDown(e); }

function bindCanvas(): void {
  // #ifdef H5
  if (!canvasEl) return;
  canvasEl.addEventListener('pointerdown', onPointerDown as EventListener);
  canvasEl.addEventListener('pointermove', onPointerMove as EventListener);
  canvasEl.addEventListener('pointerup', onPointerUp as EventListener);
  canvasEl.addEventListener('pointercancel', onPointerUp as EventListener);
  canvasEl.addEventListener('wheel', onWheelMap as EventListener, { passive: false });
  canvasEl.addEventListener('dblclick', onDblClick as EventListener);
  // #endif
}
function unbindCanvas(): void {
  // #ifdef H5
  if (!canvasEl) return;
  canvasEl.removeEventListener('pointerdown', onPointerDown as EventListener);
  canvasEl.removeEventListener('pointermove', onPointerMove as EventListener);
  canvasEl.removeEventListener('pointerup', onPointerUp as EventListener);
  canvasEl.removeEventListener('pointercancel', onPointerUp as EventListener);
  canvasEl.removeEventListener('wheel', onWheelMap as EventListener);
  canvasEl.removeEventListener('dblclick', onDblClick as EventListener);
  // #endif
}

/* —— 控件动作 —— */
function zoomBy(factor: number): void {
  cancelFlight();
  if (!showMap.value) {
    // 3D 模式：走 ExploreGlobe 的缩放（超过上限时由 zoom-max 切到 2D）
    const globe = globeRef.value as { setView?: (lon: number, lat: number, z: number) => void } | null;
    const next = clamp(z3d.value + Math.log2(factor) * 1.4, Z_3D_MIN, Z_3D_MAX);
    if (zs3dAtMax(next)) { enterMap(); return; }
    z3d.value = next;
    globe?.setView?.(center.lon, center.lat, next);
    return;
  }
  zoomAround(size.w / 2, size.h / 2, factor);
}
function zs3dAtMax(next: number): boolean {
  return next >= Z_3D_MAX - 0.01 && z3d.value >= Z_3D_MAX - 0.05;
}
function resetView(): void {
  cancelFlight();
  if (showMap.value) {
    const target = props.markers.find((m) => m.id === props.selectedId) || props.markers[0];
    if (target) { center.lon = target.lon; center.lat = target.lat; }
    zMap.value = 8.6; if(preview.value) fitPreview();
    requestDraw();
    return;
  }
  const globe = globeRef.value as { setView?: (lon: number, lat: number, z: number) => void } | null;
  z3d.value = 1;
  globe?.setView?.(105, 28, 1);
}

/* —— 落地镜头 flyTo —— */
let flightInterrupted = false;
interface FlyTarget { segments?:GeoPoint[][];trackKind?:string;track?:GeoPoint[]; routeId: string; name: string; score?: number; lat: number; lon: number }
function cancelFlight(): void {
  if (rafFlight) cancelFrame(rafFlight);
  rafFlight = 0;
  flying.value = false;
}

const preview=ref<FlyTarget>()
function stopPreview(){
  cancelFlight()
  landing.value=null
  preview.value=undefined
  requestDraw()
}
// 使用同一投影的像素密度反算缩放，给工具和署名留出空间。
function fit(target:FlyTarget){
  const points=target.segments?.length ? target.segments.flat() : target.track || []
  if(points.length<2) return {...target,z:Z_LANDING}
  const xs=points.map(p=>p.lon),ys=points.map(p=>p.lat)
  const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys)
  const scale=Math.min(Math.max(40,size.w-186)/Math.max(.0001,x1-x0),Math.max(40,size.h-174)/Math.max(.0001,y1-y0))
  return {lon:(x0+x1)/2,lat:(y0+y1)/2,z:clamp(STREET_MIN_Z+Math.log2(scale/10)/.62,STREET_MIN_Z,STREET_MAX_Z)}
}
function fitPreview(){
  if(!preview.value) return
  const pose=fit(preview.value)
  center.lon=pose.lon;center.lat=pose.lat;zMap.value=pose.z
}
function flyTo(target:FlyTarget){
  cancelFlight()
  preview.value=target
  landing.value=null
  const flat=showMap.value
  const start={...center},zoom=flat?zMap.value:z3d.value
  const duration=reduceMotion()?0:flat?580:1800
  const started=Date.now()
  flying.value=true
  flightInterrupted=false
  const tick=()=>{
    if(disposed || flightInterrupted || target.routeId!==preview.value?.routeId) return
    const t=duration?Math.min(1,(Date.now()-started)/duration):1
    const dest=fit(target)
    const turn=easeInOutCubic(flat?t:Math.min(1,t*2.5))
    center.lon=start.lon+((dest.lon-start.lon+540)%360-180)*turn
    center.lat=lerp(start.lat,dest.lat,turn)
    if(!flat && t<.68){
      const globe=globeRef.value as InstanceType<typeof ExploreGlobe>|null
      globe?.setView(center.lon,center.lat,lerp(zoom,Z_3D_MAX,easeInOutCubic(t/.68)))
    }else{
      showMap.value=true
      zMap.value=lerp(flat?zoom:Z_SWITCH_IN,dest.z,easeInOutCubic(flat?t:(t-.68)/.32))
      drawMapFrame()
    }
    if(t<1){rafFlight=frame(tick);return}
    flying.value=false
    landing.value=target
    nextTick(()=>{
      if(disposed || !landing.value) return
      setupCanvas();fitPreview();drawMapFrame()
      emit('landing',{routeId:target.routeId,name:target.name})
    })
  }
  tick()
}

/* —— 落点卡操作 —— */

async function saveToMyRoutes(): Promise<void> {
  const target = landing.value;
  if (!target || !target.routeId || saving.value) return;
  saving.value = true;
  try {
    await createMyRoute({
      source: 'favorite', libraryRouteId: target.routeId, title: target.name,
      score: target.score || 0, lat: target.lat, lon: target.lon, activity: '',
    });
    showToast('已收藏 · '+target.name, 'success');
  } catch (error) {
    showToast(error instanceof Error ? error.message : '收录失败，请稍后重试', 'error');
  } finally {
    saving.value = false;
  }
}

/* —— 调试句柄（H5 自动化验证用） —— */
function getState() {
  return {
    mode: showMap.value ? '2d' : '3d',
    z: showMap.value ? zMap.value : z3d.value,
    mapZoom: showMap.value ? mapZoomOf(zMap.value) : 0,
    center: { lon: center.lon, lat: center.lat },
    flying: flying.value,
    landing: landing.value,
    selectedId: props.selectedId,
    canvasVisible: Boolean(showMap.value && canvasEl),
    theme: currentTheme().id,
    background: currentTheme().map.background,
  };
}

defineExpose({
  stopPreview,
  flyTo,
  setZoom(z: number) {
    if (!showMap.value) return;
    zMap.value = clamp(z, STREET_MIN_Z, STREET_MAX_Z);
    requestDraw();
  },
  setCenter(lon: number, lat: number) {
    center.lon = lon; center.lat = lat;
    if (showMap.value) requestDraw(); else syncGlobeView();
  },
  focusRoute(target: FlyTarget) { flyTo(target); },
  enterMap,
  go3d,
  resetView,
  getState,
});

/* —— 生命周期与监听 —— */
let resizeTimer: ReturnType<typeof setTimeout> | undefined;
function onResize(): void {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    if (!showMap.value) return;
    setupCanvas();
    if(!flying.value) fitPreview();
    drawMapFrame();
  }, 120);
}
function onGlobalKey(e: KeyboardEvent): void {
  if (!showMap.value) return;
  if ((e.target as HTMLElement | null)?.tagName === 'INPUT' || (e.target as HTMLElement | null)?.tagName === 'TEXTAREA') return;
  onKeyDown(e);
}

onMounted(() => {
  // #ifdef H5
  window.addEventListener('resize', onResize);
  window.addEventListener('keydown', onGlobalKey);
  (window as unknown as { __mapStage?: unknown }).__mapStage = {
    getState,
    flyTo,
    setZoom: (z: number) => { showMap.value = true; zMap.value = clamp(z, STREET_MIN_Z, STREET_MAX_Z); nextTick(() => { setupCanvas(); requestDraw(); }); },
    setCenter: (lon: number, lat: number) => { center.lon = lon; center.lat = lat; if (showMap.value) requestDraw(); },
    enterMap,
    go3d,
    getLanding: () => landing.value,
  };
  // #endif
  if (props.markers.length) {
    const first = props.markers.find((m) => m.id === props.selectedId) || props.markers[0];
    center.lon = first.lon; center.lat = first.lat;
  }
});
onUnmounted(() => {
  mapObserver?.disconnect()
  disposed = true;
  cancelFlight();
  if (rafDraw) cancelFrame(rafDraw);
  clearTimeout(fadeTimer);
  clearTimeout(resizeTimer);
  unbindCanvas();
  // #ifdef H5
  window.removeEventListener('resize', onResize);
  window.removeEventListener('keydown', onGlobalKey);
  const win = window as unknown as { __mapStage?: unknown };
  if (win.__mapStage) delete win.__mapStage;
  // #endif
});

// 交互暂停后请求当前可视范围。旋转跨日期线时保留东西边界顺序。
let viewportTimer:ReturnType<typeof setTimeout>
watch([()=>center.lon,()=>center.lat,z3d,zMap,showMap,flying],()=>{
  clearTimeout(viewportTimer)
  if(flying.value)return
  viewportTimer=setTimeout(()=>{
    const unit=pxPerDeg(zMap.value)
    const dx=showMap.value ? Math.min(179.99,size.w/2/unit) : 95/z3d.value
    const dy=showMap.value ? size.h/2/unit : 90/z3d.value
    const wrap=(x:number)=>((x+540)%360)-180
    emit('viewport',{west:wrap(center.lon-dx),east:wrap(center.lon+dx),
      south:Math.max(-90,center.lat-dy),north:Math.min(90,center.lat+dy),
      zoom:Math.min(20,Math.max(0,Math.round(showMap.value?Math.log2(unit):z3d.value*2)))})
  },350)
},{immediate:true})
onUnmounted(()=>clearTimeout(viewportTimer))
watch(() => props.selectedId, () => { if (showMap.value) requestDraw(); });
watch(() => props.markers, () => {
  if (showMap.value) requestDraw();
}, { deep: true });
watch(() => currentTheme().id, () => { if (showMap.value) requestDraw(); });
watch(showMap, (isMap) => {
  if (isMap) nextTick(() => { setupCanvas(); requestDraw(); });
  else { mapObserver?.disconnect();mapObserver=undefined;unbindCanvas(); canvasEl = null; ctx2d = null; hits = []; syncGlobeView(); }
});
</script>

<style scoped>
.map-stage {
  position: relative; width: 100%; height: 100%; min-height: 260px;
  border-radius: var(--he-home-panel-radius, 26px); border: 2.5px solid var(--he-color-border);
  box-shadow: var(--pop-hero); overflow: hidden; background: var(--he-surface);
  touch-action: none; user-select: none;
}
.stage3d, .stage2d, .street-host { position: absolute; inset: 0; }
/* 3D 模式下由 MapStage 统一提供控件/署名/提示，隐藏 ExploreGlobe 自带的重复控件与文字 */
.stage3d :deep(.globe-tools), .stage3d :deep(.globe-credit) { display: none !important; }
.stage3d.faded { opacity: 0.35; transition: opacity 350ms ease; }
.stage2d { animation: map-fade-in 350ms ease both; background: var(--he-color-surface); }
.street-host { width: 100%; height: 100%; }
.street-host :deep(.street-native), .street-canvas {
  width: 100%; height: 100%; display: block; touch-action: none; cursor: grab; outline: none;
}
.street-host :deep(.street-native):active { cursor: grabbing; }
.street-host :deep(.street-native):focus-visible, .street-canvas:focus-visible { outline: 3px solid #FF6B3A; outline-offset: -3px; }
.stage2d :deep(canvas) { display: none; }
.street-mp { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; padding: 24px; text-align: center; }
.street-mp-title { font-size: 15px; font-weight: 800; color: var(--he-color-text); }
.street-mp-desc { font-size: 12px; color: var(--he-color-muted); line-height: 1.6; }

.map-tools { position: absolute; z-index: 8; right: 12px; top: 50%; transform: translateY(-50%); display: flex; flex-direction: column; gap: 8px; }
.map-ctrl {
  width: 44px; height: 44px; display: flex; align-items: center; justify-content: center;
  background: var(--he-color-panel); color: var(--he-color-text); border: 2px solid var(--he-color-border);
  border-radius: 50%; box-shadow: 2px 2px 0 var(--pop-ink); cursor: pointer; font-weight: 800; font-size: 12px;
}
.map-ctrl:active { transform: translate(1px, 1px); box-shadow: 1px 1px 0 var(--pop-ink); }
.map-toggle { background: var(--he-color-accent); color: var(--he-color-on-accent); }

.map-scale { position: absolute; z-index: 7; left: 12px; bottom: 34px; display: flex; align-items: flex-end; gap: 10px; pointer-events: none; }
.scale-compass { width: 32px; height: 32px; border-radius: 50%; background: var(--he-color-panel); border: 2px solid var(--he-color-border); display: flex; flex-direction: column; align-items: center; justify-content: center; color: var(--he-color-text); font-size: 11px; font-weight: 800; line-height: 1; }
.compass-arrow { width: 0; height: 0; border-left: 4px solid transparent; border-right: 4px solid transparent; border-bottom: 8px solid var(--he-color-caution); margin-top: 1px; }
.scale-bar { display: flex; flex-direction: column; gap: 3px; background: var(--he-color-panel); border: 1.5px solid var(--he-color-border); border-radius: 10px; padding: 4px 8px; }
.scale-line { height: 4px; border-left: 2px solid var(--he-color-text); border-right: 2px solid var(--he-color-text); border-bottom: 2px solid var(--he-color-text); }
.scale-label { font-size: 11px; font-weight: 700; color: var(--he-color-text); font-family: var(--he-font-mono); }

.map-credit {
  position: absolute; z-index: 7; right: 10px; bottom: 8px; max-width: calc(100% - 20px);
  padding: 3px 9px; border-radius: 999px; background: var(--he-color-panel); color: var(--he-color-muted);
  border: 1.5px solid var(--he-color-border); font-size: 11px; font-weight: 700; pointer-events: none;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}

@keyframes map-fade-in { from { opacity: 0; } to { opacity: 1; } }
@keyframes landing-in { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
@media (max-width: 900px) {
  .landing-card { left: 10px; right: 10px; bottom: 40px; width: auto; border-radius: 22px 22px 16px 16px; box-shadow: 0 -4px 0 var(--pop-ink); }
  .map-tools { right: 10px; gap: 6px; }
  .map-credit { font-size: 11px; right: 8px; bottom: 6px; }
}
@media (prefers-reduced-motion: reduce) {
  .stage2d, .landing-card, .stage3d.faded { animation: none !important; transition: none !important; }
}
.pin-actions{position:absolute;left:12px;top:10px;display:flex;gap:6px;z-index:8}
@media(max-width:900px){
 .map-stage .map-tools{right:8px;gap:4px}
 .map-stage .map-ctrl{width:44px;height:44px}
 .map-stage .map-credit{bottom:4px;right:59px;font-size:10px}
 .map-stage .map-scale{bottom:28px;left:8px;gap:4px}
}
.pin-actions{max-width:calc(100% - 72px)}
.pin-actions :deep(.wd-button){min-height:44px;font-size:12px;padding:0 9px}
</style>
