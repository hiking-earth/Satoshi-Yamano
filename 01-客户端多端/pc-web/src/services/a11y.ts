/**
 * 键盘无障碍补强（services/a11y.ts）
 * 职责（仅 H5）：
 * ① 为自定义 role=button/link/tab/checkbox/switch 元素提供 Enter / Space 激活（阻止 Space 滚动页面）；
 * ② 为 wot-design-uni 内部不可聚焦控件补上键盘语义：密码显隐图标 .wd-input__icon、
 *    清除图标 .wd-input__clear、分段控件 .wd-segmented__item（role=tab/tabindex/aria-label），
 *    并用 MutationObserver 同步动态渲染的控件与 aria-selected 状态；
 * ③ 不替代各组件自身的显式 tabindex / role / keydown 处理，作为兜底保证所有交互可键盘到达。
 */
const INTERACTIVE_ROLES = new Set(['button', 'link', 'tab', 'checkbox', 'switch']);

function activateFromKeyboard(event: KeyboardEvent): void {
  if (event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.key !== 'Enter' && event.key !== ' ') return;
  const target = event.target as HTMLElement | null;
  if (!target || typeof target.closest !== 'function') return;
  // 原生控件与自身已显式处理键盘事件的控件不重复触发（仅看元素自身，避免卡内子控件被祖先属性屏蔽）
  if (target.closest('input, textarea, select, button, a')) return;
  if (target.getAttribute('data-kbd-own') === 'true') return;
  const role = target.getAttribute('role') || '';
  if (!INTERACTIVE_ROLES.has(role)) return;
  if (target.getAttribute('aria-disabled') === 'true') return;
  event.preventDefault();
  target.click();
}

function enhanceWotControls(root: ParentNode): void {
  // 密码显隐 / 输入框清除等 wd-input 后缀图标（uni-view 绑定 @click）
  root.querySelectorAll('.wd-input__icon, .wd-input__clear').forEach((node) => {
    const el = node as HTMLElement;
    if (!el.hasAttribute('role')) el.setAttribute('role', 'button');
    if (!el.hasAttribute('tabindex')) el.setAttribute('tabindex', '0');
    if (!el.hasAttribute('aria-label')) {
      const label = el.classList.contains('wd-input__icon') ? '切换密码显示' : '清除输入内容';
      el.setAttribute('aria-label', label);
    }
  });
  // 分段控件（徒步/越野跑等）：每个分段可 Tab 聚焦并回车/空格触发
  root.querySelectorAll('.wd-segmented__item').forEach((node) => {
    const el = node as HTMLElement;
    if (!el.hasAttribute('role')) el.setAttribute('role', 'tab');
    if (!el.hasAttribute('tabindex')) el.setAttribute('tabindex', '0');
    const active = el.classList.contains('is-active');
    if (el.getAttribute('aria-selected') !== String(active)) el.setAttribute('aria-selected', String(active));
    if (!el.hasAttribute('aria-label')) el.setAttribute('aria-label', (el.textContent || '').trim() || '分段选项');
  });
  // 清除按钮等 role=button 但缺少 tabindex 的自定义元素统一补齐
  root.querySelectorAll('[role="button"]:not([tabindex]), [role="tab"]:not([tabindex]), [role="checkbox"]:not([tabindex])').forEach((node) => {
    const el = node as HTMLElement;
    // 跳过弹层遮罩等纯装饰节点
    if (el.getAttribute('aria-hidden') === 'true') return;
    el.setAttribute('tabindex', el.getAttribute('aria-disabled') === 'true' ? '-1' : '0');
  });
}

/** 安装键盘增强与 wot 内部控件语义补强（仅 H5 生效） */
export function installKeyboardATools(): void {
  // #ifdef H5
  if (typeof document === 'undefined') return;
  if ((window as unknown as { __syzA11yInstalled?: boolean }).__syzA11yInstalled) return;
  (window as unknown as { __syzA11yInstalled?: boolean }).__syzA11yInstalled = true;
  // 冒泡阶段监听：组件自身带 @keydown.prevent 的控件会先处理，并通过 data-kbd-own 标记跳过，避免重复触发
  document.addEventListener('keydown', activateFromKeyboard);
  const run = () => { if (document.body) enhanceWotControls(document.body); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run);
  else setTimeout(run, 0);
  // 动态页面/弹窗/条件渲染后同步补齐
  const observer = new MutationObserver(() => {
    // 合并同一帧多次 DOM 变更为一次扫描
    if ((window as unknown as { __syzA11yQueued?: boolean }).__syzA11yQueued) return;
    (window as unknown as { __syzA11yQueued?: boolean }).__syzA11yQueued = true;
    setTimeout(() => {
      (window as unknown as { __syzA11yQueued?: boolean }).__syzA11yQueued = false;
      run();
    }, 0);
  });
  if (document.body) observer.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
  else document.addEventListener('DOMContentLoaded', () => observer.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] }));
  // #endif
}
