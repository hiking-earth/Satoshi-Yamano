<!-- 地图舞台（components/map/MapStage.vue）
  职责：统一相机管理「3D 扁平地球（ExploreGlobe）↔ 2D 主题化示意街道图（Canvas）」：
  - 单一虚拟缩放 z：3D 阶段 z∈[1,5.2]，过渡 5.2–6.4 交叉淡入淡出 350ms，2D 阶段 z∈[6.4,18]，缩回 z≤6.0 切回 3D；
  - 3D 阶段沿用 ExploreGlobe 的拖拽/惯性/缩放/锚点/键盘/自转；2D 阶段单指平移、双指捏合以手势中点为焦点、滚轮/双击缩放、
    右侧贴纸控件（+ / − / 3D·2D / 复位）、左下比例尺与指北针、常驻署名；
  - 落地镜头 flyTo：2.4s（起跳微后拉 → 俯冲到 z=16.2 → 回弹落定，reduced-motion 350ms 直接淡入），落定显示落点卡；
  - 动画可被用户手势打断；缩放阈值与镜头参数集中在常量区，便于调优与自动化验证（H5 暴露 window.__mapStage）。
  边界：2D 地图为示意街区（不伪造真实导航数据），常驻「示意地图 · 非导航用途 · 数据 © OpenStreetMap contributors」。 -->
<template>
  <view class="map-stage" :class="{ 'is-map': showMap, 'is-flying': flying }" @wheel.prevent="onWheel3d">
    <!-- 3D 地球层（2D 模式下卸载以暂停球体 rAF） -->
    <view v-if="!showMap" class="stage3d" :class="{ faded: fadeOut }">
      <ExploreGlobe
        ref="globeRef"
        v-if="globeReady"
        :routes="globeRoutes"
        :selected-id="selectedId"
        :max-diameter="960" :zoom-level="z3d"
        @select="onGlobeSelect"
        @zoom="onGlobeZoom"
        @zoom-max="enterMap"
        @center="onGlobeCenter"
      />
    </view>

    <!-- 2D 街道图层（H5 原生 canvas；小程序降级提示，由 uni 地图/3D 球承接） -->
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
      <view class="street-mp">
        <text class="street-mp-title">{{ mapHintTitle }}</text>
        <text class="street-mp-desc">当前端使用 3D 地球选点；放大后的街道图在 H5 / 桌面端完整可用。</text>
      </view>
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
      <view class="map-ctrl map-toggle" role="button" data-kbd-own="true" tabindex="0" :aria-label="showMap ? '返回 3D 地球' : '切换到 2D 街道图'" @click="toggleMode" @keydown.enter.prevent="toggleMode">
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
    <text class="map-credit">{{ showMap ? '示意地图 · 非导航用途 · 数据 © OpenStreetMap contributors' : '扁平示意地球 · 非精确地图' }}</text>

    <!-- 落点卡（桌面右下浮卡 / 移动底部 Sheet） -->
    <view v-if="landing" class="landing-card" role="dialog" aria-label="落点信息">
      <view class="landing-head">
        <view class="landing-pin" aria-hidden="true"><UniIcons type="location" size="16" color="currentColor" /></view>
        <view class="landing-title-wrap">
          <text class="landing-name">{{ landing.name }}</text>
          <text class="landing-sub">落点 · {{ landing.score ? '匹配分 ' + landing.score + '/100' : '行前选线示意' }}</text>
        </view>
        <view class="landing-close" role="button" tabindex="0" aria-label="关闭落点卡" @click="landing = null" @keydown.enter.prevent="landing = null"><UniIcons type="closeempty" size="14" color="currentColor" /></view>
      </view>
      <text class="landing-note">等待天气或官方开放状态确认前，请把此落点当作示意参考；出发前向属地管理方与气象部门复核。</text>
      <view class="landing-actions">
        <AppButton variant="primary" size="sm" icon="map-pin" :disabled="!landing.routeId" @click="openDetail">查看路线详情</AppButton>
        <AppButton variant="ghost" size="sm" icon="paperplane" :disabled="!landing.routeId" @click="planWith">用这条路规划</AppButton>
        <AppButton variant="ghost" size="sm" icon="star" :loading="saving" :disabled="!landing.routeId" @click="saveToMyRoutes">收录到我的路线</AppButton>
        <AppButton variant="text" size="sm" icon="undo" @click="go3d(true)">返回地球</AppButton>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import ExploreGlobe from '@/components/globe/ExploreGlobe.vue';
import AppButton from '@/components/ui/AppButton.vue';
import { showConfirm, showToast } from '@/components/ui/feedback';
import { createMyRoute } from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import { currentTheme } from '@/store/theme';
import {
  drawStreetMarkers, geoToScreen, mapZoomOf, pxPerDeg, renderStreetMap, scaleBarOf, screenToGeo,
  STREET_MAX_Z, STREET_MIN_Z, type StreetMarker, type StreetView,
} from './street-canvas';

const props = withDefaults(defineProps<{
  markers?: StreetMarker[];
  selectedId?: string;
}>(), { markers: () => [], selectedId: '' });
const emit = defineEmits<{ (e: 'select', id: string): void; (e: 'landing', payload: { routeId: string; name: string }): void }>();

/* —— 镜头与缩放常量（调优与自动化验证依据） —— */
const Z_3D_MIN = 1;
const Z_3D_MAX = 5.2;
const Z_SWITCH_IN = 6.4; // 放大超过此值进入 2D
const Z_SWITCH_OUT = 6.0; // 缩回 ≤ 此值回到 3D（回差防抖）
const Z_LANDING = 16.2; // 落地镜头目标缩放
const FLY_MS = 2400; // 落地镜头总时长
const BACK_MS = 1200; // 反向飞回 3D 时长
const REDUCED_FLY_MS = 350;

const hostId = 'map-host-' + Math.random().toString(36).slice(2, 8);
const canvasId = 'street-' + Math.random().toString(36).slice(2, 8);
const globeRef = ref<unknown>(null);
const globeReady = ref(true);
const showMap = ref(false);
const fadeOut = ref(false);
const flying = ref(false);
const saving = ref(false);
const z3d = ref(1);
const zMap = ref(8);
const center = reactive({ lon: 108, lat: 30 });
const size = reactive({ w: 640, h: 360 });
const landing = ref<{ routeId: string; name: string; score?: number; lat: number; lon: number } | null>(null);

const radius = computed(() => Math.sqrt((center.lon - 108) ** 2 + (center.lat - 30) ** 2));
const mapHintTitle = computed(() => (radius.value > 20 ? '已放大地图视野' : '附近示意街区'));
const scale = computed(() => scaleBarOf(zMap.value, center.lat));
const globeRoutes = computed(() => props.markers
  .filter((m) => Number.isFinite(m.lat) && Number.isFinite(m.lon))
  .map((m) => ({ id: m.id, center: [m.lon, m.lat] as [number, number], risk: undefined })));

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
  const marker = props.markers.find((m) => m.id === id);
  if (marker) flyTo({ routeId: marker.id, name: marker.name, score: marker.score, lat: marker.lat, lon: marker.lon });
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
    z3d.value = clamp(1.6, Z_3D_MIN, Z_3D_MAX);
    globeReady.value = false;
    nextTick(() => { globeReady.value = true; });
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
  if (showMap.value) go3d(true); else enterMap();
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

function drawMapFrame(): void {
  if (!ctx2d || !canvasEl) return;
  ctx2d.setTransform(dpr, 0, 0, dpr, 0, 0);
  hits = renderStreetMap(ctx2d, size.w, size.h, view(), palette(), []);
  // 路线锚点单独绘制（不与路网标注混在一起，便于选中态命中）
  hits = drawStreetMarkers(ctx2d, props.markers.map((m) => ({ ...m, selected: m.id === props.selectedId })), view(), size.w, size.h, palette());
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
        const marker = props.markers.find((m) => m.id === hit.id);
        if (marker) flyTo({ routeId: marker.id, name: marker.name, score: marker.score, lat: marker.lat, lon: marker.lon });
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
  landing.value = null;
  if (showMap.value) {
    const target = props.markers.find((m) => m.id === props.selectedId) || props.markers[0];
    if (target) { center.lon = target.lon; center.lat = target.lat; }
    zMap.value = 8.6;
    requestDraw();
    return;
  }
  const globe = globeRef.value as { setView?: (lon: number, lat: number, z: number) => void } | null;
  z3d.value = 1;
  globe?.setView?.(105, 28, 1);
}

/* —— 落地镜头 flyTo —— */
let flightInterrupted = false;
interface FlyTarget { routeId: string; name: string; score?: number; lat: number; lon: number }
function cancelFlight(): void {
  if (rafFlight) cancelFrame(rafFlight);
  rafFlight = 0;
  flying.value = false;
}
function flyTo(target: FlyTarget): void {
  if (!Number.isFinite(target.lat) || !Number.isFinite(target.lon)) return;
  cancelFlight();
  flightInterrupted = false;
  const reduced = reduceMotion();
  if (reduced) {
    showMap.value = true;
    zMap.value = Z_LANDING;
    center.lon = target.lon; center.lat = target.lat;
    landing.value = { ...target };
    nextTick(() => { setupCanvas(); });
    emit('landing', { routeId: target.routeId, name: target.name });
    return;
  }
  const from3d = !showMap.value;
  const startZ = from3d ? z3d.value : zMap.value;
  const startLon = from3d ? center.lon : center.lon;
  const startLat = from3d ? center.lat : center.lat;
  const startTime = Date.now();
  flying.value = true;
  landing.value = null;
  const duration = FLY_MS;
  const tick = () => {
    if (disposed || flightInterrupted) { flying.value = false; return; }
    const t = Math.min(1, (Date.now() - startTime) / duration);
    if (t < 0.12) {
      // 0–12% 起跳前轻微后拉并开始倾斜
      if (from3d && !showMap.value) {
        z3d.value = clamp(startZ - 0.15 * (t / 0.12), Z_3D_MIN, Z_3D_MAX);
      } else {
        zMap.value = clamp(startZ - 0.15 * (t / 0.12), STREET_MIN_Z, STREET_MAX_Z);
      }
    } else if (t < 0.82) {
      const p = easeInOutCubic((t - 0.12) / 0.70);
      const targetZ = lerp(startZ, Z_LANDING, p);
      center.lon = lerp(startLon, target.lon, p);
      center.lat = lerp(startLat, target.lat, p);
      if (targetZ >= Z_SWITCH_OUT) {
        if (!showMap.value) { showMap.value = true; zMap.value = Z_SWITCH_IN; nextTick(() => setupCanvas()); }
        zMap.value = Math.max(Z_SWITCH_IN, targetZ);
        z3d.value = Z_3D_MAX;
        drawMapFrame();
      } else {
        z3d.value = clamp(targetZ, Z_3D_MIN, Z_3D_MAX);
      }
    } else {
      // 82–100% 回弹落定：z 16.2-0.15 → 16.2
      const p = easeInOutCubic((t - 0.82) / 0.18);
      zMap.value = lerp(Z_LANDING - 0.15, Z_LANDING, p);
      center.lon = target.lon; center.lat = target.lat;
      drawMapFrame();
    }
    if (t >= 1) {
      flying.value = false;
      showMap.value = true;
      zMap.value = Z_LANDING;
      center.lon = target.lon; center.lat = target.lat;
      landing.value = { ...target };
      nextTick(() => { setupCanvas(); drawMapFrame(); });
      emit('landing', { routeId: target.routeId, name: target.name });
      return;
    }
    rafFlight = frame(tick);
  };
  rafFlight = frame(tick);
}

/* —— 落点卡操作 —— */
async function openDetail(): Promise<void> {
  if (!landing.value?.routeId) return;
  navigateSafe(withQuery('/pages/route/detail', { id: landing.value.routeId }));
}
function planWith(): void {
  if (!landing.value?.routeId) return;
  navigateSafe(withQuery('/pages/plan/plan', { routeName: landing.value.name }));
}
async function saveToMyRoutes(): Promise<void> {
  const target = landing.value;
  if (!target || !target.routeId || saving.value) return;
  saving.value = true;
  try {
    await createMyRoute({
      source: 'favorite', libraryRouteId: target.routeId, title: target.name,
      score: target.score || 0, lat: target.lat, lon: target.lon, activity: '',
    });
    showToast('已收录到「我的路线 · 收藏」', 'success');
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

watch(() => props.selectedId, () => { if (showMap.value) requestDraw(); });
watch(() => props.markers, () => {
  if (showMap.value) requestDraw();
}, { deep: true });
watch(() => currentTheme().id, () => { if (showMap.value) requestDraw(); });
watch(showMap, (isMap) => {
  if (isMap) nextTick(() => { setupCanvas(); requestDraw(); });
  else { unbindCanvas(); canvasEl = null; ctx2d = null; hits = []; syncGlobeView(); }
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
.stage3d :deep(.globe-tools), .stage3d :deep(.globe-hint), .stage3d :deep(.globe-credit) { display: none !important; }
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

.map-scale { position: absolute; z-index: 7; left: 12px; bottom: 12px; display: flex; align-items: flex-end; gap: 10px; pointer-events: none; }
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

.landing-card {
  position: absolute; z-index: 9; right: 14px; bottom: 44px; width: min(340px, calc(100% - 28px));
  background: var(--he-color-panel); border: 2px solid var(--he-color-border); border-radius: 22px;
  box-shadow: 5px 5px 0 var(--pop-ink); padding: 12px 14px; display: flex; flex-direction: column; gap: 8px;
  animation: landing-in 260ms var(--pop-enter, ease-out) both;
}
.landing-head { display: flex; align-items: center; gap: 8px; }
.landing-pin { width: 32px; height: 32px; border-radius: 50%; background: var(--he-color-caution); color: var(--he-color-on-accent); border: 2px solid var(--he-color-border); display: grid; place-items: center; flex: none; }
.landing-title-wrap { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.landing-name { font-size: 15px; font-weight: 800; color: var(--he-color-text); overflow-wrap: anywhere; }
.landing-sub { font-size: 12px; color: var(--he-color-muted); font-weight: 600; }
.landing-close { width: 32px; height: 32px; border-radius: 50%; display: grid; place-items: center; border: 1.5px solid var(--he-color-border); background: var(--he-color-surface); color: var(--he-color-text); cursor: pointer; }
.landing-note { font-size: 12px; line-height: 1.6; color: var(--he-color-muted); }
.landing-actions { display: flex; flex-wrap: wrap; gap: 6px; }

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
</style>
