/**
 * 演示控制面板状态（demo/demo-panel.ts）
 * 职责：DEV 专属故障注入与场景开关（ux-spec §2.0.5）：下一次请求失败 / 天气不可用 / 恶劣天气日 /
 * 慢速网络×3 / 使当前登录失效 / 清空业务数据 / 重置演示数据 / 规划返回空方案。
 * 全部内存态；生产构建下本模块仅被 DEV 分支引用（reactive 调用带 PURE 标注，可被摇树）。
 */
import { reactive } from 'vue';
import { clearBusinessData, resetDemoData, type DemoContext } from './demo-db';
import { invalidateCurrentLogin } from './demo-auth';

/** 演示模式开关：仅 DEV 生效；VITE_DEMO=0 可关闭以便本地联调真实后端 */
export function demoEnabled(): boolean {
  return import.meta.env.DEV && import.meta.env.VITE_DEMO !== '0';
}

/** AppNav 演示胶囊驱动：生产构建（DEV=false）恒为 false，不渲染 */
export function isDemoMode(): boolean {
  return demoEnabled();
}

export const panelState = /*#__PURE__*/ reactive({
  /** 下一次任意请求注入一次网络错误（llm/test 注入 502） */
  failNext: false,
  /** weather 与 plan.weather 强制 available:false */
  weatherDown: false,
  /** 演示预警：把窗口第 2 天设为雷暴 + 强降水（ux-spec §2.5） */
  severeWeather: false,
  /** 全部延迟 ×3，用于观察 loading/骨架 */
  slowMo: false,
  /** 规划强制返回 options:[]（标准空态演示） */
  emptyPlan: false,
});

/** 消费「下一次请求失败」标记（一次性） */
export function consumeFailNext(): boolean {
  const v = panelState.failNext;
  panelState.failNext = false;
  return v;
}

export function panelInvalidateLogin(ctx: DemoContext): boolean {
  return invalidateCurrentLogin(ctx);
}

export function panelClearBusiness(): void {
  clearBusinessData();
}

export function panelResetAll(): void {
  resetDemoData();
  panelState.failNext = false;
  panelState.weatherDown = false;
  panelState.severeWeather = false;
  panelState.slowMo = false;
  panelState.emptyPlan = false;
}