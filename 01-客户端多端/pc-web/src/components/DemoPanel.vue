<!-- 演示控制面板（components/DemoPanel.vue，DEV 专属）
  职责：ux-spec §2.0.5 故障注入与场景开关面板：wd-popup 小面板（自带 wd-config-provider 深色主题，
  兼容未套 PageShell 的旧页面）；开关全部内存态（demo-panel.panelState）。
  生产摇树：本组件仅被 AppNav 的 `import.meta.env.DEV ? DemoPanel : null` 分支引用，
  生产构建该分支折叠为 null → 本组件与整个 src/demo/ 依赖链被 Rollup 移除。
  面板遵守模态焦点规则（H5 Tab 锁定/Esc/还原，popup-focus.ts）；重置需二次确认（N54）。 -->
<template>
  <wd-config-provider theme="dark" :theme-vars="themeVars">
    <wd-popup
      :model-value="modelValue"
      position="bottom"
      :close-on-click-modal="true"
      :safe-area-inset-bottom="true"
      :lock-scroll="true"
      :duration="180"
      custom-class="app-sheet-popup"
      custom-style="max-height:80vh;"
      @after-enter="onOpened"
      @update:model-value="onUpdate"
    >
      <view ref="rootRef" class="demo-panel">
        <view class="demo-panel-grip" aria-hidden="true" />
        <view class="demo-panel-head">
          <text class="demo-panel-title">演示控制（仅开发环境）</text>
          <view class="demo-panel-close" role="button" data-kbd-own="true" tabindex="0" aria-label="关闭" @click="close" @keydown.enter.prevent="close" @keydown.space.prevent="close">
            <UniIcons type="close" :size="18" color="#a7b5aa" />
          </view>
        </view>
        <view class="demo-panel-body">
          <text class="demo-panel-note">当前为本地演示数据：内容仅供界面演示，不代表真实路线、天气或账号服务；刷新页面后新增/修改的数据将重置。</text>

          <view v-for="item in switches" :key="item.key" class="demo-panel-row">
            <view class="demo-panel-row-text">
              <text class="demo-panel-row-label">{{ item.label }}</text>
              <text class="demo-panel-row-desc">{{ item.desc }}</text>
            </view>
            <wd-switch
              :model-value="panelState[item.key]"
              size="22px"
              @update:model-value="(v: boolean) => (panelState[item.key] = v)"
            />
          </view>

          <view class="demo-panel-actions">
            <AppButton variant="ghost" size="sm" @click="onInvalidateLogin">使当前登录失效</AppButton>
            <AppButton variant="ghost" size="sm" @click="onClearBusiness">清空业务数据</AppButton>
            <AppButton variant="danger" size="sm" @click="onResetAll">重置演示数据</AppButton>
          </view>
          <text class="demo-panel-foot">开关与数据全部保存在内存中，刷新页面即恢复默认。</text>
        </view>
      </view>
    </wd-popup>
  </wd-config-provider>
</template>

<script setup lang="ts">
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import { onUnmounted, ref } from 'vue';
import AppButton from './ui/AppButton.vue';
import { showToast, showConfirm } from './ui/feedback';
import { captureFocus, focusFirst, installFocusTrap, restoreFocus } from './ui/popup-focus';
import { wotThemeVars } from '@/theme/wot-theme';
import { panelState, panelInvalidateLogin, panelClearBusiness, panelResetAll } from '@/demo/demo-panel';
import { getClientId } from '@/api/http';
import { getToken } from '@/store/session';
import { detectPlatform } from '@/config/platforms';

withDefaults(defineProps<{ modelValue: boolean }>(), { modelValue: false });

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
}>();

const themeVars = wotThemeVars;
const rootRef = ref<unknown>(null);
let savedFocus: unknown = null;
let uninstallTrap: (() => void) | null = null;

const switches = [
  { key: 'failNext', label: '下一次请求失败', desc: '注入一次网络错误，演示错误态与重试' },
  { key: 'weatherDown', label: '天气不可用', desc: 'weather 与方案天气强制 available:false' },
  { key: 'severeWeather', label: '演示恶劣天气日', desc: '窗口第 2 天雷暴 + 强降水预警' },
  { key: 'slowMo', label: '慢速网络 ×3', desc: '全部延迟乘 3，观察 loading/骨架' },
  { key: 'emptyPlan', label: '规划返回空方案', desc: 'options:[]，演示标准空态' },
] as const;

function resolveRoot(): unknown {
  // #ifdef H5
  const raw = rootRef.value as { $el?: unknown } | null;
  return raw && typeof raw === 'object' && '$el' in raw ? raw.$el : raw;
  // #endif
  // #ifndef H5
  return null;
  // #endif
}

function onOpened(): void {
  savedFocus = captureFocus();
  const root = resolveRoot();
  focusFirst(root);
  uninstallTrap = installFocusTrap(root, close);
}

function teardownFocus(): void {
  if (uninstallTrap) {
    uninstallTrap();
    uninstallTrap = null;
  }
  restoreFocus(savedFocus);
  savedFocus = null;
}

function close(): void {
  teardownFocus();
  emit('update:modelValue', false);
}

function onUpdate(value: boolean): void {
  if (!value) close();
}

function onInvalidateLogin(): void {
  const ok = panelInvalidateLogin({
    clientId: getClientId(),
    platform: detectPlatform(),
    token: getToken(),
    userAgent: 'demo-panel',
  });
  showToast(ok ? '当前登录已失效，下次请求将返回 401' : '当前没有已登录的演示会话', ok ? 'success' : 'info');
}

async function onClearBusiness(): Promise<void> {
  const ok = await showConfirm({
    title: '清空业务数据？',
    msg: '将清空演示层的装备、行程与足垫记录（保留账号），用于演示空态。',
    confirmButtonText: '清空',
  });
  if (!ok) return;
  panelClearBusiness();
  showToast('业务数据已清空', 'success');
}

async function onResetAll(): Promise<void> {
  const ok = await showConfirm({
    title: '重置演示数据？',
    msg: '将清空全部内存数据（含账号与开关）并恢复种子路线，刷新前不可撤销。',
    confirmButtonText: '重置',
  });
  if (!ok) return;
  panelResetAll();
  showToast('演示数据已重置', 'success');
}

onUnmounted(() => {
  if (uninstallTrap) uninstallTrap();
});
</script>

<style scoped>
.demo-panel {
  display: flex;
  flex-direction: column;
  max-height: 80vh;
}
.demo-panel-grip {
  width: 36px;
  height: 4px;
  border-radius: var(--he-radius-pill);
  background: rgba(255, 255, 255, 0.22);
  margin: 10px auto 0;
}
.demo-panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 12px 6px 20px;
}
.demo-panel-title {
  font-size: var(--he-fs-16);
  font-weight: 700;
  color: var(--he-color-text);
}
.demo-panel-close {
  width: var(--he-touch-min);
  height: var(--he-touch-min);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--he-control-radius);
}
.demo-panel-close:active {
  background: rgba(255, 255, 255, 0.06);
}
.demo-panel-body {
  padding: 4px 20px 20px;
  overflow-y: auto;
  min-height: 0;
}
.demo-panel-note {
  display: block;
  font-size: var(--he-fs-12);
  color: var(--he-color-warning);
  background: rgba(255, 209, 102, 0.08);
  border: 1px solid rgba(255, 209, 102, 0.36);
  border-radius: var(--he-control-radius);
  padding: 8px 12px;
  line-height: var(--he-leading-zh);
  margin-bottom: 12px;
}
.demo-panel-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: var(--he-touch-min);
  padding: 6px 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
.demo-panel-row-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.demo-panel-row-label {
  font-size: var(--he-fs-13);
  color: var(--he-color-text);
}
.demo-panel-row-desc {
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
}
.demo-panel-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}
.demo-panel-foot {
  display: block;
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
  margin-top: 12px;
}
</style>