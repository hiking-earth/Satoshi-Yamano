/**
 * API 客户端（api.ts）
 * 职责：统一封装同源 /api 请求、客户端标识（X-Client-Id，用于 MVP 的本地数据隔离）、
 * JSON 解析与后端错误信息提取。
 */
const CLIENT_KEY = 'shanyezhitu.clientId';

/** 获取或生成浏览器本地的匿名客户端标识（不采集设备指纹）。 */
export function getClientId(): string {
  let id = localStorage.getItem(CLIENT_KEY);
  if (!id) {
    id = `c_${Math.random().toString(36).slice(2, 10)}${Date.now().toString(36)}`;
    localStorage.setItem(CLIENT_KEY, id);
  }
  return id;
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'X-Client-Id': getClientId(),
      ...(options.headers || {}),
    },
  });
  const text = await response.text();
  let payload: unknown = null;
  try {
    payload = text ? JSON.parse(text) : null;
  } catch {
    throw new Error(`服务返回了无法解析的内容（HTTP ${response.status}）`);
  }
  if (!response.ok) {
    const message = (payload as { error?: { message?: string } } | null)?.error?.message || `请求失败（HTTP ${response.status}）`;
    throw new Error(message);
  }
  return payload as T;
}

export const post = <T>(path: string, body: unknown) => api<T>(path, { method: 'POST', body: JSON.stringify(body) });
export const patch = <T>(path: string, body: unknown) => api<T>(path, { method: 'PATCH', body: JSON.stringify(body) });
export const del = <T>(path: string) => api<T>(path, { method: 'DELETE' });
