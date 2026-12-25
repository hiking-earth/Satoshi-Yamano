/**
 * HTTP 请求封装（api/http.ts）
 * 职责：统一封装 uni.request（H5 / App / 小程序 / Tauri 桌面端通用），附带 X-Client-Id、X-Client-Platform
 * 与登录 Bearer Token，统一解析 FastAPI 的 { error: { code, message } } 错误格式。
 * 接口地址：H5 同源使用相对路径；Tauri 桌面端、App、微信小程序默认访问线上域名，
 * 可用 VITE_API_BASE 覆盖；请求超时 90 秒以覆盖 DSH/LLM 推理耗时。
 * v4 演示层：DEV 且 demoEnabled() 时在 request 入口拦截为本地演示数据（VITE_DEMO=0 可关）；
 * 生产构建 import.meta.env.DEV 为 false，演示分支与演示模块被摇树移除，不参与运行。
 */
import { detectPlatform } from '@/config/platforms';
import { clearSession, getToken } from '@/store/session';
import { demoEnabled } from '@/demo/demo-panel';
import { demoRequest, demoUploadRequest, DemoApiError } from '@/demo/demo-client';
import { showNotify } from '@/components/ui/feedback';

// 401 会话失效全局提示：并发多个请求只提示一次并清 token（I02/I12），保留页面表单草稿
let lastSessionExpiredAt = 0;
function handleSessionExpired(): void {
  clearSession();
  const now = Date.now();
  if (now - lastSessionExpiredAt < 3000) return;
  lastSessionExpiredAt = now;
  showNotify('登录已过期，请重新登录', 'danger');
}

const PROD_API_BASE = 'https://shanyezhitu.nanyuai.top';

/** 解析后端地址：环境变量优先；H5 同源页面用相对路径，其余端（Tauri/App/小程序）走线上域名。 */
function resolveBaseUrl(): string {
  const fromEnv = (import.meta.env.VITE_API_BASE as string | undefined)?.trim();
  if (fromEnv) return fromEnv.replace(/\/$/, '');
  // #ifdef H5
  if (typeof window !== 'undefined' && window.location) {
    const { protocol, hostname } = window.location;
    // Tauri 打包后的 H5 运行在 tauri://localhost 或 http://tauri.localhost，需要跨域访问线上 API
    if ((protocol === 'http:' || protocol === 'https:') && hostname !== 'tauri.localhost') return '';
  }
  // #endif
  return PROD_API_BASE;
}

const BASE_URL = resolveBaseUrl();
console.info('[山野智途] 数据来源', import.meta.env.DEV && demoEnabled() ? '演示数据' : BASE_URL ? '配置的 API' : '同源 FastAPI');
const CLIENT_KEY = 'syz_client_id';

export function getClientId(): string {
  let id = String(uni.getStorageSync(CLIENT_KEY) || '');
  if (!id) {
    id = `c_${Math.random().toString(36).slice(2, 10)}${Date.now().toString(36)}`;
    uni.setStorageSync(CLIENT_KEY, id);
  }
  return id;
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE';
  data?: unknown;
}

export function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = options.method || 'GET';
  const header: Record<string, string> = {
    'Content-Type': 'application/json',
    'X-Client-Id': getClientId(),
    'X-Client-Platform': detectPlatform(),
  };
  const token = getToken();
  if (token) header.Authorization = `Bearer ${token}`;
  // 仅 DEV 生效；生产构建走真实 uni.request，演示代码不参与运行（import.meta.env.DEV 摇树）
  if (import.meta.env.DEV && demoEnabled()) {
    let userAgent = `${detectPlatform()} demo-client`;
    // #ifdef H5
    if (typeof navigator !== 'undefined') userAgent = navigator.userAgent || userAgent;
    // #endif
    return demoRequest<T>(path, options, {
      clientId: header['X-Client-Id'],
      platform: header['X-Client-Platform'],
      token,
      userAgent,
    }).catch((error: unknown) => {
      // 401 清 token 逻辑对演示层同样生效（I02/N26：页面只提示一次，由页面侧 notified401 守卫）
      if (error instanceof DemoApiError && error.status === 401 && token) {
        handleSessionExpired();
      }
      throw error;
    });
  }
  return new Promise<T>((resolve, reject) => {
    uni.request({
      url: `${BASE_URL}${path}`,
      method: method as never,
      data: options.data as never,
      header,
      timeout: 90000,
      success: (response) => {
        const status = response.statusCode || 0;
        const payload = response.data as Record<string, unknown> | null;
        if (status >= 200 && status < 300) {
          resolve(payload as unknown as T);
          return;
        }
        const error = (payload as { error?: { message?: string; code?: string; retryAfter?: number } } | null)?.error;
        if (status === 401 && token) {
          handleSessionExpired();
        }
        const wrapped = new Error(error?.message || `请求失败（HTTP ${status}）`) as Error & { code?: string; status?: number; retryAfter?: number };
        wrapped.code = error?.code;
        wrapped.status = status;
        wrapped.retryAfter = error?.retryAfter;
        reject(wrapped);
      },
      fail: (err) => {
        reject(new Error(err.errMsg?.includes('timeout') ? '请求超时，请检查网络后重试' : '网络异常，请确认后端服务已启动'));
      },
    });
  });
}

export const get = <T>(path: string) => request<T>(path, { method: 'GET' });
export const post = <T>(path: string, data: unknown) => request<T>(path, { method: 'POST', data });
export const put = <T>(path: string, data: unknown) => request<T>(path, { method: 'PUT', data });
export const del = <T>(path: string, data?: unknown) => request<T>(path, { method: 'DELETE', data });

/**
 * multipart 上传（v0.5 拍照识别 / 语音转写）：H5 用 FormData + fetch 走同源 /api 代理；
 * 微信小程序/App 用 uni.uploadFile（file 传本地临时路径）；DEV 演示模式拦截为 demoUploadRequest。
 * 媒体只在请求内传递，不做本地持久化；错误格式与 request 一致（Error 携带 code/status/retryAfter）。
 */
export function upload<T>(path: string, file: Blob | string, filename: string, fieldName = 'file', form: Record<string, string> = {}): Promise<T> {
  const token = getToken();
  if (import.meta.env.DEV && demoEnabled()) {
    let userAgent = `${detectPlatform()} demo-client`;
    // #ifdef H5
    if (typeof navigator !== 'undefined') userAgent = navigator.userAgent || userAgent;
    // #endif
    return demoUploadRequest<T>(path, { file, filename, fieldName, form }, {
      clientId: getClientId(), platform: detectPlatform(), token, userAgent,
    });
  }
  // #ifdef H5
  const formData = new FormData();
  for (const [key, value] of Object.entries(form)) {
    if (value !== undefined && value !== null && String(value) !== '') formData.append(key, String(value));
  }
  const blob = typeof file === 'string' ? new Blob([]) : file;
  formData.append(fieldName, blob, filename);
  const headers: Record<string, string> = {
    'X-Client-Id': getClientId(),
    'X-Client-Platform': detectPlatform(),
  };
  if (token) headers.Authorization = `Bearer ${token}`;
  return fetch(`${BASE_URL}${path}`, { method: 'POST', headers, body: formData }).then(async (response) => {
    let payload: Record<string, unknown> | null = null;
    try {
      payload = (await response.json()) as Record<string, unknown>;
    } catch {
      payload = null;
    }
    if (response.ok) return payload as unknown as T;
    const error = (payload as { error?: { message?: string; code?: string; retryAfter?: number } } | null)?.error;
    if (response.status === 401 && token) handleSessionExpired();
    const wrapped = new Error(error?.message || `请求失败（HTTP ${response.status}）`) as Error & { code?: string; status?: number; retryAfter?: number };
    wrapped.code = error?.code;
    wrapped.status = response.status;
    wrapped.retryAfter = error?.retryAfter;
    throw wrapped;
  }).catch((err: unknown) => {
    if (err instanceof Error && (err as { status?: number }).status) throw err;
    throw new Error('网络异常，请确认后端服务已启动后重试');
  });
  // #endif
  // #ifndef H5
  return new Promise<T>((resolve, reject) => {
    const header: Record<string, string> = { 'X-Client-Id': getClientId(), 'X-Client-Platform': detectPlatform() };
    if (token) header.Authorization = `Bearer ${token}`;
    uni.uploadFile({
      url: `${BASE_URL}${path}`,
      filePath: String(file),
      name: fieldName,
      formData: form,
      header,
      success: (response) => {
        let payload: Record<string, unknown> | null = null;
        try {
          payload = JSON.parse(response.data || '{}') as Record<string, unknown>;
        } catch {
          payload = null;
        }
        if (response.statusCode >= 200 && response.statusCode < 300) {
          resolve(payload as unknown as T);
          return;
        }
        const error = (payload as { error?: { message?: string; code?: string } } | null)?.error;
        if (response.statusCode === 401 && token) handleSessionExpired();
        const wrapped = new Error(error?.message || `请求失败（HTTP ${response.statusCode}）`) as Error & { code?: string; status?: number };
        wrapped.code = error?.code;
        wrapped.status = response.statusCode;
        reject(wrapped);
      },
      fail: () => reject(new Error('上传失败，请检查网络后重试')),
    });
  });
  // #endif
}
