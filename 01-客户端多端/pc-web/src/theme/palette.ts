/**
 * 设计 Token（palette.ts）
 * 职责：读取与旧版「徒步地球」同一套设计色板（palette.json），统一导出 3D 地球、页面与状态标签用色；
 * 颜色值来自 01-客户端多端/shared/design/palette.json，保证新版山野智途延续主要视觉风格。
 */
import raw from './palette.json';

const palette = raw as Record<string, string>;
export const HE_PALETTE = {
  ...palette,
  background: palette.background || '#01030a',
  panel: palette.panel || '#050c12',
  surface: palette.surface || '#151f24',
  text: palette.text || '#f4f8f2',
  muted: palette.muted || '#a7b5aa',
  accent: palette.accent || '#b8f36b',
  border: palette.border || '#29323a',
  warning: palette.warning || '#ffd166',
  caution: palette.caution || '#ff9a62',
  danger: palette.danger || '#ff7b72',
  info: palette.info || '#65c7ff',
  routeMarker: palette.routeMarker || '#f3c763',
  onAccent: palette.onAccent || '#061006',
};

/** 风险等级对应的标签颜色，供地球锚点与页面风险徽标共用。 */
export const RISK_COLORS: Record<string, string> = {
  低: HE_PALETTE.accent,
  中: HE_PALETTE.routeMarker,
  高: HE_PALETTE.danger,
};
