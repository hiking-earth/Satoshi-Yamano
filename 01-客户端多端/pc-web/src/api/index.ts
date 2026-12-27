/**
 * 业务 API（api/index.ts）
 * 职责：按多端功能分类导出强类型接口函数：系统/路线/规划/天气、装备（含推荐装备库与批量入库）、行程、足垫、
 * 账号（邮箱验证码/注册/登录/设备/偏好/注销）与 Agent 对话（含历史、拍照识别、语音转写）。所有函数与 FastAPI 接口一一对应。
 */
import { del, get, post, put, upload } from './http';
import type {
  AgentMessageRecord, AgentResponse, AuthResponse, ForumComment, ForumPost, GearRecord, GearRecommendation,
  GearLibraryResponse, GearScanResult, InsoleActivity, InsoleSession, Meta, PlatformInfo, LLMConfigResponse, LLMTestResponse, PlanBrief, PlanResponse,
  RecommendedRoutesResponse, Route, TranscribeResult, Trip, User, UserRoute, VerificationCodeResponse, WeatherWindow,
} from '@/types';

// —— 系统与多端 ——
export const getMeta = () => get<Meta>('/api/meta');
export const getHealth = () => get<{ status: string; version: string; stage: string }>('/api/health');
export const getPlatform = (platform: string) => get<{ platform: PlatformInfo; all: string[] }>(`/api/platforms/${platform}`);

// —— 路线与规划 ——
export const listRoutes = (params: { q?: string; activity?: string; difficulty?: string; duration?: string; region?: string } = {}) => {
  const query = Object.entries(params)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
    .join('&');
  return get<{ version: string; routes: Route[] }>(query ? `/api/routes?${query}` : '/api/routes');
};
export const getRoute = (id: string) => get<{ route: Route }>(`/api/routes/${id}`);
/** v0.8：按季节的路线推荐榜单（公共路线库，规则确定性排序；季节缺省按服务器当前月份） */
export const getRecommendedRoutes = (season = '', limit = 6) => {
  const query = [season ? `season=${encodeURIComponent(season)}` : '', limit ? `limit=${limit}` : ''].filter(Boolean).join('&');
  return get<RecommendedRoutesResponse>(query ? `/api/routes/recommended?${query}` : '/api/routes/recommended');
};
export const parseBrief = (text: string) => post<{ brief: PlanBrief; hints: string[]; followUps: PlanResponse['followUps'] }>('/api/brief/parse', { text });
export const createPlan = (brief: Partial<PlanBrief> & Record<string, unknown>) => post<PlanResponse>('/api/plan', brief);
export const getWeather = (lat: number, lon: number, date = '') => get<WeatherWindow>(`/api/weather?lat=${lat}&lon=${lon}&date=${date}`);

// —— 我的路线（v0.4） ——
export const listMyRoutes = (params: { source?: string; q?: string } = {}) => {
  const query = Object.entries(params)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
    .join('&');
  return get<{ items: UserRoute[]; total: number }>(query ? `/api/me/routes?${query}` : '/api/me/routes');
};
export const createMyRoute = (data: Record<string, unknown>) => post<{ item: UserRoute }>('/api/me/routes', data);
export const updateMyRoute = (id: string, data: Record<string, unknown>) => put<{ item: UserRoute }>(`/api/me/routes/${id}`, data);
export const deleteMyRoute = (id: string) => del<{ ok: boolean }>(`/api/me/routes/${id}`);

// —— 装备账本 ——
export const listGear = () => get<{ items: GearRecord[]; summary: { count: number; totalCost: number; attention: number } }>('/api/gear');
export const createGear = (data: Record<string, unknown>) => post<{ item: GearRecord }>('/api/gear', data);
/** R5 新增：编辑装备（后端 routers/gear.py 本就支持 PUT/PATCH，写操作统一 PUT） */
export const updateGear = (id: string, data: Record<string, unknown>) => put<{ item: GearRecord }>(`/api/gear/${id}`, data);
export const deleteGear = (id: string) => del<{ ok: boolean }>(`/api/gear/${id}`);
/** v0.5：拍照识别确认后批量入库（1–10 件，服务端整体校验原子写入） */
export const bulkCreateGear = (items: Record<string, unknown>[]) => post<{ items: GearRecord[]; count: number }>('/api/gear/bulk', { items });

/** v0.8：公共装备库（内置装备库，公开只读；品类级参考价，非实时价格） */
export const listGearLibrary = (params: { q?: string; category?: string; activity?: string } = {}) => {
  const query = Object.entries(params)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
    .join('&');
  return get<GearLibraryResponse>(query ? `/api/gear/library?${query}` : '/api/gear/library');
};

// —— 推荐装备库（v0.4） ——
export const listGearRecommendations = (params: { source?: string; category?: string; q?: string } = {}) => {
  const query = Object.entries(params)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
    .join('&');
  return get<{ items: GearRecommendation[]; total: number }>(query ? `/api/gear/recommendations?${query}` : '/api/gear/recommendations');
};
export const createGearRecommendation = (data: Record<string, unknown>) => post<{ item: GearRecommendation; created: boolean }>('/api/gear/recommendations', data);
export const updateGearRecommendationStatus = (id: string, status: 'active' | 'wishlist' | 'ignored' | 'owned') =>
  put<{ item: GearRecommendation }>(`/api/gear/recommendations/${id}`, { status });
export const gearRecommendationFromPost = (postId: string) => post<{ item: GearRecommendation; created: boolean }>('/api/gear/recommendations/from-post', { postId });

// —— 行程与复盘 ——
export const listTrips = () => get<{ items: Trip[] }>('/api/trips');
export const getTrip = (id: string) => get<{ trip: Trip }>(`/api/trips/${id}`);
export const createTrip = (data: Record<string, unknown>) => post<{ trip: Trip }>('/api/trips', data);
export const updateTrip = (id: string, data: Record<string, unknown>) => put<{ trip: Trip }>(`/api/trips/${id}`, data);
export const deleteTrip = (id: string) => del<{ ok: boolean }>(`/api/trips/${id}`);

// —— 足垫数据 ——
export const listInsole = () => get<{ items: InsoleSession[] }>('/api/insole/sessions');
/** R5 扩展：可选 seed（同 seed 结果可复现；不传时后端用默认种子） */
export const simulateInsole = (activity: InsoleActivity, durationSec: number, seed?: number) =>
  post<{ session: InsoleSession }>('/api/insole/simulate', seed === undefined ? { activity, durationSec } : { activity, durationSec, seed });
/** R5 新增：会话详情兜底（列表已含 metrics 时优先用列表，缺字段才调用） */
export const getInsoleSession = (id: string) => get<{ session: InsoleSession }>(`/api/insole/sessions/${id}`);

// —— 账号与邮箱验证 ——
export const requestCode = (email: string, purpose: 'register' | 'login' | 'reset') => post<VerificationCodeResponse>('/api/account/verification-code', { email, purpose });
export const register = (data: { email: string; code: string; password: string; nickname?: string }) => post<AuthResponse>('/api/account/register', data);
export const login = (data: { email: string; password?: string; code?: string }) => post<AuthResponse>('/api/account/login', data);
export const logout = () => post<{ ok: boolean }>('/api/account/logout', {});
export const getMe = () => get<{ user: User; session: AuthResponse['session']; platforms: Record<string, PlatformInfo> }>('/api/account/me');
export const updateMe = (nickname: string) => put<{ user: User }>('/api/account/me', { nickname });
export const listDevices = () => get<{ items: AuthResponse['session'][] }>('/api/account/devices');
export const revokeDevice = (id: string) => del<{ ok: boolean }>(`/api/account/devices/${id}`);
export const resetPassword = (data: { email: string; code: string; newPassword: string }) => post<{ ok: boolean; message: string }>('/api/account/password/reset', data);
export const deleteAccount = (password: string) => del<{ ok: boolean; message: string }>('/api/account', { password });
export const getLlmConfig = () => get<LLMConfigResponse>('/api/account/llm');
export const saveLlmConfig = (data: { mode: 'default' | 'custom'; baseUrl?: string; apiKey?: string; model?: string }) => put<LLMConfigResponse>('/api/account/llm', data);
export const deleteLlmConfig = () => del<LLMConfigResponse>('/api/account/llm');
export const testLlmConfig = () => post<LLMTestResponse>('/api/account/llm/test', {});
/** v0.4：外观主题偏好（登录用户跨设备同步） */
export const getPreferences = () => get<{ theme: string; updatedAt?: string }>('/api/account/preferences');
export const savePreferences = (theme: string) => put<{ theme: string; updatedAt?: string }>('/api/account/preferences', { theme });

// —— Agent ——
export const agentChat = (message: string, brief?: Record<string, unknown>, routeId?: string) => post<AgentResponse>('/api/agent/chat', { message, brief, routeId });
export const listAgentMessages = () => get<{ items: AgentMessageRecord[] }>('/api/agent/messages');
export const clearAgentMessages = () => del<{ ok: boolean; removed?: number }>('/api/agent/messages');
/** v0.5：拍照识别装备（图片经 uni 上传/本地上传，不落盘；结果需用户确认后才入库） */
export const scanGearImage = (file: Blob, filename: string, hint = '') => {
  const form: Record<string, string> = {};
  if (hint.trim()) form.hint = hint.trim().slice(0, 100);
  return upload<GearScanResult>('/api/agent/gear-scan', file, filename, 'image', form);
};
/** v0.5：语音转写（音频只读入内存；返回文本回填输入框，不自动发送） */
export const transcribeAudio = (file: Blob, filename: string, durationMs: number) =>
  upload<TranscribeResult>('/api/agent/transcribe', file, filename, 'audio', { durationMs: String(Math.round(durationMs)) });

// —— 论坛（v0.4） ——
export const listForumPosts = (params: { category?: string; q?: string; sort?: string; page?: number; pageSize?: number } = {}) => {
  const query = Object.entries(params)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
    .join('&');
  return get<{ items: ForumPost[]; total: number; page: number; pageSize: number; hasMore: boolean }>(query ? `/api/forum/posts?${query}` : '/api/forum/posts');
};
export const getForumPost = (id: string) => get<{ post: ForumPost; comments: ForumComment[] }>(`/api/forum/posts/${id}`);
export const createForumPost = (data: Record<string, unknown>) => post<{ post: ForumPost }>('/api/forum/posts', data);
export const updateForumPost = (id: string, data: Record<string, unknown>) => put<{ post: ForumPost }>(`/api/forum/posts/${id}`, data);
export const deleteForumPost = (id: string) => del<{ ok: boolean }>(`/api/forum/posts/${id}`);
export const likeForumPost = (id: string) => post<{ ok: boolean; liked: boolean; likes: number }>(`/api/forum/posts/${id}/like`, {});
export const unlikeForumPost = (id: string) => del<{ ok: boolean; liked: boolean; likes: number }>(`/api/forum/posts/${id}/like`);
export const listForumComments = (id: string) => get<{ items: ForumComment[] }>(`/api/forum/posts/${id}/comments`);
export const createForumComment = (id: string, body: string) => post<{ comment: ForumComment }>(`/api/forum/posts/${id}/comments`, { body });
export const deleteForumComment = (id: string) => del<{ ok: boolean }>(`/api/forum/comments/${id}`);
export const reportForumPost = (id: string, reason: string) => post<{ ok: boolean; message: string }>(`/api/forum/posts/${id}/report`, { reason });

import type { CatalogPage, CatalogDetail, CatalogPoint } from '@/types'
import { withQuery } from '@/services/nav'

// 只缓存有限的公开响应，断网显示本地时间。404 与撤销审核不能被旧缓存掩盖。
async function catalogGet<T extends object>(url:string):Promise<T & {cachedAt?:string}>{
  // 旧潜点编号可能被新版复用，清理旧目录响应，保留账号、收藏和其他业务缓存。
  const key='catalog-20261227:'+url
  try{
    const pages:string[]=uni.getStorageSync('catalog-pages')||[]
    const obsolete=pages.filter(k=>/^catalog-v[12]:\/api\/catalog/.test(k))
    if(obsolete.length){
      for(const k of obsolete)uni.removeStorageSync(k)
      uni.setStorageSync('catalog-pages',pages.filter(k=>!obsolete.includes(k)))
    }
  }catch{ /* 本地存储不可用时仍按新版键请求 */ }
  try{
    const result=await get<T & {cachedAt?:string}>(url)
    try{
      const index:string[]=uni.getStorageSync('catalog-pages') || []
      const keys=[key,...index.filter(k=>k!==key)]
      for(const stale of keys.splice(24)) uni.removeStorageSync(stale)
      uni.setStorageSync('catalog-pages',keys)
      uni.setStorageSync(key,{...result,cachedAt:new Date().toLocaleString()})
    }catch{ /* 存储不足时在线结果仍可用 */ }
    return result
  }catch(err){
    if((err as {status?:number}).status) throw err
    const snapshot=uni.getStorageSync(key)
    if(snapshot){
      // 离线缓存只供查阅，旧资格不能作为新规划的依据。
      for(const r of (snapshot.items || [snapshot.item]))if(r && 'plannerEligible' in r)r.plannerEligible=false
      return snapshot
    }
    throw err
  }
}
export const listCatalog=(query:Record<string,string|number>)=>catalogGet<CatalogPage>(withQuery('/api/catalog',query))
export const getCatalog=(id:string)=>catalogGet<{item:CatalogDetail}>('/api/catalog/'+encodeURIComponent(id))
export const catalogPoints=(query:Record<string,string|number>)=>catalogGet<{matched:number;total:number;mapTotal:number;items:CatalogPoint[]}>(withQuery('/api/catalog/points',query))
