/**
 * wot-design-uni skeleton 类型垫片（types/wot/skeleton.ts）
 * 见 types/wot/index.ts 顶部说明：仅用于类型检查重定向，运行时由 Vite 解析真实模块。
 */
export type SkeletonRowColObj = {
  type?: 'rect' | 'circle' | 'text';
  size?: string | number;
  width?: string | number;
  height?: string | number;
  margin?: string | number;
  marginLeft?: string | number;
  marginRight?: string | number;
  borderRadius?: string | number;
  background?: string;
  backgroundColor?: string;
  [key: string]: unknown;
};
export type SkeletonRowCol = number | SkeletonRowColObj | Array<SkeletonRowColObj>;