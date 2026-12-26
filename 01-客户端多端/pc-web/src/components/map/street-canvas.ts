/**
 * 主题化 2D 示意街道图渲染器（components/map/street-canvas.ts）
 * 职责：不依赖任何瓦片服务的确定性 Canvas 街道示意图——按中心经纬度、缩放 z 与主题 map 调色板绘制
 * 奶油/主题底色 + 公园绿地 + 天空蓝水系 + 橙黄主干道 / 纸白支路 + 墨绿描边 + 路名标注 + POI 圆点 + 路线锚点。
 * 边界：所有街区、水系与路名均为示意生成（不伪造真实导航数据），仅用于行前选线；界面常驻「示意地图 · 非导航用途」。
 * 坐标：经纬度线性近似（城市尺度误差可忽略），font 标注 ≥11px。
 */
import type { MapThemePalette } from '@/types';

export interface StreetMarker {
  id: string;
  name: string;
  lat: number;
  lon: number;
  selected?: boolean;
  score?: number;
}

export interface StreetView {
  lon: number;
  lat: number;
  /** 虚拟缩放 z ∈ [6.4, 18] */
  z: number;
}

export const STREET_MIN_Z = 6.4;
export const STREET_MAX_Z = 30;

/** 虚拟缩放 → 每经度像素数（城市尺度：z=10 约 50px/°，z=16.2 约 540px/°，可辨街区与路名） */
export function pxPerDeg(z: number): number {
  return 10 * Math.pow(2, (Math.max(STREET_MIN_Z, Math.min(STREET_MAX_Z, z)) - STREET_MIN_Z) * 0.62);
}

/** 高德风格 mapZoom 显示值（与需求映射一致：2.2 + (z-1)*1.55），仅作调试/比例尺参考 */
export function mapZoomOf(z: number): number {
  return 2.2 + (z - 1) * 1.55;
}

function hash2(x: number, y: number, seed = 7): number {
  let h = (x * 374761393 + y * 668265263 + seed * 2147483647) | 0;
  h = (h ^ (h >>> 13)) * 1274126177;
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}

const STREET_NAMES = ['香山路', '煤厂街', '买卖街', '林场路', '河滩路', '东坡路', '松岭路', '观景台路', '北坡街', '南坪路', '石桥街', '杨林路'];

/** 世界坐标：以中心经纬度为零点的像素偏移（北为上，x 随经度向东，y 随纬度向南） */
export function geoToScreen(lon: number, lat: number, view: StreetView, width: number, height: number): { x: number; y: number } {
  const s = pxPerDeg(view.z);
  return { x: width / 2 + (lon - view.lon) * s, y: height / 2 - (lat - view.lat) * s };
}

export function screenToGeo(x: number, y: number, view: StreetView, width: number, height: number): { lon: number; lat: number } {
  const s = pxPerDeg(view.z);
  return { lon: view.lon + (x - width / 2) / s, lat: view.lat - (y - height / 2) / s };
}

/** 估算当前比例尺：返回米数与对应像素宽度（最大不超过 110px） */
export function scaleBarOf(z: number, lat: number): { meters: number; px: number } {
  const s = pxPerDeg(z);
  const mPerPx = (111320 * Math.cos((lat * Math.PI) / 180)) / s;
  const candidates = [5000, 2000, 1000, 500, 200, 100, 50, 20];
  for (const meters of candidates) {
    const px = meters / mPerPx;
    if (px <= 110 && px >= 32) return { meters, px: Math.round(px) };
  }
  const meters = candidates[candidates.length - 1];
  return { meters, px: Math.max(18, Math.round(Math.min(110, meters / mPerPx))) };
}

function line(ctx: CanvasRenderingContext2D, x1: number, y1: number, x2: number, y2: number): void {
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
}

/** 绘制示意街区、公园与水系（先画面再画路） */
function drawLanduse(ctx: CanvasRenderingContext2D, view: StreetView, w: number, h: number, p: MapThemePalette): void {
  // LOD：低缩放（z≈6.4 覆盖上百经度）时按屏幕像素自适应街区尺寸，避免千万级网格导致掉帧
  const s = pxPerDeg(view.z);
  const step = Math.max(0.004, 26 / s);
  const cell = step * 2; // 约 2 格一个街区；高缩放约 900m
  const west = view.lon - (w / 2) / pxPerDeg(view.z);
  const east = view.lon + (w / 2) / pxPerDeg(view.z);
  const south = view.lat - (h / 2) / pxPerDeg(view.z);
  const north = view.lat + (h / 2) / pxPerDeg(view.z);
  const c0 = Math.floor(west / cell) - 1;
  const c1 = Math.ceil(east / cell) + 1;
  const r0 = Math.floor(south / cell) - 1;
  const r1 = Math.ceil(north / cell) + 1;
  for (let cx = c0; cx <= c1; cx++) {
    for (let cy = r0; cy <= r1; cy++) {
      const a = geoToScreen(cx * cell, cy * cell, view, w, h);
      const b = geoToScreen((cx + 1) * cell, (cy + 1) * cell, view, w, h);
      const x = Math.min(a.x, b.x);
      const y = Math.min(a.y, b.y);
      const rw = Math.abs(b.x - a.x);
      const rh = Math.abs(b.y - a.y);
      const rnd = hash2(cx, cy);
      if (rnd < 0.07) {
        // 公园 / 绿地
        ctx.fillStyle = p.park;
        ctx.fillRect(x + 2, y + 2, rw - 4, rh - 4);
        ctx.strokeStyle = p.roadCase;
        ctx.globalAlpha = 0.25;
        ctx.lineWidth = 1.5;
        ctx.strokeRect(x + 2, y + 2, rw - 4, rh - 4);
        ctx.globalAlpha = 1;
      } else if (rnd < 0.45) {
        // 街区纹理（略深底色，提示建成区）
        ctx.fillStyle = p.block;
        ctx.fillRect(x + 1, y + 1, rw - 2, rh - 2);
      }
    }
  }
  // 水系：一条贯穿视野的弯曲河流（示意）
  const baseLat = view.lat + 0.018;
  ctx.beginPath();
  for (let px = -20; px <= w + 20; px += 14) {
    const geo = screenToGeo(px, 0, view, w, h);
    const riverLat = baseLat + 0.006 * Math.sin((geo.lon - view.lon) * (pxPerDeg(view.z) / 140)) + 0.002 * Math.sin(geo.lon * 90);
    const pt = geoToScreen(geo.lon, riverLat, view, w, h);
    if (px === -20) ctx.moveTo(pt.x, pt.y);
    else ctx.lineTo(pt.x, pt.y);
  }
  ctx.lineCap = 'round';
  ctx.strokeStyle = p.roadCase;
  ctx.globalAlpha = 0.22;
  ctx.lineWidth = Math.max(10, pxPerDeg(view.z) * 0.006) + 4;
  ctx.stroke();
  ctx.globalAlpha = 1;
  ctx.strokeStyle = p.water;
  ctx.lineWidth = Math.max(10, pxPerDeg(view.z) * 0.006);
  ctx.stroke();
}

/** 绘制路网 + 路名标注 */
function drawRoads(ctx: CanvasRenderingContext2D, view: StreetView, w: number, h: number, p: MapThemePalette): void {
  const s = pxPerDeg(view.z);
  // 路网同样按像素密度自适应：每格至少约 26px，缩放越大展示越细的支路（示意）
  const minorStep = Math.max(0.004, 26 / s);
  const west = view.lon - (w / 2) / s;
  const east = view.lon + (w / 2) / s;
  const south = view.lat - (h / 2) / s;
  const north = view.lat + (h / 2) / s;
  const caseW = Math.max(1.2, Math.min(5, zToWidth(view.z)));

  const drawV = (lon: number, major: boolean, alt: boolean) => {
    const a = geoToScreen(lon, south, view, w, h);
    const b = geoToScreen(lon, north, view, w, h);
    ctx.strokeStyle = p.roadCase;
    ctx.lineWidth = (major ? caseW * 2.2 : caseW) + 2;
    ctx.globalAlpha = major ? 0.85 : 0.55;
    line(ctx, a.x, a.y, b.x, b.y);
    ctx.globalAlpha = 1;
    ctx.strokeStyle = major ? (alt ? p.roadMajorAlt : p.roadMajor) : p.roadMinor;
    ctx.lineWidth = major ? caseW * 2.2 : caseW;
    line(ctx, a.x, a.y, b.x, b.y);
  };
  const drawH = (lat: number, major: boolean, alt: boolean) => {
    const a = geoToScreen(west, lat, view, w, h);
    const b = geoToScreen(east, lat, view, w, h);
    ctx.strokeStyle = p.roadCase;
    ctx.lineWidth = (major ? caseW * 2.2 : caseW) + 2;
    ctx.globalAlpha = major ? 0.85 : 0.55;
    line(ctx, a.x, a.y, b.x, b.y);
    ctx.globalAlpha = 1;
    ctx.strokeStyle = major ? (alt ? p.roadMajorAlt : p.roadMajor) : p.roadMinor;
    ctx.lineWidth = major ? caseW * 2.2 : caseW;
    line(ctx, a.x, a.y, b.x, b.y);
  };

  const i0 = Math.max(-4000, Math.floor(west / minorStep) - 1);
  const i1 = Math.min(4000, Math.ceil(east / minorStep) + 1);
  for (let i = i0; i <= i1; i++) {
    const lon = i * minorStep;
    const major = Math.abs(i) % 4 === 0;
    drawV(lon, major, Math.abs(i) % 8 === 0);
  }
  const j0 = Math.max(-2000, Math.floor(south / minorStep) - 1);
  const j1 = Math.min(2000, Math.ceil(north / minorStep) + 1);
  for (let j = j0; j <= j1; j++) {
    const lat = j * minorStep;
    const major = Math.abs(j) % 4 === 0;
    drawH(lat, major, Math.abs(j) % 8 === 4);
  }
  // 路名标注（仅主干道，≥11px，带纸白/主题 halo；全部为示意街名）
  if (view.z >= 8.2) {
    ctx.font = '700 11px "PingFang SC", "Microsoft YaHei", sans-serif';
    ctx.textBaseline = 'middle';
    ctx.lineWidth = 3;
    ctx.strokeStyle = p.labelHalo;
    ctx.fillStyle = p.label;
    for (let j = j0; j <= j1; j++) {
      if (Math.abs(j) % 4 !== 0) continue;
      const name = STREET_NAMES[((j % STREET_NAMES.length) + STREET_NAMES.length) % STREET_NAMES.length];
      const pt = geoToScreen(west + (east - west) * 0.18 + (hash2(j, 3) * 0.3) * (east - west), j * minorStep, view, w, h);
      if (pt.y < 18 || pt.y > h - 40) continue;
      ctx.strokeText(name, pt.x, pt.y);
      ctx.fillText(name, pt.x, pt.y);
    }
    for (let i = i0; i <= i1; i++) {
      if (Math.abs(i) % 4 !== 0) continue;
      const name = STREET_NAMES[((i + 5) % STREET_NAMES.length + STREET_NAMES.length) % STREET_NAMES.length];
      const pt = geoToScreen(i * minorStep, north - (north - south) * 0.24 - hash2(i, 9) * 0.2 * (north - south), view, w, h);
      if (pt.x < 20 || pt.x > w - 60) continue;
      ctx.strokeText(name, pt.x, pt.y);
      ctx.fillText(name, pt.x, pt.y);
    }
  }
  // POI 圆点（示意）
  if (view.z >= 9) {
    const poiStep = Math.max(0.012, 42 / s);
    const pc0 = Math.max(-4000, Math.floor(west / poiStep) - 1);
    const pc1 = Math.min(4000, Math.ceil(east / poiStep) + 1);
    const pr0 = Math.max(-2000, Math.floor(south / poiStep) - 1);
    const pr1 = Math.min(2000, Math.ceil(north / poiStep) + 1);
    for (let cx = pc0; cx <= pc1; cx++) {
      for (let cy = pr0; cy <= pr1; cy++) {
        if (hash2(cx, cy, 11) > 0.4) continue;
        const pt = geoToScreen((cx + 0.35 + hash2(cx, cy, 3) * 0.3) * poiStep, (cy + 0.4 + hash2(cx, cy, 5) * 0.2) * poiStep, view, w, h);
        if (pt.x < 8 || pt.y < 8 || pt.x > w - 8 || pt.y > h - 24) continue;
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, 3.5, 0, Math.PI * 2);
        ctx.fillStyle = p.poi;
        ctx.fill();
        ctx.lineWidth = 1.6;
        ctx.strokeStyle = p.roadCase;
        ctx.stroke();
      }
    }
  }
}

function zToWidth(z: number): number {
  return 1.4 + Math.max(0, (z - 6.4)) * 0.32;
}

/** 绘制路线锚点（Pin + 贴纸标签：名称 + 评分）；返回命中用的屏幕坐标 */
export function drawStreetMarkers(
  ctx: CanvasRenderingContext2D, markers: StreetMarker[], view: StreetView, w: number, h: number, p: MapThemePalette,
): Array<{ id: string; x: number; y: number }> {
  const hits: Array<{ id: string; x: number; y: number }> = [];
  for (const marker of markers) {
    if (!Number.isFinite(marker.lat) || !Number.isFinite(marker.lon)) continue;
    const pt = geoToScreen(marker.lon, marker.lat, view, w, h);
    if (pt.x < -60 || pt.y < -40 || pt.x > w + 60 || pt.y > h + 40) continue;
    const selected = Boolean(marker.selected);
    // 落点 Pin：墨线圆环 + 主题色填充 + 白描边
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, selected ? 13 : 9, 0, Math.PI * 2);
    ctx.fillStyle = p.roadCase;
    ctx.fill();
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, selected ? 10 : 7, 0, Math.PI * 2);
    ctx.fillStyle = selected ? p.park : p.poi;
    ctx.fill();
    ctx.lineWidth = 2.5;
    ctx.strokeStyle = p.labelHalo;
    ctx.stroke();
    hits.push({ id: marker.id, x: pt.x, y: pt.y });
    // 低缩放（z<8.6）时锚点密集，仅给选中项画贴纸标签，避免文字互相遮挡；放大后全部显示
    if (view.z < 8.6 && !selected) continue;
    // 标签胶囊
    const label = marker.score ? `${marker.name} · ${marker.score}` : marker.name;
    ctx.font = '700 12px "PingFang SC", "Microsoft YaHei", sans-serif';
    const textW = Math.min(200, ctx.measureText(label).width);
    const bx = Math.max(8, Math.min(w - textW - 26, pt.x + 14));
    const by = Math.max(8, pt.y - 34);
    ctx.fillStyle = p.labelHalo;
    ctx.strokeStyle = p.roadCase;
    ctx.lineWidth = 2;
    const rw = textW + 16;
    ctx.beginPath();
    ctx.roundRect ? ctx.roundRect(bx, by, rw, 24, 12) : ctx.rect(bx, by, rw, 24);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = p.label;
    ctx.textBaseline = 'middle';
    ctx.fillText(label, bx + 8, by + 12.5, 190);
  }
  return hits;
}

/** 渲染一帧 2D 示意街道图（含路网、标注、锚点）；返回锚点屏幕坐标供点击命中 */
export function renderStreetMap(
  ctx: CanvasRenderingContext2D, width: number, height: number, view: StreetView, palette: MapThemePalette, markers: StreetMarker[],
): Array<{ id: string; x: number; y: number }> {
  ctx.save();
  ctx.fillStyle = palette.background;
  ctx.fillRect(0, 0, width, height);
  drawLanduse(ctx, view, width, height, palette);
  drawRoads(ctx, view, width, height, palette);
  const hits = drawStreetMarkers(ctx, markers, view, width, height, palette);
  ctx.restore();
  return hits;
}

/** 沿用街区投影，给侧边工具、比例尺和起终点标签留出空间。 */
type Point = {lon:number;lat:number}
export function fitTrack(track:Point[],w:number,h:number):StreetView {
  const x=track.map(p=>p.lon), y=track.map(p=>p.lat)
  const left=Math.min(...x),right=Math.max(...x),top=Math.max(...y),bottom=Math.min(...y)
  const scale=Math.min(Math.max(40,w-152)/Math.max(.00001,right-left),Math.max(40,h-146)/Math.max(.00001,top-bottom))
  return {lon:(left+right)/2,lat:(top+bottom)/2,z:Math.min(STREET_MAX_Z,Math.max(STREET_MIN_Z,STREET_MIN_Z+Math.log2(scale/10)/.62))}
}
export function drawTrack(ctx:CanvasRenderingContext2D,track:Point[],view:StreetView,w:number,h:number,progress:number){
  if(track.length<3 || !progress) return
  const points=track.map(p=>geoToScreen(p.lon,p.lat,view,w,h))
  ctx.save()
  ctx.lineJoin='round'
  ctx.lineCap='round'
  ctx.beginPath()
  ctx.moveTo(points[0].x,points[0].y)
  const end=progress*(points.length-1)
  for(let i=1;i<=Math.ceil(end);i++){
    const a=points[i-1],b=points[i],t=Math.min(1,end-i+1)
    ctx.lineTo(a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t)
  }
  ctx.lineWidth=9;ctx.strokeStyle='#183f32';ctx.stroke()
  ctx.lineWidth=5;ctx.strokeStyle='#b8f36b';ctx.stroke()
  const last=points[points.length-1]
  const gap=Math.hypot(last.x-points[0].x,last.y-points[0].y)
  const loop=gap<1
  points.forEach(({x,y},i)=>{
    if(loop && i===0 && progress===1) return
    if(i>end) return
    const label=i===0?'起':i===points.length-1?(loop?'起终':'终'):''
    // 免把相距很近的两个端点标成同一地点。用引线向两侧错开文字。
    if(!loop && label && gap<30){
      const dx=i===0?-17:17
      ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+dx,y-12)
      ctx.strokeStyle='#19351f';ctx.lineWidth=2;ctx.stroke()
      ctx.beginPath();ctx.arc(x,y,3,0,2*Math.PI);ctx.fillStyle='#19351f';ctx.fill()
      x+=dx;y-=12
    }
    ctx.beginPath();ctx.arc(x,y,label==='起终'?17:label?12:4,0,Math.PI*2)
    ctx.fillStyle=label==='终'?'#c14b1e':'#153f2b';ctx.fill()
    ctx.lineWidth=2;ctx.strokeStyle='#fff';ctx.stroke()
    if(label){
      ctx.fillStyle='#fff';ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold 13px sans-serif'
      ctx.fillText(label,x,y)
    }
  })
  ctx.restore()
}
