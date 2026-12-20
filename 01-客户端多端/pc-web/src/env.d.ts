/// <reference types="@dcloudio/types" />
/// <reference types="vite/client" />
// 类型声明（env.d.ts）：补充 uni-app 页面/组件环境与 uni-ui 单文件组件声明，供 vue-tsc 检查。
declare module '*.vue' {
  import type { DefineComponent } from 'vue';
  const component: DefineComponent<Record<string, unknown>, Record<string, unknown>, unknown>;
  export default component;
}


declare module 'vue' {
  export interface ComponentCustomProperties {
    $t?: (key: string) => string;
  }
}

export {};
