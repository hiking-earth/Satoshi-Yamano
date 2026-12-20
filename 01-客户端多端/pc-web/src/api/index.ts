/**
 * 业务 API（api/index.ts）
 * 职责：按多端功能分类导出强类型接口函数：系统/路线/规划/天气、装备、行程、足垫、
 * 账号（邮箱验证码/注册/登录/设备/注销）与 Agent 对话。所有函数与 FastAPI 接口一一对应。
 */
import { del, get, post, put } from './http';
import type {
  AgentResponse, AuthResponse, GearRecord, InsoleSession, Meta, PlatformInfo,
  LLMConfigResponse, LLMTestResponse, PlanBrief, PlanResponse, Route, Trip, User, VerificationCodeResponse, WeatherWindow,
} from '@/types';

// —— 系统与多端 ——
export const getMeta = () => get<Meta>('/api/meta');
export const getHealth = () => get<{ status: string; version: string; stage: string }>('/api/health');
export const getPlatform = (platform: string) => get<{ platform: PlatformInfo; all: string[] }>(`/api/platforms/${platform}`);

// —— 路线与规划 ——
export const listRoutes = () => get<{ version: string; routes: Route[] }>('/api/routes');
export const getRoute = (id: string) => get<{ route: Route }>(`/api/routes/${id}`);
export const parseBrief = (text: string) => post<{ brief: PlanBrief; hints: string[]; followUps: PlanResponse['followUps'] }>('/api/brief/parse', { text });
export const createPlan = (brief: Partial<PlanBrief> & Record<string, unknown>) => post<PlanResponse>('/api/plan', brief);
export const getWeather = (lat: number, lon: number, date = '') => get<WeatherWindow>(`/api/weather?lat=${lat}&lon=${lon}&date=${date}`);

// —— 装备账本 ——
export const listGear = () => get<{ items: GearRecord[]; summary: { count: number; totalCost: number; attention: number } }>('/api/gear');
export const createGear = (data: Record<string, unknown>) => post<{ item: GearRecord }>('/api/gear', data);
/** R5 新增：编辑装备（后端 routers/gear.py 本就支持 PUT/PATCH，写操作统一 PUT） */
export const updateGear = (id: string, data: Record<string, unknown>) => put<{ item: GearRecord }>(`/api/gear/${id}`, data);
export const deleteGear = (id: string) => del<{ ok: boolean }>(`/api/gear/${id}`);

// —— 行程与复盘 ——
export const listTrips = () => get<{ items: Trip[] }>('/api/trips');
export const createTrip = (data: Record<string, unknown>) => post<{ trip: Trip }>('/api/trips', data);
export const updateTrip = (id: string, data: Record<string, unknown>) => put<{ trip: Trip }>(`/api/trips/${id}`, data);
export const deleteTrip = (id: string) => del<{ ok: boolean }>(`/api/trips/${id}`);

// —— 足垫数据 ——
export const listInsole = () => get<{ items: InsoleSession[] }>('/api/insole/sessions');
/** R5 扩展：可选 seed（同 seed 结果可复现；不传时后端用默认种子） */
export const simulateInsole = (activity: 'walk' | 'run', durationSec: number, seed?: number) =>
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

// —— Agent ——
export const agentChat = (message: string, brief?: Record<string, unknown>) => post<AgentResponse>('/api/agent/chat', { message, brief });
