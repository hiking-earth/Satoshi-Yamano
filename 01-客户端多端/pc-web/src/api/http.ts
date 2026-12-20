/**
 * HTTP 请求封装（api/http.ts）
 * 职责：统一封装 uni.request（H5 / App / 小程序通用），附带 X-Client-Id、X-Client-Platform
 * 与登录 Bearer Token，统一解析 FastAPI 的 { error: { code, message } } 错误格式。
 */
import { detectPlatform } from '@/config/platforms';
import { clearSession, getToken } from '@/store/session';

const BASE_URL = (import.meta.env.VITE_API_BASE as string | undefined) || '';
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
  return new Promise<T>((resolve, reject) => {
    uni.request({
      url: `${BASE_URL}${path}`,
      method: method as never,
      data: options.data as never,
      header,
      timeout: 20000,
      success: (response) => {
        const status = response.statusCode || 0;
        const payload = response.data as Record<string, unknown> | null;
        if (status >= 200 && status < 300) {
          resolve(payload as unknown as T);
          return;
        }
        const error = (payload as { error?: { message?: string; code?: string } } | null)?.error;
        if (status === 401 && token) {
          // 登录失效：清理本地会话，页面下次操作会提示重新登录
          clearSession();
        }
        reject(new Error(error?.message || `请求失败（HTTP ${status}）`));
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
