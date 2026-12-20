/**
 * wot-design-uni toast 类型垫片（types/wot/toast.ts）
 * 见 types/wot/index.ts 顶部说明：仅用于类型检查重定向，运行时由 Vite 解析真实模块。
 */
export interface ToastOptions {
  msg?: string;
  duration?: number;
  iconName?: 'success' | 'error' | 'warning' | 'loading' | 'info';
  position?: 'top' | 'middle-top' | 'middle' | 'bottom';
  cover?: boolean;
  show?: boolean;
  selector?: string;
  zIndex?: number;
  [key: string]: unknown;
}
export interface Toast {
  show(options: ToastOptions | string): void;
  loading(options: ToastOptions | string): void;
  success(options: ToastOptions | string): void;
  error(options: ToastOptions | string): void;
  warning(options: ToastOptions | string): void;
  info(options: ToastOptions | string): void;
  close(): void;
}