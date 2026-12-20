/**
 * 多端功能分类（platforms.ts）
 * 职责：按客户端平台（H5 / 桌面端 / 移动 App / 微信小程序）标注功能归属与当前端检测；
 * 前端只做展示与条件编译，权威矩阵来自后端 /api/meta。
 */
import type { PlatformKey } from '@/types';

export const PLATFORM_LABELS: Record<string, string> = {
  h5: 'H5 / PC Web',
  desktop: '桌面端',
  app: '移动 App',
  'mp-weixin': '微信小程序',
};

export const FEATURE_LABELS: Record<string, string> = {
  globe3d: '3D 地球（核心）',
  planner: '路线与装备规划',
  routes: '路线库与详情',
  gear: '装备账本',
  insole: '足垫数据演示',
  trips: '行程与复盘',
  account: '账号与多端设备',
  emailAuth: '邮箱验证码',
  agent: 'Agent 对话',
  bleInsole: '鞋垫 BLE 接入（规划）',
};

export const FEATURE_GROUPS: { title: string; keys: string[] }[] = [
  { title: '核心探索', keys: ['globe3d', 'routes'] },
  { title: '行前决策', keys: ['planner', 'gear', 'agent'] },
  { title: '行中 / 行后', keys: ['insole', 'trips'] },
  { title: '账号与同步', keys: ['account', 'emailAuth'] },
  { title: '硬件扩展（后续）', keys: ['bleInsole'] },
];

/** 当前运行平台（uni-app 条件编译；同一套代码构建到不同端）。 */
export function detectPlatform(): PlatformKey {
  // #ifdef H5
  return 'h5';
  // #endif
  // #ifdef APP-PLUS
  return 'app';
  // #endif
  // #ifdef MP-WEIXIN
  return 'mp-weixin';
  // #endif
  return 'h5';
}

export const PLATFORM_HINT: Record<string, string> = {
  h5: '当前运行：H5 / PC Web · 3D 地球完整分辨率',
  desktop: '当前运行：桌面端',
  app: '当前运行：移动 App',
  'mp-weixin': '当前运行：微信小程序 · 3D 地球自动降采样',
};
