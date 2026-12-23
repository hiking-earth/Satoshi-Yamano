/** 山野汽水扁平地球纹理由（alpine-globe-texture.ts）
 * 职责：程序化生成 1024×512（移动降采样 768×384）等距圆柱贴图：海洋纵向渐变 + 简化大陆色块（粗墨绿外缘）
 * + 极淡经纬网；纯 Uint8ClampedArray 计算（不依赖 DOM/Canvas API），H5 / 小程序 / App 通用且离屏缓存。
 * 边界：大陆为示意轮廓（非精确地理数据），仅用于首页可旋转地球视觉，不作为导航或地图依据。 */
import type { GlobeThemePalette } from '@/types';
export interface AlpineTexture { width: number; height: number; data: Uint8ClampedArray }

// [中心经度, 中心纬度, 经度半径, 纬度半径, 旋转角度] —— 概括各大洲轮廓的椭圆色块（视觉示意）
const LAND_BLOBS: [number, number, number, number, number][] = [
  [-100, 48, 30, 15, -12], [-92, 32, 18, 13, 8], [-82, 15, 12, 8, -18], [-74, 46, 15, 9, 14], // 北美
  [-60, -15, 12, 20, 10], [-65, -38, 7, 10, -8], // 南美
  [-42, 72, 12, 6, 0], // 格陵兰
  [14, 50, 17, 8, -6], [32, 55, 18, 9, 8], // 欧洲
  [20, 8, 18, 21, -6], [28, -12, 11, 14, 10], // 非洲
  [74, 48, 42, 15, -4], [98, 36, 26, 15, 6], [112, 28, 16, 11, -8], [79, 19, 9, 12, 0], [136, 46, 9, 7, 0], // 亚洲
  [118, -2, 12, 5, -6], [132, -5, 8, 4, 4], [101, -3, 10, 4, 8], // 东南亚群岛
  [135, -25, 13, 9, 0], [174, -42, 5, 6, -14], // 澳洲 / 新西兰
];

const cache: Record<string, AlpineTexture> = {};

function mix(a: number[], b: number[], t: number): number[] {
  const k = Math.max(0, Math.min(1, t));
  return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
}

/** 归一化经纬度是否落在简化大陆内（带低频扰动让边缘更自然） */
function isLand(lon: number, lat: number): boolean {
  if (lat < -66) return true; // 南极大陆带
  for (let i = 0; i < LAND_BLOBS.length; i++) {
    const [cx, cy, rx, ry, rot] = LAND_BLOBS[i];
    const dlon = ((lon - cx + 540) % 360) - 180;
    const x = dlon / rx;
    const y = (lat - cy) / ry;
    const ang = (rot * Math.PI) / 180;
    const xr = x * Math.cos(ang) + y * Math.sin(ang);
    const yr = -x * Math.sin(ang) + y * Math.cos(ang);
    const r = Math.sqrt(xr * xr + yr * yr);
    const wobble = 1 + 0.14 * Math.sin((lon + lat * 1.7) * 0.22) + 0.07 * Math.sin(lon * 0.47 - lat * 0.33);
    if (r < wobble) return true;
  }
  return false;
}

function hexToRgb(hex: string | undefined, fallback: number[]): number[] {
  const m = /^#?([0-9a-f]{6})$/i.exec(String(hex || '').trim());
  if (!m) return fallback;
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

/**
 * 生成并缓存扁平地球贴图（纯函数结果可跨端复用）。
 * v0.7：可选传入主题 globe 调色板（缓存键带 themeId），air-white 下用柔和海陆渐变 + 发丝级浅色陆缘由 + 白色细经纬网；
 * 不传调色板时保持原山野汽水「粗墨绿描边」贴图逐像素不变（alpine-pop 默认视觉不回归）。
 */
export function getAlpineTexture(width = 1024, height = 512, palette?: GlobeThemePalette, themeId = 'alpine-pop'): AlpineTexture {
  const key = `${themeId}:${width}x${height}`;
  if (cache[key]) return cache[key];
  const data = new Uint8ClampedArray(width * height * 4);
  const mask = new Uint8Array(width * height);
  const themed = !!palette;
  const landLight = palette ? hexToRgb(palette.landLight, [201, 239, 201]) : [216, 251, 134]; // 默认 #D8FB86 / 留白 #C9EFC9
  const landDark = palette ? hexToRgb(palette.landDark, [95, 185, 135]) : [111, 208, 106]; // 默认 #6FD06A / 留白 #5FB987
  const landEdge = palette ? hexToRgb(palette.landEdge, [168, 223, 180]) : [47, 158, 87]; // 默认 #2F9E57 粗描边 / 留白 #A8DFB4 柔和过渡
  const oceanLight = palette ? hexToRgb(palette.oceanLight, [223, 242, 255]) : [143, 224, 255]; // 默认 #8FE0FF / 留白 #DFF2FF
  const oceanDeep = palette ? hexToRgb(palette.oceanDeep, [107, 169, 221]) : [77, 183, 230]; // 默认 #4DB7E6 / 留白 #6BA9DD
  const gratColor = palette ? hexToRgb(palette.graticule, [255, 255, 255]) : [255, 253, 247];
  const gratMix = themed ? 0.3 : 0.14;
  // 第一遍：大陆遮罩
  for (let y = 0; y < height; y++) {
    const lat = 90 - ((y + 0.5) / height) * 180;
    for (let x = 0; x < width; x++) {
      const lon = ((x + 0.5) / width) * 360 - 180;
      if (isLand(lon, lat)) mask[y * width + x] = 1;
    }
  }
  // 第二遍：填色（海洋渐变 / 大陆渐变 + 3px 墨绿描边 + 淡经纬线）
  const graticule = (x: number, y: number): boolean => {
    const lon = ((x + 0.5) / width) * 360 - 180;
    const lat = 90 - ((y + 0.5) / height) * 180;
    const dLon = Math.abs(((lon + 180) % 30) - 0) < 0.01; // 占位避免 lint；下方用像素周期
    void dLon;
    const lonStep = width / 12;
    const latStep = height / 6;
    return Math.abs((x % lonStep)) < 0.9 || Math.abs((y % latStep)) < 0.9;
  };
  const edge = themed ? Math.max(1, Math.round(width / 680)) : Math.max(2, Math.round(width / 340));
  for (let y = 0; y < height; y++) {
    const lat = 90 - ((y + 0.5) / height) * 180;
    const oceanT = Math.max(0, Math.min(1, (lat + 70) / 140));
    const ocean = mix(oceanLight, oceanDeep, oceanT);
    for (let x = 0; x < width; x++) {
      const i = y * width + x;
      const o = i * 4;
      let col: number[];
      if (mask[i]) {
        // 大陆：左上偏亮右下偏深 + 粗描边（邻域 water 判定）
        let boundary = false;
        if (x >= edge && x < width - edge && y >= edge && y < height - edge) {
          boundary = !mask[i - edge] || !mask[i + edge] || !mask[i - edge * width] || !mask[i + edge * width]
            || !mask[i - edge - edge * width] || !mask[i + edge - edge * width] || !mask[i - edge + edge * width] || !mask[i + edge + edge * width];
        }
        const lon = ((x + 0.5) / width) * 360 - 180;
        const t = 0.5 + 0.28 * Math.sin(lon * 0.035) + 0.22 * (0.5 - lat / 180);
        col = mix(landLight, landDark, t);
        if (boundary) col = mix(col, landEdge, themed ? 0.6 : 0.92);
      } else {
        col = ocean;
      }
      if (graticule(x, y)) col = mix(col, gratColor, gratMix);
      data[o] = Math.round(col[0]);
      data[o + 1] = Math.round(col[1]);
      data[o + 2] = Math.round(col[2]);
      data[o + 3] = 255;
    }
  }
  const texture: AlpineTexture = { width, height, data };
  cache[key] = texture;
  return texture;
}
