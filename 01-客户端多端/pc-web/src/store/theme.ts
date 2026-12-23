/**
 * 主题状态与持久化（store/theme.ts）
 * 职责：维护当前主题 id；启动时读取本地缓存 syzt_theme（默认山野汽水），H5 写入 html[data-theme]/[data-mode]
 * 并同步导航条颜色；登录用户与后端 /api/account/preferences 双向同步（初始化拉取、切换保存）。
 * 边界：coming 主题（未上线）不接受切换；后端同步失败只保留本地缓存，不阻断界面换肤。
 */
import { reactive } from 'vue';
import { DEFAULT_THEME_ID, getTheme, THEMES } from '@/theme/themes';
import { session } from '@/store/session';
import { getPreferences, savePreferences } from '@/api';

const STORAGE_KEY = 'syzt_theme';

export const themeState = reactive<{ id: string; ready: boolean }>({
  id: DEFAULT_THEME_ID,
  ready: false,
});

function applyThemeDom(id: string): void {
  const theme = getTheme(id);
  // #ifdef H5
  if (typeof document !== 'undefined') {
    const root = document.documentElement;
    root.setAttribute('data-theme', theme.id);
    root.setAttribute('data-mode', theme.mode);
  }
  // #endif
  try {
    uni.setNavigationBarColor({
      frontColor: theme.mode === 'dark' ? '#ffffff' : '#000000',
      backgroundColor: theme.tokens.bg,
      fail: () => undefined,
    });
  } catch {
    // 部分端不支持动态导航条颜色，忽略即可
  }
}

/** 从后端拉取主题偏好（登录后调用）；失败静默保留本地值 */
export async function syncThemeFromServer(): Promise<void> {
  if (!session.token) return;
  try {
    const pref = await getPreferences();
    if (pref?.theme && THEMES.some((item) => item.id === pref.theme && item.status === 'ready')) {
      setTheme(pref.theme, { skipServer: true });
    }
  } catch {
    // 未登录/网络异常时使用本地缓存
  }
}

/** 启动时初始化主题（App onLaunch 调用）；登录态下尝试与服务器偏好合并 */
export function initTheme(): void {
  let saved: string = DEFAULT_THEME_ID;
  try {
    const raw = String(uni.getStorageSync(STORAGE_KEY) || '');
    if (raw && THEMES.some((item) => item.id === raw && item.status === 'ready')) saved = raw;
  } catch {
    saved = DEFAULT_THEME_ID;
  }
  themeState.id = saved;
  themeState.ready = true;
  applyThemeDom(saved);
  if (session.token) void syncThemeFromServer();
}

/** 切换主题：coming 主题置灰不可选；写本地缓存，登录时同步到账号偏好 */
export function setTheme(id: string, options: { skipServer?: boolean } = {}): boolean {
  const theme = THEMES.find((item) => item.id === id);
  if (!theme || theme.status !== 'ready') return false;
  themeState.id = theme.id;
  try {
    uni.setStorageSync(STORAGE_KEY, theme.id);
  } catch {
    // 存储不可用时仅本次会话生效
  }
  applyThemeDom(theme.id);
  if (!options.skipServer && session.token) {
    savePreferences(theme.id).catch(() => undefined);
  }
  return true;
}

/** 账号页「主题选择」展示用：当前主题 */
export function currentTheme() {
  return getTheme(themeState.id);
}
