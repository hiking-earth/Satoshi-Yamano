/**
 * uni-app 应用入口（main.ts）
 * 职责：使用 createSSRApp 挂载 App.vue，返回 { app } 供 H5、App、微信小程序多端编译器使用。
 */
import { createSSRApp } from 'vue';
import App from './App.vue';

export function createApp() {
  const app = createSSRApp(App);
  return { app };
}
