/**
 * dirty 刷新注册表（store/dirty.ts）
 * 职责：页面 onShow 仅在「首次进入或 dirty」时重拉数据（ux-spec §5.3，N53），
 * 禁止每次 onShow 无条件重拉导致闪烁与重复请求。
 * 触发 markDirty：登录/注册/注销/401（all-business）、保存行程（trips）、
 * 装备增删改（gear）、足垫生成（insole）、LLM 配置变更（plan 的 AI 徽标说明）。
 */
import { reactive } from 'vue';

export type PageKey = 'index' | 'plan' | 'routes' | 'detail' | 'gear' | 'insole' | 'trips' | 'account';

const BUSINESS_KEYS: PageKey[] = ['index', 'plan', 'routes', 'gear', 'insole', 'trips', 'account'];

export const dirtyFlags = reactive<Record<string, boolean>>({});

/** 标记页面数据过期；'all-business' 标记全部业务页（登录态变化/401 时用） */
export function markDirty(key: PageKey | 'all-business'): void {
  if (key === 'all-business') {
    for (const pageKey of BUSINESS_KEYS) dirtyFlags[pageKey] = true;
    return;
  }
  dirtyFlags[key] = true;
}

/** 消费 dirty 标志：返回是否需要重拉并清除（一次性） */
export function consumeDirty(key: PageKey): boolean {
  const dirty = Boolean(dirtyFlags[key]);
  dirtyFlags[key] = false;
  return dirty;
}