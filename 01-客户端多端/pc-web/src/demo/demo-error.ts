/**
 * 演示层统一错误（demo/demo-error.ts）
 * 职责：承载后端 { error: { code, message, retryAfter? } } 语义的错误对象；
 * message 为中文（与真实 request 的 reject(Error(message)) 行为一致），
 * 附带 code/status/retryAfter 供 429 倒计时与 401 会话失效分支使用（ux-spec §2.0.1/§2.0.4）。
 */
export class DemoApiError extends Error {
  code: string;
  status: number;
  retryAfter?: number;

  constructor(status: number, code: string, message: string, retryAfter?: number) {
    super(message);
    this.name = 'DemoApiError';
    this.status = status;
    this.code = code;
    this.retryAfter = retryAfter;
  }
}