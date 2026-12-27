/** 用主题底色和淡网格绘制路线锚点，只标注档案中的位置，不生成道路或地标。 */
import type { MapThemePalette } from '@/types';

export interface StreetMarker {
  id: string;
  name: string;
  region?: string;
  count?: number;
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
export const STREET_MAX_Z = 29;

/** 虚拟缩放 → 每经度像素数（城市尺度：z=10 约 50px/°，z=16.2 约 540px/°，可辨街区与路名） */
export function pxPerDeg(z: number): number {
  return 10 * Math.pow(2, (Math.max(STREET_MIN_Z, Math.min(STREET_MAX_Z, z)) - STREET_MIN_Z) * 0.62);
}

/** 高德风格 mapZoom 显示值（与需求映射一致：2.2 + (z-1)*1.55），仅作调试/比例尺参考 */
export function mapZoomOf(z: number): number {
  return 2.2 + (z - 1) * 1.55;
}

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

/** 渲染一帧 2D 示意街道图（仅参考网格与锚点）；返回锚点屏幕坐标供点击命中 */
export function renderStreetMap(
  ctx: CanvasRenderingContext2D, width: number, height: number, view: StreetView, palette: MapThemePalette, markers: StreetMarker[],
): Array<{ id: string; x: number; y: number }> {
  ctx.save();
  ctx.fillStyle = palette.background;
  ctx.fillRect(0, 0, width, height);
  ctx.save()
  ctx.globalAlpha = 0.07
  ctx.strokeStyle = palette.label
  const unit = pxPerDeg(view.z)
  const step = unit * 2 ** Math.ceil(Math.log2(56 / unit))
  const origin = geoToScreen(0, 0, view, width, height)
  for(let x=origin.x%step;x<width;x+=step) line(ctx,x,0,x,height)
  for(let y=origin.y%step;y<height;y+=step) line(ctx,0,y,width,y)
  ctx.restore()
  const hits = drawStreetMarkers(ctx, markers, view, width, height, palette);
  ctx.restore();
  return hits;
}
