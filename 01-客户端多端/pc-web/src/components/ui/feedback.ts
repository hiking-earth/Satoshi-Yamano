/**
 * 全局反馈入口（components/ui/feedback.ts）
 * 职责：为业务页提供与组件树解耦的 toast / confirm / notify 调用入口。
 * 为什么需要注册表：wot 的 useToast/useMessage 走 provide/inject，只能向下注入；
 * 业务页是 PageShell 的父级，无法直接 inject——PageShell 挂载时把实例注册进本模块栈，
 * 业务侧调用 showToast/showConfirm/showNotify 转发给「当前最上层页面」的实例。
 * 规则（ux §3.1.5）：同一时刻只有一个 toast、相同文案合并、成功 1.5s / 错误 2.5s；
 * 破坏性操作确认走 wd-message-box；PageShell 未挂载时降级 uni.showToast/uni.showModal（3a 兼容旧页面）。
 */
import type { Toast } from 'wot-design-uni/components/wd-toast/types';
import type { Message } from 'wot-design-uni/components/wd-message-box/types';

export interface FeedbackHandlers {
  toast: Toast;
  message: Message;
  notify: {
    showNotify: (options: Record<string, unknown> | string) => void;
    closeNotify: () => void;
  };
}

/** 页面栈：后挂载的页面在栈顶（navigateTo 新页覆盖旧页；返回时出栈还原） */
const handlerStack: FeedbackHandlers[] = [];

export function registerFeedback(handlers: FeedbackHandlers): void {
  handlerStack.push(handlers);
}

export function unregisterFeedback(handlers: FeedbackHandlers): void {
  const index = handlerStack.indexOf(handlers);
  if (index >= 0) handlerStack.splice(index, 1);
}

function current(): FeedbackHandlers | undefined {
  return handlerStack[handlerStack.length - 1];
}

/* —— toast：相同文案合并（展示期内重复调用直接忽略） —— */
let lastToastMsg = '';
let lastToastAt = 0;

export type ToastTone = 'success' | 'error' | 'warning' | 'info';

export function showToast(msg: string, tone: ToastTone = 'info'): void {
  const duration = tone === 'success' ? 1500 : tone === 'error' ? 2500 : 2000;
  const now = Date.now();
  if (msg === lastToastMsg && now - lastToastAt < duration) return;
  lastToastMsg = msg;
  lastToastAt = now;
  const handlers = current();
  if (handlers) {
    const iconName = tone === 'success' ? 'success' : tone === 'error' ? 'error' : tone === 'warning' ? 'warning' : 'info';
    handlers.toast.show({ msg, duration, iconName });
    return;
  }
  // PageShell 未挂载（3a 旧页面）降级：uni 原生 toast
  uni.showToast({ title: msg, icon: 'none', duration });
}

/* —— confirm：破坏性操作二次确认；取消 resolve false（0 请求，N54） —— */
export interface ConfirmOptions {
  title: string;
  msg?: string;
  confirmButtonText?: string;
  cancelButtonText?: string;
}

export function showConfirm(options: ConfirmOptions): Promise<boolean> {
  const handlers = current();
  if (handlers) {
    return handlers.message
      .confirm({
        title: options.title,
        msg: options.msg || '',
        confirmButtonText: options.confirmButtonText || '确定',
        cancelButtonText: options.cancelButtonText || '取消',
      })
      .then(() => true)
      .catch(() => false);
  }
  return new Promise((resolve) => {
    uni.showModal({
      title: options.title,
      content: options.msg || '',
      confirmText: options.confirmButtonText || '确定',
      cancelText: options.cancelButtonText || '取消',
      success: (res) => resolve(Boolean(res.confirm)),
      fail: () => resolve(false),
    });
  });
}

/* —— notify：登录过期/网络错误等全局提示（danger 语义底 + 深字） —— */
export function showNotify(message: string, type: 'danger' | 'warning' | 'success' | 'primary' = 'danger'): void {
  const handlers = current();
  if (handlers) {
    handlers.notify.showNotify({ message, type, duration: 2500 });
    return;
  }
  uni.showToast({ title: message, icon: 'none', duration: 2500 });
}