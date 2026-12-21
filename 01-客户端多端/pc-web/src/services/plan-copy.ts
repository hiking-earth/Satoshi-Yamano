/**
 * 规划结果文案（services/plan-copy.ts）
 * 职责：根据方案数量生成一致的结果标题与空态判断，避免页面硬编码“对比三套方案”：
 * 0 套 → 空态（由页面渲染 AppEmpty）；1 套 → “方案详情”（不显示比较/切换控件）；
 * 2 套及以上 → “对比 N 套方案”。纯函数便于单元回归测试。
 */

/** 方案对比区标题：0/1 套不出现“对比”字样，2 套及以上显示真实数量 */
export function planOptionsTitle(count: number): string {
  const safeCount = Number.isFinite(Number(count)) ? Math.max(0, Math.floor(Number(count))) : 0;
  if (safeCount <= 1) return '方案详情';
  return `对比 ${safeCount} 套方案`;
}

/** 是否展示多方案对比/切换控件（仅 2 套及以上展示） */
export function shouldShowOptionComparison(count: number): boolean {
  return Number(count) >= 2;
}
