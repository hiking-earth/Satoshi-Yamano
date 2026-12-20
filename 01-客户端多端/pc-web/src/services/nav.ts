/**
 * 导航基建（services/nav.ts）
 * 职责：统一导航守卫（ux-spec §5.1，I03）：
 * ① navigateSafe：页面栈 ≥9 时改用 redirectTo（uni 页面栈上限 10，防跳转失败）；
 * ② relaunchGuard：一级导航 reLaunch，连续点击同一项 300ms 内只跳一次（模块级时间戳守卫）；
 * ③ navigateBackSafe：navigateBack 失败兜底 reLaunch 对应一级页（首页为默认兜底，N16）。
 */

/** 二级跳转：栈深 ≥9 用 redirectTo 替换当前页，否则 navigateTo 入栈 */
export function navigateSafe(url: string): void {
  const stackDepth = getCurrentPages().length;
  if (stackDepth >= 9) {
    uni.redirectTo({ url });
    return;
  }
  uni.navigateTo({ url });
}

/** 一级导航 300ms 防重复守卫（按目标 url 记录上次跳转时间） */
const lastRelaunch: Record<string, number> = {};

export function relaunchGuard(url: string): void {
  const now = Date.now();
  if (lastRelaunch[url] && now - lastRelaunch[url] < 300) return;
  lastRelaunch[url] = now;
  uni.reLaunch({ url });
}

/** 返回上一页；失败（无上级页，如 reLaunch 直达详情）兜底 reLaunch 到指定一级页 */
export function navigateBackSafe(fallbackUrl = '/pages/index/index'): void {
  uni.navigateBack({
    fail: () => {
      uni.reLaunch({ url: fallbackUrl });
    },
  });
}