/** 地球缩放控制（globe-control.ts）
 * 职责：页面顶栏按钮向地球组件发送缩放信号（避开放大镜 ref 在小程序端的调用问题）；
 * 复用自旧版徒步地球。
 * v4 复位语义（ux I04 / 视觉规范 3.4-5）：requestGlobeZoom(0) = 复位——factor 经现有 signal
 * 通道原样传入，由 ExploreGlobe 的 watch(globeZoomSignal) 消费侧在 3b 增加
 * 「factor===0 → 调用组件已有 reset()（lon=105, lat=28, zoom=1)」分支；
 * 本文件与四个投影/交互 .ts 的算法一律不动（N28），乘法缩放消费逻辑保持不变。
 */
import { ref } from 'vue';

/** 顶栏缩放按钮与地球组件解耦：页面只发请求，地球自己监听。避开放大镜 ref 在 mp 端的调用问题。 */
export const globeZoomSignal = ref(0);
export const globeZoomFactor = ref(1);

/** factor>0：乘法缩放（1.08 放大 / 0.92 缩小）；factor=0：复位信号（组件消费侧执行现有 reset()） */
export function requestGlobeZoom(factor: number): void {
  globeZoomFactor.value = factor;
  globeZoomSignal.value += 1;
}
