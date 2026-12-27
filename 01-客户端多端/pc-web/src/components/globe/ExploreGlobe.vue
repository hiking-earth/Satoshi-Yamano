<!-- 探索地球（components/globe/ExploreGlobe.vue · v5 山野汽水）
  职责：首页 B 风格扁平卡通 3D 地球：Canvas 逆正交投影（alpine 扁平贴图）+ 第二 Canvas 矢量锚点/点选反馈；
  支持鼠标/单指拖拽（带惯性）、滚轮/双指缩放、点击锚点选中、键盘方向键旋转与 +/- 缩放、
  4 秒空闲后约 0.05 rad/s 极慢自转（prefers-reduced-motion 或不可见时暂停）、DPR 上限 2 的离屏缓存。
  复用 globe-projection / globe-input 的投影与命中数学，对外 props/emit 接口保持不变；
  地球外轮廓 CSS 4px 墨线；球外透明由首页天空舞台（云/太阳/山丘）承接。 -->
<template>
  <view class="globe-shell">
    <!-- #ifdef H5 -->
    <!-- 纹理层用原生 canvas（不走 uni-canvas 的 hidpi 2x backing，避免 Retina 下 putImageData 只写入 1/4） -->
    <view :id="textureId" class="earth-photo" :style="photoStyle" aria-hidden="true"></view>
    <!-- #endif -->
    <!-- #ifndef H5 -->
    <canvas :id="textureId" :canvas-id="textureId" class="earth-photo" :width="photoCanvasSize" :height="photoCanvasSize" :style="photoStyle" />
    <!-- #endif -->
    <canvas
      :id="id"
      :canvas-id="id"
      class="globe-canvas"
      :width="canvasWidth"
      :height="height"
      :style="{ height: height + 'px' }"
      role="application"
      aria-label="3D 地球：拖拽旋转，方向键旋转，加减键缩放，点击锚点选择路线"
      @touchstart="start"
      @touchmove.stop.prevent="move"
      @touchend="end"
      @touchcancel="cancel"
    />
    <!-- #ifdef H5 -->
    <view role="button" tabindex="0" data-kbd-own="true" v-for="pin in visiblePins" :key="pin.id" class="anchor-key"
      :style="{left:pin.x+'px',top:pin.y+'px'}" :aria-label="pinLabel(pin.id)"
      @keydown.enter.prevent="emit('select',pin.id)" @keydown.space.prevent="emit('select',pin.id)"
      @focus="hoverId=pin.id" @blur="hoverId=''" @click="emit('select',pin.id)" />
    <!-- #endif -->
    <view class="globe-tools" role="group" aria-label="地球缩放控制">
      <view class="zoom-btn globe-zoom" role="button" data-kbd-own="true" tabindex="0" aria-label="放大地球" @click="zoomBy(1.12)" @keydown.enter.prevent="zoomBy(1.12)" @keydown.space.prevent="zoomBy(1.12)">
        <UniIcons type="plus" :size="18" color="#14261C" />
      </view>
      <view class="zoom-btn globe-zoom" role="button" data-kbd-own="true" tabindex="0" aria-label="缩小地球" @click="zoomBy(0.89)" @keydown.enter.prevent="zoomBy(0.89)" @keydown.space.prevent="zoomBy(0.89)">
        <UniIcons type="minus" :size="18" color="#14261C" />
      </view>
      <view class="zoom-btn globe-zoom" role="button" data-kbd-own="true" tabindex="0" aria-label="复位地球" @click="reset" @keydown.enter.prevent="reset" @keydown.space.prevent="reset">
        <UniIcons type="refreshempty" :size="16" color="#14261C" />
      </view>
    </view>
    <view v-if="hoverId" class="globe-hint" aria-hidden="true"><text>{{ pinLabel(hoverId) || '拖动地球 · 点选路线' }}</text></view>
    <text class="globe-credit">扁平示意地球 · 非精确地图</text>
  </view>
</template>

<script setup lang="ts">
import { getCurrentInstance, nextTick, onMounted, onUnmounted, ref, watch } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import { renderEarth } from './earth-texture-renderer';
import { currentTheme } from '@/store/theme';
import { projectGlobe, prioritizeSelectedGlobeRoute, rotateGlobe } from './globe-projection';
import { globePoint, globeTouchDistance, hitGlobePin } from './globe-input';
import { globeZoomSignal, globeZoomFactor } from '@/services/globe-control';

const props = withDefaults(defineProps<{
  routes: { id: string; name?:string; region?:string; count?:number; center: [number, number]; risk?: string }[];
  selectedId?: string;
  pageScrollTop?: number;
  maxDiameter?: number;
  /** 外部虚拟缩放层级 z∈[1,5.2]（首页 MapStage 统一相机）；内部半径倍率 = 1 + (z-1)*0.62 */
  zoomLevel?: number;
}>(), { selectedId: '', pageScrollTop: 0, maxDiameter: 560, zoomLevel: 1 });
const emit = defineEmits<{ (e: 'select', id: string): void; (e: 'zoom', z: number): void; (e: 'center', lon: number, lat: number): void; (e: 'zoom-max'): void }>();
// 3D 阶段缩放范围 [1, 5.2]：超过 5.2 由 MapStage 交叉淡入到 2D 街道图
const Z_MIN = 1;
const Z_MAX = 5.2;
const FACTOR_PER_Z = 0.62;
const factorOf = (z: number) => 1 + (Math.max(Z_MIN, Math.min(Z_MAX, z)) - 1) * FACTOR_PER_Z;
const zOf = (factor: number) => Z_MIN + (Math.max(factorOf(Z_MIN), Math.min(factorOf(Z_MAX), factor)) - 1) / FACTOR_PER_Z;
function syncOut(): void { emit('zoom', Number(zOf(zoom).toFixed(3))); emit('center', lon, lat); }

const id = 'earth-' + Math.random().toString(36).slice(2, 9);
const textureId = id + '-photo';
const windowInfo = uni.getWindowInfo();
let lowPower = false;
// #ifdef H5
const navInfo = typeof navigator !== 'undefined' ? (navigator as Navigator & { deviceMemory?: number }) : undefined;
lowPower = Boolean(navInfo && ((navInfo.deviceMemory || 8) <= 4 || (navInfo.hardwareConcurrency || 8) <= 4));
// #endif
const narrow = windowInfo.windowWidth < 600;
// 纹理输出分辨率（DPR 上限 2 的视觉等效）：桌面 640 / 移动 384 / 小程序 256，交互预览用更低分辨率保帧率
let resolution = narrow ? (lowPower ? 320 : 384) : (lowPower ? 448 : 640);
// #ifdef MP-WEIXIN
resolution = Math.min(resolution, 256);
// #endif
const previewResolution = narrow || lowPower ? 144 : 224;
const photoCanvasSize = ref(resolution);
const canvasWidth = ref(640);
const height = ref(400);
const photoStyle = ref<Record<string, string>>({ width: resolution + 'px', height: resolution + 'px', left: '0px', top: '0px' });
let width = 640;
let lon = 105;
let lat = 28;
let zoom = 1;
let disposed = false;
let queued = false;
let interacting = false;
let autoSpinning = false;
let textureGeneration = 0;
let visible = true;
let lastInteract = Date.now();
let lastAutoDraw = 0;
let inertiaRaf = 0;
let pulseRaf = 0;
let idleRaf = 0;
let flight = 0;
const hoverId = ref('')
const visiblePins = ref<{id:string;x:number;y:number}[]>([])
const pinLabel=(id:string)=>{
  const route=props.routes.find(r=>r.id===id)
  return [route?.name,route?.region].filter(Boolean).join(' · ')
}
let targetZoom = 1;

const born = Date.now();
function interrupt() {
  if (flight) cancelFrame(flight);
  flight = 0;
  targetZoom = zoom;
}
// 经度差归一到 ±180°，避免从日界线附近绕行一整圈。
function glide(x: number, y: number, scale: number, locate = false) {
  stopInertia();
  interrupt();
  markInteract();
  const fromX = lon, fromY = lat, fromZ = zoom;
  const delta = ((x - lon + 540) % 360) - 180;
  const startTime = Date.now();
  targetZoom = Math.max(factorOf(Z_MIN), Math.min(factorOf(Z_MAX), scale));
  const duration = reduceMotion() ? 0 : locate ? 800 : 220;
  const step = () => {
    if (disposed) return;
    const t = duration ? Math.min(1, (Date.now() - startTime) / duration) : 1;
    const p = t * t * (3 - 2 * t);
    lon = ((fromX + delta * p + 540) % 360) - 180;
    lat = fromY + (y - fromY) * p;
    zoom = fromZ + (targetZoom - fromZ) * p;
    flight = t < 1 ? frame(step) : 0;
    if (!flight) syncOut();
    if (!flight && locate) { pulseAt = Date.now(); startPulse(); }
    schedule();
  };
  step();
}
let velX = 0;
let velY = 0;
let lastDx = 0;
let lastDy = 0;
let touch: { x: number; y: number } | null = null;
let origin: { x: number; y: number } | null = null;
let moved = false;
let pinch = 0;
let hits: { id: string; x: number; y: number }[] = [];
let canvasBounds = { left: 0, top: 0 };
let pulseAt = 0;

const reduceMotion = (): boolean => {
  // #ifdef H5
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  // #endif
  return false;
};

function point(e: any, ending = false) {
  // #ifdef H5
  const rect = nativeCanvas?.getBoundingClientRect();
  if (rect) canvasBounds = { left: rect.left, top: rect.top };
  // #endif
  return globePoint(e, { ...canvasBounds, scrollTop: props.pageScrollTop || 0 }, ending);
}
function distance(e: any) { return globeTouchDistance(e); }

function markInteract(): void {
  lastInteract = Date.now();
  if (autoSpinning) { autoSpinning = false; schedule(); }
}

function start(e: any): void {
  interrupt();
  lastDx = lastDy = 0;
  stopInertia();
  markInteract();
  touch = point(e);
  origin = touch;
  moved = false;
  pinch = distance(e);
  interacting = true;
}
function move(e: any): void {
  if (!touch) return;
  const p = point(e);
  const d = distance(e);
  if (!p) return;
  if (d && pinch) {
    zoom = Math.max(factorOf(Z_MIN), Math.min(factorOf(Z_MAX), zoom * (d / pinch)));
    moved = true;
  } else {
    const dx = p.x - touch.x;
    const dy = p.y - touch.y;
    const v = rotateGlobe(lon, lat, dx, dy, Math.min(width, height.value) / 2);
    lon = v.lon; lat = v.lat;
    lastDx = dx; lastDy = dy;
    if (origin && Math.hypot(p.x - origin.x, p.y - origin.y) > 5) moved = true;
  }
  touch = p; pinch = d;
  markInteract();
  syncOut();
  schedule();
}
function cancel(): void {
  hoverId.value = '';
  touch = null; origin = null; pinch = 0;
  finishGesture();
}
function end(e: any): void {
  if (!moved && touch) {
    const p = point(e, true);
    const hit = p && hitGlobePin(hits, p);
    if (hit) emit('select', hit.id);
  }
  cancel();
}
function finishGesture(): void {
  // 松手惯性：速度随帧衰减，reduced-motion 时直接停下
  if (moved && !reduceMotion() && (Math.abs(lastDx) > 0.4 || Math.abs(lastDy) > 0.4)) {
    velX = lastDx * 0.55; velY = lastDy * 0.55; lastDx = 0; lastDy = 0;
    interacting = true;
    const step = () => {
      if (disposed || reduceMotion()) { stopInertia(); interacting = false; schedule(); return; }
      const v = rotateGlobe(lon, lat, velX, velY, Math.min(width, height.value) / 2);
      lon = v.lon; lat = v.lat;
      velX *= 0.9; velY *= 0.9;
      schedule();
      if (Math.abs(velX) + Math.abs(velY) > 0.18) {
        inertiaRaf = frame(step);
      } else {
        stopInertia(); interacting = false; schedule();
      }
    };
    inertiaRaf = frame(step);
    return;
  }
  interacting = false;
  schedule();
}
function stopInertia(): void {
  if (inertiaRaf) { cancelFrame(inertiaRaf); inertiaRaf = 0; }
  velX = 0; velY = 0;
}
function mouseStart(e: any): void { start(e); }
function mouseMove(e: any): void {
  if (e.buttons === 1) { move(e); return; }
  const pt = point(e);
  const id = pt && hitGlobePin(hits, pt)?.id || '';
  if (id !== hoverId.value) { hoverId.value = id; drawOverlay(); }
}
function wheel(e: any): void {
  e.preventDefault?.();
  zoomBy(e.deltaY > 0 ? .92 : 1.08);
}
function zoomBy(factor: number): void {
  // 已在上限继续放大：通知 MapStage 进入 2D 街道图（连续缩放阈值）
  if (factor > 1 && zoom >= factorOf(Z_MAX) - 0.01) { emit('zoom-max'); return; }
  glide(lon, lat, (flight ? targetZoom : zoom) * factor);
}
function setZoomFactor(factor: number): void { zoom = Math.max(factorOf(Z_MIN), Math.min(factorOf(Z_MAX), factor)); syncOut(); schedule(); }
function reset(): void { glide(105, 28, 1, true); }
function onKey(e: KeyboardEvent): void {
  interrupt();
  const step = 14;
  if (e.key === 'ArrowLeft') lon = ((lon + step / 1.6 + 540) % 360) - 180;
  else if (e.key === 'ArrowRight') lon = ((lon - step / 1.6 + 540) % 360) - 180;
  else if (e.key === 'ArrowUp') lat = Math.max(-80, lat - 4);
  else if (e.key === 'ArrowDown') lat = Math.min(80, lat + 4);
  else if (e.key === '+' || e.key === '=') { setZoomFactor(zoom * 1.1); return; }
  else if (e.key === '-' || e.key === '_') { setZoomFactor(zoom / 1.1); return; }
  else if (e.key === '0') { lon = 105; lat = 28; setZoomFactor(1); return; }
  else return;
  e.preventDefault();
  markInteract();
  syncOut();
  schedule();
}
watch(globeZoomSignal, () => { if (globeZoomFactor.value === 0) reset(); else zoomBy(globeZoomFactor.value); });
// 主题切换：地球贴图调色板随 currentTheme().id 变化，立即重绘（交互/缩放/落点逻辑不变）
watch(() => currentTheme().id, () => { if (!disposed) schedule(); });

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
let rafHandle = 0;
function schedule(): void {
  if (queued || disposed) return;
  queued = true;
  // #ifdef H5
  rafHandle = frame(() => { queued = false; if (!disposed) draw(); });
  // #endif
  // #ifndef H5
  rafHandle = frame(() => { queued = false; if (!disposed) draw(); });
  // #endif
}

/* —— 离屏纹理写入（H5 原生 canvas，backing = resolution；预览帧经离屏放大） —— */
let photoCanvasEl: HTMLCanvasElement | null = null;
let photoCtx: CanvasRenderingContext2D | null = null;
let previewCanvas: HTMLCanvasElement | null = null;
let previewCtx: CanvasRenderingContext2D | null = null;
function ensurePhotoCanvas(): CanvasRenderingContext2D | null {
  // #ifdef H5
  if (photoCtx && photoCanvasEl && photoCanvasEl.isConnected) return photoCtx;
  const host: any = document.getElementById(textureId);
  let el: any = host?.tagName === 'CANVAS' ? host : host?.querySelector ? host.querySelector('canvas') : null;
  if (!el && host && typeof document !== 'undefined') {
    el = document.createElement('canvas');
    el.className = 'earth-photo-native';
    host.appendChild(el);
  }
  if (!el || typeof el.getContext !== 'function') return null;
  if (el.width !== resolution || el.height !== resolution) { el.width = resolution; el.height = resolution; }
  photoCanvasEl = el;
  photoCtx = el.getContext('2d');
  return photoCtx;
  // #endif
  // #ifndef H5
  return null;
  // #endif
}

function geometry() {
  const h = height.value;
  const cx = (width-42) / 2;
  const cy = h * 0.47;
  // 纹理与锚点共用半径，底部预留缩放控件空间。
  const r = Math.min((width-68) * 0.46, (h-32) * 0.46, props.maxDiameter / 2) * zoom;
  return { cx, cy, r, h };
}

function draw(): void {
  const { cx, cy, r, h } = geometry();
  const generation = ++textureGeneration;
  const spinning = interacting || autoSpinning || flight !== 0;
  const renderSize = spinning ? previewResolution : resolution;
  let rgba: Uint8ClampedArray | undefined;
  try { const themeDef = currentTheme(); rgba = renderEarth(renderSize, lon, lat, themeDef.globe, themeDef.id); } catch { rgba = undefined; }
  // #ifdef H5
  photoStyle.value = {
    width: resolution + 'px', height: resolution + 'px',
    left: (cx - r) + 'px', top: (cy - r) + 'px',
    transform: 'scale(' + (2 * r / resolution) + ')',
  };
  if (rgba) {
    try {
      const target = ensurePhotoCanvas();
      if (!target) throw new Error('photo canvas missing');
      if (renderSize === resolution) {
        target.putImageData(new ImageData(rgba, resolution, resolution), 0, 0);
      } else {
        if (!previewCanvas || !previewCtx) {
          previewCanvas = document.createElement('canvas');
          previewCanvas.width = previewResolution; previewCanvas.height = previewResolution;
          previewCtx = previewCanvas.getContext('2d');
        }
        if (!previewCtx) throw new Error('preview canvas missing');
        previewCtx.putImageData(new ImageData(rgba, previewResolution, previewResolution), 0, 0);
        target.imageSmoothingEnabled = true; target.imageSmoothingQuality = 'high';
        target.drawImage(previewCanvas, 0, 0, previewResolution, previewResolution, 0, 0, resolution, resolution);
      }
    } catch { /* 忽略单帧写入失败，下一帧重试 */ }
  }
  // #endif
  // #ifndef H5
  photoCanvasSize.value = renderSize;
  photoStyle.value = {
    width: renderSize + 'px', height: renderSize + 'px',
    left: (cx - r) + 'px', top: (cy - r) + 'px',
    transform: 'scale(' + (2 * r / renderSize) + ')',
  };
  if (rgba) {
    const ctx = uni.createCanvasContext(textureId, instance?.proxy);
    ctx.clearRect(0, 0, renderSize, renderSize);
    for (let y = 0; y < renderSize; y++) for (let x = 0; x < renderSize; x++) {
      const o = (y * renderSize + x) * 4;
      if (rgba[o + 3] > 8) { ctx.setFillStyle(`rgb(${rgba[o]},${rgba[o + 1]},${rgba[o + 2]})`); ctx.fillRect(x, y, 1, 1); }
    }
    ctx.draw();
  }
  void generation;
  // #endif
  drawOverlay();
}

/* —— 路线锚点覆盖层 —— */
const instance = getCurrentInstance();

function drawOverlay(): void {
  const { cx, cy, r } = geometry();
  const scale = Math.max(0.6, Math.min(1.15, r / 146));
  const visibleRoutes = Array.from(prioritizeSelectedGlobeRoute(props.routes, props.selectedId)).filter((route) => {
    const v = projectGlobe(route.center[0], route.center[1], lon, lat);
    return v.z >= 0.04;
  });
  const points = visibleRoutes.map((route) => {
    const v = projectGlobe(route.center[0], route.center[1], lon, lat);
    return { route, x: cx + v.x * r, y: cy - v.y * r };
  });
  // 屏幕空间去重：选中项必画；其余与已放置锚点 <18px 才跳过，保留多个可点击锚点且不糊成一团
  const kept: typeof points = [];
  const selectedPoint = points.find((p) => p.route.id === props.selectedId);
  if (selectedPoint) kept.push(selectedPoint);
  for (const item of points) {
    if (item.route.id === props.selectedId) continue;
    if (kept.some((q) => Math.hypot(q.x - item.x, q.y - item.y) < 22 * scale)) continue;
    kept.push(item);
  }
  const drawOrder = kept.filter((p) => p.route.id !== props.selectedId).concat(kept.filter((p) => p.route.id === props.selectedId));
  hits = drawOrder.map(({ route, x, y }) => ({ id: route.id, x, y }));
  // #ifdef H5
  visiblePins.value=hits
  // #endif
  // #ifdef H5
  {
    if (disposed) return;
    const host: any = document.getElementById(id);
    const canvasEl: any = host?.querySelector ? host.querySelector('canvas') : host;
    const ctx: any = canvasEl?.getContext?.('2d');
    if (!ctx) return;
    // uni-canvas 首次挂载可能保留默认 400px 缓冲高度。按容器与像素比同步，保证绘制、投影和触摸共用 CSS 坐标。
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.round(width * ratio), h = Math.round(height.value * ratio);
    if (canvasEl.width !== w) canvasEl.width = w;
    if (canvasEl.height !== h) canvasEl.height = h;
    ctx.setTransform(w / width, 0, 0, h / height.value, 0, 0);
    ctx.clearRect(0, 0, width, height.value);
    // 档案是局部短线，全球视图只绘制真实锚点，避免将不同路线连成虚构轨迹。
    // 锚点：圆点 + 白色 3–4px 描边 + 墨线外圈；选中项加脉动/静态光环
    const now = Date.now();
    const themeNow = currentTheme();
    const airWhite = !!themeNow && themeNow.id === 'air-white';
    for (const { route, x, y } of drawOrder) {
      const selected = route.id === props.selectedId;
      const color = airWhite
        ? (selected ? '#2E9E6B' : '#2E9E6B')
        : (selected ? '#C6F36B' : route.risk === '高' ? '#E5484D' : '#FF6B3A');
      const intro = reduceMotion() ? 1 : Math.min(1, (now - born) / 360);
      const rad = ((route.count || 0)>1 ? 11 : selected ? 9 : 7.5) * scale * (route.id === hoverId.value ? 1.32 : 1) * (.65 + .35 * intro);
      if (selected) {
        if (airWhite) {
          // 留白：选中项静态柔环（不无限呼吸），锚点绿点白边
          ctx.beginPath();
          ctx.arc(x, y, rad + 7 * scale, 0, Math.PI * 2);
          ctx.strokeStyle = 'rgba(46,158,107,0.35)';
          ctx.lineWidth = 4 * scale;
          ctx.stroke();
        } else {
          const elapsed = now - pulseAt;
          if (pulseAt && elapsed < 1000 && !reduceMotion()) {
            const t = elapsed / 1000;
            ctx.beginPath();
            ctx.arc(x, y, rad + 8 * scale + t * 14 * scale, 0, Math.PI * 2);
            ctx.strokeStyle = `rgba(255,107,58,${0.75 * (1 - t)})`;
            ctx.lineWidth = 3 * scale;
            ctx.stroke();
          }
          ctx.beginPath();
          ctx.arc(x, y, rad + 6 * scale, 0, Math.PI * 2);
          ctx.strokeStyle = 'rgba(198,243,107,0.9)';
          ctx.lineWidth = 2 * scale;
          ctx.stroke();
        }
      }
      if (!airWhite) {
        ctx.beginPath();
        ctx.arc(x, y, rad + 2 * scale, 0, Math.PI * 2);
        ctx.fillStyle = '#14261C'; ctx.fill();
      }
      ctx.beginPath();
      ctx.arc(x, y, rad, 0, Math.PI * 2);
      ctx.fillStyle = color; ctx.fill();
      ctx.lineWidth = (airWhite ? 2 : 2.2) * scale;
      ctx.strokeStyle = airWhite ? 'rgba(255,255,255,0.95)' : '#FFFDF7'; ctx.stroke();
      if(route.count && route.count>1){
        ctx.fillStyle=airWhite?'#fff':'#14261c'
        ctx.font='bold '+Math.max(9,11*scale)+'px sans-serif'
        ctx.textAlign='center'
        ctx.fillText(String(route.count),x,y+3.5,rad*1.7)
      }
    }
  }
  // #endif
  // #ifndef H5
  const ctx = uni.createCanvasContext(id, instance?.proxy);
  ctx.clearRect(0, 0, width, height.value);
  for (const { route, x, y } of drawOrder) {
    const selected = route.id === props.selectedId;
    ctx.beginPath();
    ctx.arc(x, y, ((route.count || 0)>1 ? 11 : selected ? 8 : 6.5) * scale, 0, Math.PI * 2);
    ctx.setFillStyle(selected ? '#C6F36B' : '#FF6B3A');
    ctx.fill();
    ctx.setStrokeStyle('#FFFDF7');
    ctx.setLineWidth(2);
    ctx.stroke();
    if(route.count && route.count>1){
      ctx.setTextAlign('center')
      ctx.setFontSize(10)
      ctx.setFillStyle('#14261c')
      ctx.fillText(String(route.count),x,y+3)
    }
  }
  ctx.draw();
  // #endif
}

function startPulse(): void {
  // 仅选中变化后 1 秒内重画锚点光环，静止后不再持续呼吸
  if (pulseRaf) cancelFrame(pulseRaf);
  if (reduceMotion()) { drawOverlay(); return; }
  const started = Date.now();
  const tick = () => {
    if (disposed || Date.now() - started > 1050) { pulseRaf = 0; drawOverlay(); return; }
    drawOverlay();
    pulseRaf = frame(tick);
  };
  pulseRaf = frame(tick);
}

function resize(): void {
  // #ifdef H5
  const host: any = document.getElementById(id);
  const shell = host?.closest ? host.closest('.globe-shell') : null;
  const rect = shell?.getBoundingClientRect?.();
  if (rect && rect.width > 10 && rect.height > 10) {
    width = rect.width; height.value = rect.height;
    canvasWidth.value = Math.max(1, Math.round(rect.width));
    canvasBounds = { left: rect.left, top: rect.top };
    schedule();
    return;
  }
  // #endif
  const w = uni.getWindowInfo();
  width = Math.min(w.windowWidth, 720);
  height.value = w.windowWidth > 1180 ? 508 : w.windowWidth > 900 ? 440 : 280;
  canvasWidth.value = Math.round(width);
  // #ifndef H5
  // 小程序的窗口宽度包含外侧边距，按实际容器尺寸校正投影与触摸坐标。
  nextTick(() => {
    if (disposed) return;
    uni.createSelectorQuery().in(instance?.proxy).select('.globe-shell').boundingClientRect((value) => {
      const rect = Array.isArray(value) ? value[0] : value;
      if (disposed || !rect?.width || !rect.height) return;
      width = rect.width;
      canvasWidth.value = Math.round(width);
      height.value = Math.round(rect.height);
      canvasBounds = { left: rect.left || 0, top: rect.top || 0 };
      schedule();
    }).exec();
  });
  // #endif
  schedule();
}

// #ifdef H5
let nativeCanvas: HTMLElement | null = null;
let observer: IntersectionObserver | null = null;
const mouseBindings = [['mousedown', mouseStart], ['mousemove', mouseMove], ['mouseup', end], ['mouseleave', cancel], ['wheel', wheel]] as const;
// #endif

function idleLoop(_ts: number): void {
  if (disposed) return;
  const now = Date.now();
  const shouldSpin = visible && !document.hidden && !flight && !interacting && !inertiaRaf && !reduceMotion() && now - lastInteract > 4000;
  // #ifdef H5
  // #endif
  if (shouldSpin) {
    if (!autoSpinning) { autoSpinning = true; lastAutoDraw = now; }
    if (now - lastAutoDraw > (lowPower ? 100 : 48)) {
      const dt = Math.min(0.2, (now - lastAutoDraw) / 1000);
      lastAutoDraw = now;
      // 约 1.6°/s 极慢自转
      lon = ((lon + (1.6 * dt) + 540) % 360) - 180;
      if (now - lastAutoDraw === 0) emit('center', lon, lat);
      schedule();
    }
  } else if (autoSpinning) {
    autoSpinning = false; schedule();
  }
  idleRaf = frame(idleLoop);
}

let boundsObserver:ResizeObserver|undefined
onMounted(async () => {
  // #ifdef H5
  const container=document.getElementById(id)?.closest('.globe-shell')
  if(container && typeof ResizeObserver!=='undefined'){
    boundsObserver=new ResizeObserver(resize)
    boundsObserver.observe(container)
  }
  // #endif
  resize();
  uni.onWindowResize(resize);
  // #ifdef H5
  await nextTick();
  nativeCanvas = document.getElementById(id);
  if (nativeCanvas) {
    nativeCanvas.setAttribute('tabindex', '0');
    nativeCanvas.addEventListener('keydown', onKey as EventListener);
    for (const [name, handler] of mouseBindings) nativeCanvas.addEventListener(name, handler as EventListener, { passive: false });
    if (typeof IntersectionObserver !== 'undefined') {
      observer = new IntersectionObserver((entries) => {
        visible = entries[0]?.isIntersecting !== false;
        if (!visible) { if (autoSpinning) { autoSpinning = false; } }
      }, { threshold: 0.05 });
      observer.observe(nativeCanvas);
    }
  }
  startPulse();
  idleRaf = frame(idleLoop);
  // #endif
});

onUnmounted(() => {
  disposed = true;
  interrupt();
  if (inertiaRaf) cancelFrame(inertiaRaf);
  if (pulseRaf) cancelFrame(pulseRaf);
  if (idleRaf) cancelFrame(idleRaf);
  if (rafHandle) cancelFrame(rafHandle);
  boundsObserver?.disconnect()
  uni.offWindowResize(resize);
  // #ifdef H5
  if (nativeCanvas) {
    nativeCanvas.removeEventListener('keydown', onKey as EventListener);
    for (const [name, handler] of mouseBindings) nativeCanvas.removeEventListener(name, handler as EventListener);
  }
  observer?.disconnect();
  nativeCanvas = null;
  // #endif
});

watch(() => props.routes, schedule, { deep: false });
watch(() => props.selectedId, schedule);
// 外部相机缩放同步（MapStage 用单一虚拟缩放 z 驱动 3D 球）
watch(() => props.zoomLevel, (z) => {
  if (typeof z !== 'number' || !Number.isFinite(z)) return;
  const next = factorOf(z);
  if (Math.abs(next - zoom) > 0.004 && !flight) { zoom = next; schedule(); }
});
/** 供 MapStage 落点后定位地球：跳到指定经纬度与虚拟缩放 z */
defineExpose({
  setView(nextLon: number, nextLat: number, z: number) {
    stopInertia(); interrupt();
    lon = ((nextLon + 540) % 360) - 180;
    lat = Math.max(-80, Math.min(80, nextLat));
    zoom = factorOf(z);
    targetZoom = zoom;
    markInteract();
    syncOut();
    schedule();
  },
  getState() { return { lon, lat, z: zOf(zoom) }; },
});
</script>

<style scoped>
.globe-shell { position: relative; width: 100%; height: 100%; overflow: visible; background: transparent; border-radius: 0; }
.earth-photo {
  position: absolute; z-index: 1; transform-origin: top left; pointer-events: none;
  box-sizing: border-box; border: 3px solid #14261C; border-radius: 50%;
  background: transparent; overflow: hidden;
  box-shadow: 0 6px 0 rgba(20, 38, 28, .16);
  will-change: transform;
}
.earth-photo :deep(canvas), .earth-photo .earth-photo-native { width: 100%; height: 100%; display: block; }
.globe-canvas { position: relative; z-index: 2; display: block; width: 100%; height: 100%; touch-action: none; outline: none; cursor: grab; }
.globe-canvas:active { cursor: grabbing; }
.globe-canvas:focus-visible { outline: 3px solid #FF6B3A !important; outline-offset: -3px; }
.globe-tools { position: absolute; z-index: 6; right: 14px; bottom: 14px; display: flex; flex-direction: column; gap: 8px; }
.globe-zoom {
  width: 44px; height: 44px; display: flex; align-items: center; justify-content: center;
  background: #FFFDF7; border: 2px solid #14261C; border-radius: 50%;
  box-shadow: 2px 2px 0 #14261C; cursor: pointer;
}
.globe-zoom:active { transform: translate(1px, 1px); box-shadow: 1px 1px 0 #14261C; }
.globe-hint {
  position: absolute; z-index: 5; left: 50%; bottom: 12px; transform: translateX(-50%);
  padding: 5px 12px; border-radius: 999px; background: rgba(255, 253, 247, .92);
  border: 1.5px solid #14261C; box-shadow: 2px 2px 0 #14261C;
  font-size: 11px; font-weight: 700; color: #14261C; white-space: nowrap; pointer-events: none;
}
.globe-credit { position: absolute; z-index: 5; left: 14px; top: 12px; font-size: 11px; font-weight: 500; color: var(--he-color-muted); background: var(--he-color-panel); border: 1.5px solid #14261C; border-radius: 999px; padding: 3px 9px; pointer-events: none; }
@media (max-width: 900px) {
  .globe-tools { right: 10px; bottom: 10px; flex-direction: row; gap: 6px; }
  .globe-zoom { width: 40px; height: 40px; }
  .globe-hint { bottom: 14px; left: 8px; transform: none; font-size: 11px; padding: 3px 8px; max-width: calc(100% - 160px); overflow: hidden; text-overflow: ellipsis; }
  .globe-credit { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  .earth-photo { transition: none; }
}
.anchor-key{position:absolute;z-index:4;transform:translate(-50%,-50%);pointer-events:none;width:24px;height:24px;border-radius:50%;background:transparent;padding:0}
.anchor-key:after{border:0}
.anchor-key:focus-visible{outline:3px solid var(--he-color-text)}
.globe-hint{width:max-content;max-width:70%;top:12px;bottom:auto;white-space:normal;text-align:center;font-size:13px;box-shadow:none}
</style>
