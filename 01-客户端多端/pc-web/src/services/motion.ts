/** 跨页只保留上次的导航位置和已访问标记，不保存用户信息。 */
const visited = new Set<string>();
let previous = '';
export function pageMotion(key: string) {
  const first = !visited.has(key);
  const returning = previous === 'detail';
  visited.add(key);
  previous = key;
  return { 'first-visit': first, 'return-view': returning, 'detail-view': key === 'detail' };
}

export function motionOff() {
  // #ifdef H5
  return document.hidden || window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  // #endif
  return false;
}

let lastTab = '';
export function moveSelection(root: HTMLElement, current: string) {
  // #ifdef H5
  const before = lastTab;
  lastTab = current;
  if (!before || before === current || motionOff()) return;
  const from = root.querySelector<HTMLElement>('[data-tab="' + before + '"]');
  const to = root.querySelector<HTMLElement>('.nav-item.on');
  if (!from || !to?.animate) return;
  // 仅移动背景，文字和焦点始终固定在目标标签。
  const a = from.getBoundingClientRect(), b = to.getBoundingClientRect();
  const slider = to.querySelector<HTMLElement>('.nav-slider');
  if (slider && b.width) slider.animate([
    { transform: 'translateX(' + (a.left - b.left) + 'px) scaleX(' + a.width / b.width + ')' },
    { transform: 'none' }
  ], { duration: 280, easing: 'cubic-bezier(.16,1,.3,1)' });
  // #endif
}
