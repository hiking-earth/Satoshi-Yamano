/**
 * wot-design-uni 类型垫片入口（types/wot/index.ts）
 * 职责：为项目实际用到的 wot 模块入口提供精确类型，供 tsconfig paths 在「类型检查」时重定向。
 * 背景：wot-design-uni@1.14.0 以 .ts 源码发布，其 common/util.ts 与部分 types.ts 在
 * strict + importsNotUsedAsValues=error 下自身报错（库源码非 strict-clean）；vue-tsc 会把这些
 * 被 import 链拉进程序的库文件一并检查。通过 paths 把以下入口重定向到本垫片，库源码不再进入
 * 检查程序，项目自身代码仍保持全量 strict。签名逐一对照 node_modules 源码核实。
 * 运行时：uni/Vite 走自身 alias 解析真实模块（不读 tsconfig paths），本垫片零运行时影响。
 * 维护约定：升级 wot 版本或新增 wot 类型入口时，同步补充此处与 tsconfig paths。
 */
import type { Toast } from './toast';
import type { Message } from './message';

export declare function useToast(selector?: string): Toast;
export declare function useMessage(selector?: string): Message;
export declare function useNotify(selector?: string): {
  showNotify(options: Record<string, unknown> | string): void;
  closeNotify(): void;
};