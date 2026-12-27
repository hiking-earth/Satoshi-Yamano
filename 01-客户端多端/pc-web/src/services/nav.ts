/**
 * 导航基建（services/nav.ts）
 * 职责：统一站内路由跳转，保证「一次站内导航 = 一条可回退历史记录」：
 * ① navigateSafe：H5 走 location.hash 推送历史记录并交由 uni-app H5 路由渲染；其他端栈深 ≥9 用 redirectTo；
 * ② relaunchGuard：一级导航 300ms 防重复守卫；H5 同样走 pushHash（不再使用会替换历史项的 reLaunch）；
 * ③ navigateBackSafe：H5 有站内历史时 history.back()，无站内历史时以 fallback 替换当前项；其他端 navigateBack；
 * ④ isKnownHash / normalizeHashPath：供未知路由兜底判断（忽略 query、尾斜杠与多余斜杠）。
 * 说明：H5 的 hash 值使用 encodeURIComponent 编码一次后写入，浏览器不会再二次编码，深链刷新与预填参数保持一致。
 */

/** 合法页面路径（含兜底 NotFound 页） */
export const KNOWN_ROUTES: readonly string[] = [
  '/pages/index/index',
  '/pages/plan/plan',
  '/pages/routes/routes',
  '/pages/route/detail',
  '/pages/gear/gear',
  '/pages/insole/insole',
  '/pages/trips/trips',
  '/pages/forum/forum',
  '/pages/forum/detail',
  '/pages/forum/compose',
  '/pages/trip/detail',
  '/pages/account/account',
  '/pages/admin/route-review',
  '/pages/not-found/index',
];

/** 归一化 hash 路径：去 #、去 query、补前导斜杠、去尾斜杠、合并重复斜杠 */
export function normalizeHashPath(hash: string): string {
  let raw = String(hash || '').trim();
  if (raw.startsWith('#')) raw = raw.slice(1);
  const queryIndex = raw.indexOf('?');
  if (queryIndex >= 0) raw = raw.slice(0, queryIndex);
  raw = raw.replace(/\/+/g, '/');
  if (!raw || raw === '/') return '/';
  if (!raw.startsWith('/')) raw = `/${raw}`;
  raw = raw.replace(/\/+$/g, '');
  return raw || '/';
}

/** 是否为已知路由（首页 / 空 hash / 已知页面路径；忽略 query 与尾斜杠） */
export function isKnownHash(hash: string): boolean {
  const path = normalizeHashPath(hash);
  return path === '/' || KNOWN_ROUTES.includes(path);
}

/** 拼接带查询参数的站内 URL：每个值只 encode 一次 */
export function withQuery(path: string, params: Record<string, string | number | null | undefined>): string {
  const query = Object.entries(params)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
    .join('&');
  return query ? `${path}?${query}` : path;
}

// #ifdef H5
interface SyzHistoryState {
  syzNav?: boolean;
  depth?: number;
  accountEntry?: number;
}

/** 当前历史项的站内深度（刷新后仍从 history.state 恢复） */
function currentDepth(): number {
  const state = window.history.state as SyzHistoryState | null;
  return state && state.syzNav ? Number(state.depth || 0) : 0;
}

/**
 * H5 站内推送：直接改 location.hash 产生一条新历史记录，uni-app H5 路由监听 hashchange 渲染页面；
 * 之后给该历史项打上 syzNav/depth 标记，供 navigateBackSafe 判断是否有站内上一页。
 */
function pushHash(url: string): void {
  if (typeof window === 'undefined') return;
  const normalized = url.startsWith('/') ? url : `/${url}`;
  const targetHash = `#${normalized}`;
  if (window.location.hash === targetHash) return;
  const depth = currentDepth() + 1;
  // 仅由本次页面运行中确认过的站内跳转生成返回凭据，刷新后自动失效。
  const accountEntry = normalizeHashPath(url) === ACCOUNT_PATH && validAccountSource(location.hash)
    ? rememberSource() : undefined;
  window.location.hash = targetHash;
  try {
    window.history.replaceState({ syzNav: true, depth, accountEntry }, '', window.location.href);
  } catch {
    // 极少数环境不允许 replaceState 时仅失去站内深度标记，不影响页面渲染
  }
}

/** H5 替换当前历史项（用于无站内上一页时的兜底返回，不新增历史记录） */
function replaceHash(url: string): void {
  if (typeof window === 'undefined') return;
  const normalized = url.startsWith('/') ? url : `/${url}`;
  const targetHash = `#${normalized}`;
  if (window.location.hash === targetHash) return;
  window.location.replace(targetHash);
}
// #endif

/** 二级/任意站内跳转：H5 推送一条历史；其他端栈深 ≥9 改用 redirectTo */
export function navigateSafe(url: string): void {
  // #ifdef H5
  pushHash(url);
  return;
  // #endif
  // #ifndef H5
  if (normalizeHashPath(url) === ACCOUNT_PATH) {
    uni.navigateTo({ url });
    return;
  }
  const stackDepth = getCurrentPages().length;
  if (stackDepth >= 9) {
    uni.redirectTo({ url });
    return;
  }
  uni.navigateTo({ url });
  // #endif
}

/** 一级导航 300ms 防重复守卫（按目标 url 记录上次跳转时间） */
const lastNavigation: Record<string, number> = {};

export function relaunchGuard(url: string): void {
  const now = Date.now();
  if (lastNavigation[url] && now - lastNavigation[url] < 300) return;
  lastNavigation[url] = now;
  // #ifdef H5
  pushHash(url);
  return;
  // #endif
  // #ifndef H5
  uni.reLaunch({ url });
  // #endif
}

/** 返回上一页；无站内上一页时回退到 fallback（首页为默认兜底，不强制跳首页掩盖） */
export function navigateBackSafe(fallbackUrl = '/pages/index/index'): void {
  // #ifdef H5
  const state = window.history.state as SyzHistoryState | null;
  if (window.history.length > 1 && state?.syzNav && Number(state.depth || 0) > 0) {
    window.history.back();
    return;
  }
  replaceHash(fallbackUrl);
  return;
  // #endif
  // #ifndef H5
  uni.navigateBack({
    fail: () => {
      uni.reLaunch({ url: fallbackUrl });
    },
  });
  // #endif
}

// 一次性传递首页明确提交的需求，不把用户输入写进链接，刷新或返回时不重复请求。
let pendingQuery = '';
export function startPlanning(text: string): void {
  pendingQuery = text.trim();
  navigateSafe('/pages/index/index?mode=manual');
}
export function takePlanningQuery(): string {
  const text = pendingQuery;
  pendingQuery = '';
  return text;
}

export const ACCOUNT_PATH = '/pages/account/account'
export type AccountSection = 'auth' | 'privacy' | 'account' | 'llm'
export function accountDestination(key:AccountSection, loggedIn:boolean):AccountSection {
  if(key==='privacy') return key
  return loggedIn ? (key==='auth' ? 'account' : key) : 'auth'
}
export function validAccountSource(path?:string):boolean {
  if(!path || !/^#?\/?pages\//.test(path)) return false
  const route=normalizeHashPath(path)
  return KNOWN_ROUTES.includes(route) && route!==ACCOUNT_PATH && route!=='/pages/not-found/index'
}

// #ifdef H5
// 查询参数由浏览器的原历史项保留，不复制到账号 URL 或持久化存储。
let entryNo=0
const sources=new Map<number,{hash:string;scroll:number}>()
function rememberSource(){
  const id=++entryNo
  sources.set(id,{hash:location.hash,scroll:window.scrollY})
  if(id>50) sources.delete(id-50)
  return id
}
function previousSource(){
  const state=history.state as SyzHistoryState|null
  if(!state?.syzNav || !state.accountEntry || history.length<2) return
  const source=sources.get(state.accountEntry)
  if(!source || !validAccountSource(source.hash)) return
  // 支持 Navigation API 时再核对实际相邻项，避免来源被替换后误退。
  const nav=(window as Window & {navigation?:{currentEntry?:{index:number};entries():{url?:string}[]}}).navigation
  if(nav?.currentEntry){
    const prior=nav.entries()[nav.currentEntry.index-1]?.url
    if(prior!==location.href.split('#')[0]+source.hash) return
  }
  return source
}
// #endif
export function canReturnFromAccount():boolean {
  // #ifdef H5
  return Boolean(previousSource())
  // #endif
  // #ifndef H5
  const stack=getCurrentPages()
  return validAccountSource(stack[stack.length-2]?.route)
  // #endif
}

export function leaveAccount(){
  if(!canReturnFromAccount()){
    // #ifdef H5
    replaceHash('/pages/index/index')
    // #endif
    // #ifndef H5
    uni.redirectTo({url:'/pages/index/index'})
    // #endif
    return
  }
  // #ifdef H5
  const source=previousSource()
  window.addEventListener('popstate',()=>{
    // 等待 uni-app 恢复原页面布局后再归位，期间已改道则放弃。
    requestAnimationFrame(()=>requestAnimationFrame(()=>{
      if(source && location.hash===source.hash) window.scrollTo(0,source.scroll)
    }))
  },{once:true})
  // #endif
  navigateBackSafe()
}
