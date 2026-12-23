/**
 * 页面内存状态单例（store/ui-state.ts）
 * 职责：reLaunch 会销毁页面实例，跨页保留「规划草稿/已生成方案/Agent 对话/路线筛选/行程展开/
 * 足垫参数/账号表单」必须放模块级 reactive 单例（ux-spec §5.2，N59；不引状态管理库，N27）。
 * 恢复时机：各页 onLoad 读取；query 预填仅在草稿为空时生效，避免覆盖用户草稿。
 * 401 保留表单草稿（I02）：登录态变化只置 dirty（store/dirty.ts），不清本 store 的草稿。
 */
import { reactive } from 'vue';
import type { AgentTraceItem, InsoleActivity, PlanBrief, PlanResponse } from '@/types';

/** 规划页表单草稿（form 全字段 + 手动字段标记 + 解析提示/追问） */
export interface PlanDraftState {
  form: PlanBrief;
  /** 被手动改过的字段：自动解析回填跳过（手动优先，ux §3.3.2） */
  manualFields: string[];
  hints: string[];
  followUps: PlanResponse['followUps'];
  /** 首页带入的预填提示文案（可关闭 info notice） */
  prefillNotice: string;
  /** 是否已有草稿内容（onLoad 据此决定 query 预填是否生效） */
  touched: boolean;
}

/** Agent 对话消息（含思考中占位/错误气泡/可应用方案） */
export interface AgentChatMessage {
  id: string;
  role: 'user' | 'agent';
  content: string;
  mode?: string;
  model?: string;
  trace?: AgentTraceItem[];
  plan?: PlanResponse;
  /** 思考中占位（骨架脉冲） */
  pending?: boolean;
  /** 失败气泡（重试用，重发同一句不重复插用户气泡） */
  error?: boolean;
  /** 失败重试对应的原始输入 */
  retryMessage?: string;
}

export function emptyPlanForm(): PlanBrief {
  return {
    query: '',
    parsedHints: [],
    activity: '',
    hours: null,
    fitness: '',
    date: '',
    party: '',
    budget: null,
    riskTolerance: '均衡',
    ownedGear: [],
    emergencyContact: '',
    placeHints: [],
  };
}

export const uiState = reactive({
  /** 规划页草稿（plan onLoad 恢复；query 预填仅在 touched=false 时生效） */
  planDraft: {
    form: emptyPlanForm(),
    manualFields: [],
    hints: [],
    followUps: [],
    prefillNotice: '',
    touched: false,
  } as PlanDraftState,

  /** 规划结果（plan onLoad 直接渲染，不重复 POST；checked 按 roleKey:itemId 存，避免方案顺序变化串态） */
  planResult: {
    plan: null as PlanResponse | null,
    selected: 0,
    checked: {} as Record<string, boolean>,
    savedTripIds: [] as string[],
    /** 「条件已修改，重新生成以更新方案」标志（旧结果标「基于旧条件」） */
    stale: false,
  },

  /** Agent 对话（切页保留） */
  agentChat: {
    messages: [] as AgentChatMessage[],
    draft: '',
  },

  /** 路线库四维筛选 + 滚动位置（纯客户端过滤；onReady 后恢复 scrollTop） */
  routesFilter: {
    type: '',
    region: '',
    risk: '',
    difficulty: '',
    scrollTop: 0,
  },

  /** 行程卡展开 id 集合（按 id 保留） */
  tripsExpanded: [] as string[],

  /** 足垫模拟参数与选中会话 */
  insoleState: {
    activity: 'walk' as InsoleActivity,
    durationSec: 600,
    seed: 42,
    selectedId: '',
  },

  /** 账号表单（标签切换保留邮箱） */
  accountForm: {
    email: '',
  },
});

/** 重置规划结果相关状态（重新生成成功后调用：检查单全部重置，ux §3.3.5） */
export function resetPlanResult(plan: PlanResponse | null): void {
  uiState.planResult.plan = plan;
  uiState.planResult.selected = 0;
  uiState.planResult.checked = {};
  uiState.planResult.stale = false;
}