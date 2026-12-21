/**
 * 弹层焦点管理（components/ui/popup-focus.ts）
 * 职责：AppSheet/AppModal 的 H5 焦点管理（ux §3.1.4，I11/N58）：
 * 打开记录触发元素并把焦点移入首个可交互字段、Tab 循环锁定在弹层内、Esc 请求关闭、
 * 关闭后焦点还原到触发按钮。全部 DOM 代码包 #ifdef H5；
 * 小程序/App 无 DOM 焦点管理，降级为「打开时首个输入 auto-focus（由页面传入）、关闭不还原」（N32）。
 */

const FOCUSABLE = 'input, textarea, select, button, a[href], [role="button"]:not([aria-disabled="true"]), [role="tab"], [role="checkbox"], [tabindex]:not([tabindex="-1"])';

/** 记录当前焦点元素（H5 返回 activeElement；其他端返回 null） */
export function captureFocus(): unknown {
  // #ifdef H5
  return typeof document !== 'undefined' ? document.activeElement : null;
  // #endif
  // #ifndef H5
  return null;
  // #endif
}

/** 焦点移入弹层内首个可交互字段 */
export function focusFirst(root: unknown): void {
  // #ifdef H5
  try {
    const el = root as HTMLElement | null;
    if (!el || !el.querySelector) return;
    // 优先聚焦内容区首个输入控件；无输入时再落到关闭按钮/首个可聚焦元素
    const body = el.querySelector('.app-modal-body, .app-sheet-body');
    const target = (body?.querySelector('input, textarea, select') || el.querySelector(FOCUSABLE)) as HTMLElement | null;
    target?.focus?.();
  } catch {
    // DOM 不可用时静默降级
  }
  // #endif
  void root;
}

/**
 * 安装焦点陷阱 + Esc 监听；返回卸载函数。
 * Tab 在弹层内循环（首尾相接）；Esc 调 onRequestClose（内部做脏检查）。
 */
export function installFocusTrap(root: unknown, onRequestClose: () => void): () => void {
  // #ifdef H5
  const el = root as HTMLElement | null;
  if (!el || typeof document === 'undefined') return () => undefined;
  const handler = (event: KeyboardEvent) => {
    if (event.key === 'Escape') {
      event.stopPropagation();
      onRequestClose();
      return;
    }
    if (event.key !== 'Tab') return;
    const focusables = Array.from(el.querySelectorAll(FOCUSABLE)).filter(
      (node) => (node as HTMLElement).offsetParent !== null || node === document.activeElement,
    ) as HTMLElement[];
    if (!focusables.length) return;
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    const active = document.activeElement as HTMLElement | null;
    if (event.shiftKey && (active === first || !el.contains(active))) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && (active === last || !el.contains(active))) {
      event.preventDefault();
      first.focus();
    }
  };
  document.addEventListener('keydown', handler, true);
  return () => document.removeEventListener('keydown', handler, true);
  // #endif
  // #ifndef H5
  void root;
  void onRequestClose;
  return () => undefined;
  // #endif
}

/** 关闭后焦点还原到触发元素 */
export function restoreFocus(saved: unknown): void {
  // #ifdef H5
  try {
    (saved as HTMLElement | null)?.focus?.();
  } catch {
    // 元素可能已被销毁，忽略
  }
  // #endif
  void saved;
}