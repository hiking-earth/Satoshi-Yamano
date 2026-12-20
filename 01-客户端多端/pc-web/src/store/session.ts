/**
 * 会话状态（session.ts）
 * 职责：在本地存储与响应式状态之间同步登录令牌、用户信息与当前会话；
 * 多端统一使用 Bearer Token（由 FastAPI 签发，PyJWT 校验），匿名访问使用 X-Client-Id。
 */
import { reactive } from 'vue';
import type { AuthResponse, SessionInfo, User } from '@/types';

const TOKEN_KEY = 'syz_token';
const AUTH_KEY = 'syz_auth_user';

export const session = reactive<{
  token: string;
  user: User | null;
  info: SessionInfo | null;
  ready: boolean;
}>({
  token: '',
  user: null,
  info: null,
  ready: false,
});

export function restoreSession(): void {
  try {
    const token = String(uni.getStorageSync(TOKEN_KEY) || '');
    const cached = uni.getStorageSync(AUTH_KEY);
    if (token) {
      session.token = token;
      if (cached) {
        const parsed = typeof cached === 'string' ? JSON.parse(cached) : cached;
        session.user = parsed.user || null;
        session.info = parsed.session || null;
      }
    }
  } catch {
    // 缓存损坏时忽略并视为未登录
  } finally {
    session.ready = true;
  }
}

export function setSession(payload: AuthResponse): void {
  session.token = payload.token;
  session.user = payload.user;
  session.info = payload.session;
  session.ready = true;
  uni.setStorageSync(TOKEN_KEY, payload.token);
  uni.setStorageSync(AUTH_KEY, JSON.stringify({ user: payload.user, session: payload.session }));
}

export function clearSession(): void {
  session.token = '';
  session.user = null;
  session.info = null;
  uni.removeStorageSync(TOKEN_KEY);
  uni.removeStorageSync(AUTH_KEY);
}

export function getToken(): string {
  return session.token || String(uni.getStorageSync(TOKEN_KEY) || '');
}

/* —— R7：演示 token 刷新残留静默清理后的一次性 notice 标志 ——
 * 为什么放这里：演示层（DEV）负责置位，账号页（3b–3d）消费一次显示
 * 「演示数据已重置，请重新登录」，不弹「登录已过期」toast（那是会话中途失效专用）。 */
let demoResetNoticePending = false;

export function markDemoResetNotice(): void {
  demoResetNoticePending = true;
}

export function consumeDemoResetNotice(): boolean {
  const pending = demoResetNoticePending;
  demoResetNoticePending = false;
  return pending;
}
