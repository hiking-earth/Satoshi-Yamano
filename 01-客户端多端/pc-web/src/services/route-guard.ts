/**
 * 未知路由兜底（services/route-guard.ts）
 * 职责：仅在 H5 生效的 hash 守卫——启动前与 hashchange/popstate 时检查当前 hash 是否为已知页面；
 * 未知路径（含 query、尾斜杠、旧链接）以 replace 方式进入真实页面 /pages/not-found/index?from=...，
 * 保留浏览器历史（不额外产生历史项），由 NotFound 页展示公共导航与返回首页 / 进入路线库入口。
 * 边界：不拦截已知页面（含路线详情 404 空态），不吞接口错误，不改变 uni-app 自身路由表。
 */
import { isKnownHash, normalizeHashPath } from './nav';

let installed = false;
let redirecting = false;

/** 构造 NotFound 页地址，保留原始 hash 供页面展示（便于用户核对输错的链接） */
function notFoundTarget(rawHash: string): string {
  const from = rawHash.startsWith('#') ? rawHash.slice(1) : rawHash;
  return `#/pages/not-found/index?from=${encodeURIComponent(from)}`;
}

/** 检查当前 hash；未知则进入 NotFound 页。返回是否发生重定向 */
export function guardUnknownRoute(): boolean {
  // #ifdef H5
  if (typeof window === 'undefined') return false;
  const rawHash = window.location.hash || '#/';
  if (isKnownHash(rawHash)) return false;
  // 已处于 NotFound 页（正常不会进入此分支，防止循环）
  if (normalizeHashPath(rawHash) === '/pages/not-found/index') return false;
  if (redirecting) return true;
  redirecting = true;
  const target = notFoundTarget(rawHash);
  if (window.location.hash !== target) {
    // location.replace 只替换当前历史项，不产生重复记录，也不阻止后退
    window.location.replace(target);
  }
  redirecting = false;
  return true;
  // #endif
  // #ifndef H5
  void normalizeHashPath;
  return false;
  // #endif
}

/** 安装 H5 未知路由守卫（幂等） */
export function installUnknownRouteGuard(): void {
  // #ifdef H5
  if (installed || typeof window === 'undefined') return;
  installed = true;
  guardUnknownRoute();
  window.addEventListener('hashchange', () => { guardUnknownRoute(); });
  window.addEventListener('popstate', () => { guardUnknownRoute(); });
  // #endif
}
