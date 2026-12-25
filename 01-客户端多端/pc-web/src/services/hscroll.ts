/**
 * 横向 chips 滚动提示（services/hscroll.ts）
 * 职责：监听所有 .chip-scroll / .sport-scroll 容器的实际溢出与滚动位置，
 * 仅在「对应方向还有内容」时加 hs-fade-left / hs-fade-right 渐隐类（右遮罩 24px），
 * 滑到末尾自动移除右遮罩、无溢出时双侧关闭；滚动条隐藏 + scroll-snap 由全局 CSS 负责。
 * 说明：仅 H5 生效（条件编译）；使用 rAF 节流 + body 子节点 MutationObserver 增量重算，避免每页重复绑定。
 */
let started = false;

function updateFades(): void {
  // #ifdef H5
  if (typeof document === 'undefined') return;
  const nodes = Array.from(document.querySelectorAll('.chip-scroll, .sport-scroll')) as HTMLElement[];
  for (const el of nodes) {
    const scrollable = el.scrollWidth > el.clientWidth + 1;
    const canLeft = scrollable && el.scrollLeft > 1;
    const canRight = scrollable && el.scrollLeft + el.clientWidth < el.scrollWidth - 1;
    el.classList.toggle('hs-fade-left', canLeft);
    el.classList.toggle('hs-fade-right', canRight);
  }
  // #endif
}

/** 挂载全局监听（幂等；只在 H5 初始化一次） */
export function initHScroll(): void {
  // #ifdef H5
  if (started || typeof window === 'undefined' || typeof document === 'undefined') return;
  started = true;
  let scheduled = false;
  const schedule = (): void => {
    if (scheduled) return;
    scheduled = true;
    window.requestAnimationFrame(() => {
      scheduled = false;
      updateFades();
    });
  };
  // 捕获阶段监听所有横向滚动，实时切换左右渐隐
  document.addEventListener('scroll', schedule, true);
  window.addEventListener('resize', schedule);
  window.addEventListener('load', schedule);
  window.addEventListener('hashchange', () => window.setTimeout(schedule, 80));
  const observe = (): void => {
    if (!document.body || typeof MutationObserver === 'undefined') return;
    // 仅监听节点增删（页面切换/数据渲染/条件分段），不监听 class 变更以免与渐隐类互相触发
    const mo = new MutationObserver(schedule);
    mo.observe(document.body, { childList: true, subtree: true });
  };
  if (document.body) observe();
  else window.addEventListener('DOMContentLoaded', observe);
  schedule();
  window.setTimeout(schedule, 300);
  // #endif
}
