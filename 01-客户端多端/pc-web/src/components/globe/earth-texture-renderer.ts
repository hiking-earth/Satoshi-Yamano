import type { GlobeThemePalette } from '@/types';
import { getAlpineTexture } from './alpine-globe-texture';

// H5 复用项目内置的索引色地球贴图。其他平台保留原渲染路径。
// #ifdef H5
import atlas from './earth-texture.json'
let pixels: Uint8ClampedArray | undefined
function earthPixels() {
  if (!pixels) {
    const indices = atob(atlas.indices)
    pixels = new Uint8ClampedArray(indices.length * 4)
    for (let i=0; i<indices.length; i++) {
      const offset=indices.charCodeAt(i)*3
      for (let c=0;c<3;c++) pixels[i*4+c]=atlas.palette[offset+c]
      pixels[i*4+3]=255
    }
  }
  return {width:atlas.width,height:atlas.height,data:pixels}
}
// #endif

/** 逆正交投影逐像素采样扁平地球贴图；longitude/latitude 为球心经纬度 */
export function renderEarth(size: number, longitude: number, latitude: number, palette?: GlobeThemePalette, themeId = 'alpine-pop') {
  // 主题调色板：air-white 用柔和浅色贴图；未传时沿用山野汽水贴图（不回归）
  const tex =
    // #ifdef H5
    typeof atob === 'function' ? earthPixels() :
    // #endif
    size <= 400 ? getAlpineTexture(768, 384, palette, themeId) : getAlpineTexture(1024, 512, palette, themeId);
  const tw = tex.width;
  const th = tex.height;
  const td = tex.data;
  const data = new Uint8ClampedArray(size * size * 4);
  const half = size / 2;
  const rad = Math.PI / 180;
  const phi = latitude * rad;
  const sp = Math.sin(phi);
  const cp = Math.cos(phi);
  const lon0 = longitude * rad;
  for (let y = 0; y < size; y++) {
    const ny = (half - y - 0.5) / half;
    for (let x = 0; x < size; x++) {
      const nx = (x + 0.5 - half) / half;
      const d = nx * nx + ny * ny;
      if (d > 1) continue; // 球外透明：由舞台负责云朵/太阳/山丘
      const nz = Math.sqrt(1 - d);
      const lat = Math.asin(Math.max(-1, Math.min(1, ny * cp + nz * sp)));
      const lon = lon0 + Math.atan2(nx, nz * cp - ny * sp);
      // 等距圆柱映射 + 经度环绕
      const u = ((lon / (2 * Math.PI) + 0.5) % 1 + 1) % 1;
      const v = 0.5 - lat / Math.PI;
      const tx = Math.min(tw - 1, Math.floor(u * tw));
      const ty = Math.max(0, Math.min(th - 1, Math.floor(v * th)));
      const to = (ty * tw + tx) * 4;
      let r = td[to];
      let g = td[to + 1];
      let b = td[to + 2];
      // 左上白色高光椭圆（22% 白），不改变大陆形状
      const hx = (nx + 0.36) / 0.55;
      const hy = (ny - 0.42) / 0.28;
      const hl = Math.max(0, 1 - (hx * hx + hy * hy));
      if (hl > 0) {
        const a = hl * 0.22;
        r = r + (255 - r) * a;
        g = g + (255 - g) * a;
        b = b + (255 - b) * a;
      }
      const o = (y * size + x) * 4;
      // 球面法线与左上光源的简化漫反射，边缘降低亮度并保留海洋色。
      const light = .76 + .23 * nz + .075 * (ny - nx);
      data[o] = r * light;
      data[o + 1] = g * light;
      data[o + 2] = b * light + 9 * (1 - nz);
      // 1px 边缘抗锯齿：半径用像素距离
      data[o + 3] = Math.min(255, Math.max(0, (1 - Math.sqrt(d)) * half * 255));
    }
  }
  return data;
}
