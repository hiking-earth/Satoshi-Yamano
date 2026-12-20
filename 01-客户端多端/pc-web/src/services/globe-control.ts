/** 地球缩放控制（globe-control.ts）
 * 职责：页面顶栏按钮向地球组件发送缩放信号（避开放大镜 ref 在小程序端的调用问题）；
 * 复用自旧版徒步地球。
 */
import { ref } from 'vue';

/** 顶栏缩放按钮与地球组件解耦：页面只发请求，地球自己监听。避开放大镜 ref 在 mp 端的调用问题。 */
export const globeZoomSignal = ref(0);
export const globeZoomFactor = ref(1);

export function requestGlobeZoom(factor: number): void {
  globeZoomFactor.value = factor;
  globeZoomSignal.value += 1;
}
