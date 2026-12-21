/**
 * uni-app 应用入口（main.ts）
 * 职责：使用 createSSRApp 挂载 App.vue，返回 { app } 供 H5、App、微信小程序多端编译器使用；
 * H5 启动前安装未知路由兜底守卫与键盘无障碍补强（其他端为空操作）。
 */
import { createSSRApp } from 'vue';
import App from './App.vue';
import { installUnknownRouteGuard } from '@/services/route-guard';
import { installKeyboardATools } from '@/services/a11y';

export function createApp() {
  // 必须在 uni-app 路由初始化前归一化未知 hash，避免首屏白屏
  installUnknownRouteGuard();
  installKeyboardATools();
  const app = createSSRApp(App);
  return { app };
}
