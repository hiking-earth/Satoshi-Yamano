/**
 * wot-design-uni message-box 类型垫片（types/wot/message.ts）
 * 见 types/wot/index.ts 顶部说明：仅用于类型检查重定向，运行时由 Vite 解析真实模块。
 */
export interface MessageOptions {
  title?: string;
  msg?: string;
  type?: 'alert' | 'confirm' | 'prompt';
  showCancelButton?: boolean;
  confirmButtonText?: string;
  cancelButtonText?: string;
  closeOnClickModal?: boolean;
  selector?: string;
  zIndex?: number;
  [key: string]: unknown;
}
export interface MessageResult {
  action: 'confirm' | 'cancel' | 'modal';
  value?: string;
}
export interface Message {
  show(options: MessageOptions | string): Promise<MessageResult>;
  alert(options: MessageOptions | string): Promise<MessageResult>;
  confirm(options: MessageOptions | string): Promise<MessageResult>;
  prompt(options: MessageOptions | string): Promise<MessageResult>;
  close(): void;
}