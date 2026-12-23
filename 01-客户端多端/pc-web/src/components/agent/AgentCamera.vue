<!-- 拍照识别装备（components/agent/AgentCamera.vue）
  职责：Agent 输入行「相机」按钮与识别流程 Sheet：选择/拍摄 1 张图片 → 前端压缩（长边 ≤1600、质量 0.8）→ 预览确认 →
  上传 /api/agent/gear-scan 识别 → 可编辑确认卡（勾选、改名、类别 10 类枚举、品牌/预估参考价/备注；低置信橙色描边默认不勾选）→
  只把勾选条目经 POST /api/gear/bulk 入库 → 成功「已入库 N 件」并通知父级刷新台账/插入对话卡片。
  红线：图片只在请求内存中流转，不写本地持久化、不上传公开空间；未识别/失败/未配置均给出重试与手动登记出口；
  绝不编造识别结果；文案不涉及医疗或安全功效。前端从不持有模型密钥。 -->
<template>
  <view class="cam-wrap">
    <view
      v-if="!hideTrigger"
      class="cam-btn"
      role="button"
      tabindex="0"
      aria-label="拍照识别装备"
      :aria-disabled="disabled"
      @click="startPick"
      @keydown.enter.prevent="startPick"
      @keydown.space.prevent="startPick"
    >
      <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
        <path d="M4 8.5A2.5 2.5 0 0 1 6.5 6h1.7l1.2-2h4.2l1.2 2h1.7A2.5 2.5 0 0 1 20 8.5v8A2.5 2.5 0 0 1 17.5 19h-11A2.5 2.5 0 0 1 4 16.5Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" />
        <circle cx="12" cy="12.5" r="3.4" fill="none" stroke="currentColor" stroke-width="2" />
      </svg>
    </view>

    <!-- 全屏识别流程 Sheet -->
    <view v-if="open" class="cam-overlay" @click.self="closeAll">
      <view class="cam-sheet" role="dialog" aria-label="拍照识别装备">
        <view class="cam-head">
          <text class="cam-title">{{ sheetTitle }}</text>
          <view class="cam-close" role="button" tabindex="0" aria-label="关闭识别" @click="closeAll" @keydown.enter.prevent="closeAll"><UniIcons type="closeempty" size="16" color="currentColor" /></view>
        </view>

        <!-- 预览 -->
        <view v-if="stage === 'preview'" class="cam-body">
          <image v-if="previewUrl" class="cam-preview" :src="previewUrl" mode="aspectFit" />
          <text class="cam-privacy">图片仅用于识别装备，不会公开或用于其他用途。</text>
          <input v-model="hint" class="cam-input" maxlength="100" placeholder="补充说明（可选，例如：这双鞋的品牌看不清）" aria-label="补充说明" />
          <view class="cam-actions">
            <AppButton variant="primary" size="md" icon="search" @click="runScan">开始识别</AppButton>
            <AppButton variant="ghost" size="md" icon="camera" @click="startPick">重拍 / 重选</AppButton>
            <AppButton variant="text" size="md" @click="closeAll">取消</AppButton>
          </view>
        </view>

        <!-- 上传识别中 -->
        <view v-else-if="stage === 'uploading'" class="cam-body">
          <view class="cam-scanning">
            <view class="cam-scan-art"><svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true"><rect x="10" y="14" width="44" height="38" rx="8" fill="none" stroke="currentColor" stroke-width="3" /><circle cx="32" cy="33" r="8" fill="none" stroke="currentColor" stroke-width="3" /><path d="M22 14l3-5h14l3 5" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round" /></svg></view>
            <text class="cam-status">AI 正在识别装备…</text>
            <text class="cam-sub">图片仅用于本次识别，处理完成后立即释放</text>
          </view>
          <view class="cam-actions"><AppButton variant="ghost" size="md" @click="cancelScan">取消识别</AppButton></view>
        </view>

        <!-- 失败 -->
        <view v-else-if="stage === 'error'" class="cam-body">
          <text class="cam-error-title">{{ errorTitle }}</text>
          <text class="cam-error-msg">{{ errorMessage }}</text>
          <view class="cam-actions">
            <AppButton variant="primary" size="md" icon="refresh" @click="retryScan">重试</AppButton>
            <AppButton variant="ghost" size="md" icon="edit" @click="goManual">手动登记</AppButton>
            <AppButton variant="text" size="md" @click="closeAll">取消</AppButton>
          </view>
        </view>

        <!-- 确认卡 -->
        <view v-else-if="stage === 'result' || stage === 'saving' || stage === 'done'" class="cam-body">
          <view v-if="stage === 'done'" class="cam-done">
            <text class="cam-done-title">已入库 {{ savedCount }} 件装备</text>
            <text class="cam-sub">台账与汇总条已更新。</text>
            <view class="cam-actions">
              <AppButton variant="primary" size="md" icon="gear" @click="goMyGear">查看我的装备</AppButton>
              <AppButton variant="ghost" size="md" @click="closeAll">完成</AppButton>
            </view>
          </view>
          <template v-else>
            <text class="cam-scene">{{ result?.sceneNote || '识别到以下装备，请核对后勾选入库' }}</text>
            <view v-if="!result?.items?.length" class="cam-empty">
              <text class="cam-error-msg">没认出户外装备，换个角度或光线重拍，或手动登记。</text>
              <view class="cam-actions">
                <AppButton variant="primary" size="md" icon="camera" @click="startPick">重新拍照</AppButton>
                <AppButton variant="ghost" size="md" icon="edit" @click="goManual">手动登记</AppButton>
              </view>
            </view>
            <scroll-view v-else scroll-y class="cam-list">
              <view v-for="(item, index) in editable" :key="index" class="scan-item" :class="{ uncertain: item.lowConfidence }">
                <view class="scan-head">
                  <!-- 勾选态用 CSS 伪元素绘制：避免点击瞬间插入/移除 SVG 导致 uni-h5 合成事件取不到 event.target -->
                  <view
                    class="scan-check" :class="{ on: item.checked }" role="checkbox" tabindex="0"
                    :aria-checked="item.checked ? 'true' : 'false'" :aria-label="'勾选 ' + item.name"
                    @click="item.checked = !item.checked" @keydown.enter.prevent="item.checked = !item.checked" @keydown.space.prevent="item.checked = !item.checked"
                  />
                  <input v-model="item.name" class="scan-name" maxlength="40" :aria-label="'装备名称 ' + (index + 1)" />
                  <text v-if="item.lowConfidence" class="scan-flag">请核对</text>
                </view>
                <view class="scan-row">
                  <text class="scan-label">类别</text>
                  <picker :range="categories" :value="item.categoryIndex" @change="onPickCategory(index, $event)">
                    <view class="scan-picker">{{ item.category }} ▾</view>
                  </picker>
                  <text class="scan-conf">置信度 {{ Math.round(item.confidence * 100) }}%</text>
                </view>
                <view class="scan-row">
                  <text class="scan-label">品牌/型号</text>
                  <input v-model="item.brandModel" class="scan-input" maxlength="80" placeholder="可留空" :aria-label="'品牌或型号 ' + (index + 1)" />
                </view>
                <view class="scan-row">
                  <text class="scan-label">预估参考价</text>
                  <input v-model="item.priceText" class="scan-input scan-price" type="digit" maxlength="8" placeholder="可留空" :aria-label="'预估参考价 ' + (index + 1)" />
                  <text class="scan-est">预估，请核对</text>
                </view>
                <view class="scan-row">
                  <text class="scan-label">成色</text>
                  <text class="scan-cond">{{ conditionLabel(item.condition) }}（仅展示）</text>
                </view>
                <input v-model="item.notes" class="scan-input scan-notes" maxlength="200" placeholder="备注（可修改）" :aria-label="'备注 ' + (index + 1)" />
                <text v-if="item.lowConfidence" class="scan-reason">该条目置信度较低或模型标注不确定，请核对后再勾选入库。</text>
              </view>
            </scroll-view>
            <text v-if="result?.uncertain?.length" class="cam-uncertain">不确定项：{{ result.uncertain.join('；') }}</text>
            <view class="cam-actions">
              <AppButton variant="primary" size="md" icon="checkmarkempty" :loading="stage === 'saving'" :disabled="!selectedCount" loading-text="入库中…" @click="saveSelected">全部入库（{{ selectedCount }} 件）</AppButton>
              <AppButton variant="ghost" size="md" icon="camera" @click="startPick">重新拍照</AppButton>
              <AppButton variant="text" size="md" @click="closeAll">取消</AppButton>
            </view>
          </template>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, onUnmounted, reactive, ref } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import AppButton from '@/components/ui/AppButton.vue';
import { showToast } from '@/components/ui/feedback';
import { bulkCreateGear, scanGearImage } from '@/api';
import { upload } from '@/api/http';
import { navigateSafe, withQuery } from '@/services/nav';
import type { GearScanItem, GearScanResult } from '@/types';

const props = withDefaults(defineProps<{ disabled?: boolean; hideTrigger?: boolean }>(), { disabled: false, hideTrigger: false });
const emit = defineEmits<{
  (e: 'scanned', result: GearScanResult): void;
  (e: 'saved', payload: { scanId: string; count: number }): void;
}>();

const categories = ['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他'];
const stage = ref<'idle' | 'preview' | 'uploading' | 'result' | 'saving' | 'done' | 'error'>('idle');
const open = ref(false);
const previewUrl = ref('');
const hint = ref('');
const result = ref<GearScanResult | null>(null);
const savedCount = ref(0);
const errorTitle = ref('识别失败');
const errorMessage = ref('');
let picked: { blob?: Blob; path?: string; filename: string; size: number } | null = null;
let abortController: { cancelled: boolean } | null = null;

interface EditableItem extends GearScanItem {
  checked: boolean;
  categoryIndex: number;
  brandModel: string;
  priceText: string;
  lowConfidence: boolean;
  notes: string;
}
const editable = reactive<EditableItem[]>([]);
const selectedCount = computed(() => editable.filter((item) => item.checked).length);
const sheetTitle = computed(() => {
  if (stage.value === 'preview') return '确认这张装备照片';
  if (stage.value === 'uploading') return '正在识别装备';
  if (stage.value === 'done') return '入库完成';
  if (stage.value === 'error') return '识别未完成';
  return '确认识别结果';
});

function resetFlow(): void {
  if (previewUrl.value.startsWith('blob:')) {
    // #ifdef H5
    try { URL.revokeObjectURL(previewUrl.value); } catch { /* noop */ }
    // #endif
  }
  previewUrl.value = '';
  hint.value = '';
  result.value = null;
  editable.splice(0, editable.length);
  picked = null;
  abortController = null;
}
function closeAll(): void {
  abortController && (abortController.cancelled = true);
  open.value = false;
  stage.value = 'idle';
  resetFlow();
}
function startPick(): void {
  if (props.disabled) return;
  resetFlow();
  // #ifdef H5
  if (typeof document === 'undefined') return;
  const input = document.createElement('input');
  input.type = 'file';
  input.accept = 'image/jpeg,image/png,image/webp,image/heic,.heic';
  input.style.display = 'none';
  input.onchange = () => {
    const file = input.files && input.files[0];
    document.body.removeChild(input);
    if (file) void handleFile(file);
  };
  document.body.appendChild(input);
  input.click();
  // #endif
  // #ifndef H5
  uni.chooseImage({
    count: 1,
    sizeType: ['compressed'],
    sourceType: ['camera', 'album'],
    success: (res: any) => {
      const path = res.tempFilePaths?.[0] || '';
      const size = res.tempFiles?.[0]?.size || 0;
      if (!path) return;
      if (size > 8 * 1024 * 1024) { open.value = true; fail('IMAGE_TOO_LARGE', '图片超过 8MB，请重拍或选择更小的照片', '图片过大'); return; }
      picked = { path, filename: 'gear.jpg', size };
      previewUrl.value = path;
      open.value = true;
      stage.value = 'preview';
    },
  });
  // #endif
}

// #ifdef H5
async function compressImage(file: File): Promise<Blob> {
  const isHeic = /heic|heif/i.test(file.type) || /\.heic$/i.test(file.name);
  // HEIC 浏览器多数不能解码：体积可控时直接原图上传（后端按魔数校验）
  if (isHeic || typeof document === 'undefined') return file;
  try {
    const url = URL.createObjectURL(file);
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const el = new Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error('decode'));
      el.src = url;
    });
    const maxEdge = 1600;
    const scale = Math.min(1, maxEdge / Math.max(img.naturalWidth, img.naturalHeight));
    const w = Math.max(1, Math.round(img.naturalWidth * scale));
    const h = Math.max(1, Math.round(img.naturalHeight * scale));
    const canvas = document.createElement('canvas');
    canvas.width = w; canvas.height = h;
    const ctx = canvas.getContext('2d');
    if (!ctx) { URL.revokeObjectURL(url); return file; }
    ctx.drawImage(img, 0, 0, w, h);
    URL.revokeObjectURL(url);
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.8));
    if (!blob) return file;
    return blob.size < file.size ? blob : file;
  } catch {
    return file;
  }
}

async function handleFile(file: File): Promise<void> {
  if (!/^image\/(jpeg|png|webp|heic|heif)$/i.test(file.type) && !/\.(jpe?g|png|webp|heic)$/i.test(file.name)) {
    open.value = true; stage.value = 'error';
    fail('INVALID_IMAGE', '仅支持 JPG / PNG / WebP / HEIC 图片，请重新选择。', '格式不支持');
    return;
  }
  const blob = await compressImage(file);
  if (blob.size > 8 * 1024 * 1024) {
    open.value = true; stage.value = 'error';
    fail('IMAGE_TOO_LARGE', '压缩后图片仍超过 8MB，请换一张照片或手动登记。', '图片过大');
    return;
  }
  picked = { blob, filename: blob.type === 'image/png' ? 'gear.png' : blob.type === 'image/webp' ? 'gear.webp' : 'gear.jpg', size: blob.size };
  previewUrl.value = URL.createObjectURL(blob);
  open.value = true;
  stage.value = 'preview';
}
// #endif

function fail(code: string, message: string, title: string): void {
  errorTitle.value = title;
  errorMessage.value = message;
  stage.value = 'error';
  void code;
}

async function runScan(): Promise<void> {
  if (!picked) { startPick(); return; }
  stage.value = 'uploading';
  const controller = { cancelled: false };
  abortController = controller;
  const timeout = setTimeout(() => {
    if (controller.cancelled || stage.value !== 'uploading') return;
    controller.cancelled = true;
    fail('VISION_TIMEOUT', '识别超过 30 秒未完成，请重试或手动登记。', '识别超时');
  }, 30500);
  try {
    let scan: GearScanResult;
    if (picked.blob) {
      scan = await scanGearImage(picked.blob, picked.filename, hint.value);
    } else {
      // #ifndef H5
      const form: Record<string, string> = {};
      if (hint.value.trim()) form.hint = hint.value.trim().slice(0, 100);
      scan = await upload<GearScanResult>('/api/agent/gear-scan', picked.path || '', picked.filename, 'image', form);
      // #endif
      // #ifdef H5
      throw new Error('missing image');
      // #endif
    }
    clearTimeout(timeout);
    if (controller.cancelled) return;
    result.value = scan;
    fillEditable(scan);
    stage.value = 'result';
    emit('scanned', scan);
  } catch (error) {
    clearTimeout(timeout);
    if (controller.cancelled) return;
    const err = error as Error & { code?: string; status?: number };
    const code = err.code || (err.status === 413 ? 'IMAGE_TOO_LARGE' : err.status === 503 ? 'VISION_UNAVAILABLE' : '');
    if (code === 'IMAGE_TOO_LARGE') fail(code, '图片过大，请压缩或换一张照片后重试，也可手动登记。', '图片过大');
    else if (code === 'INVALID_IMAGE') fail(code, '图片格式不支持，请重新选择 JPG / PNG / WebP / HEIC 图片。', '格式不支持');
    else if (code === 'VISION_UNAVAILABLE') fail(code, '识别服务暂不可用，可手动登记装备。', '识别服务不可用');
    else if (code === 'VISION_UNREADABLE') fail(code, '没看清，换个角度再拍一张，或手动登记。', '没看清');
    else if (code === 'VISION_FAILED') fail(code, '识别服务调用失败，请重试或手动登记。', '识别失败');
    else if (code === 'RATE_LIMITED') fail(code, err.message || '识别太频繁，请稍后再试或手动登记。', '识别太频繁');
    else fail(code || 'VISION_FAILED', err.message || '识别失败，请重试或手动登记。', '识别失败');
  }
}
function cancelScan(): void {
  if (abortController) abortController.cancelled = true;
  stage.value = 'preview';
}
function retryScan(): void {
  if (picked) void runScan(); else startPick();
}
function fillEditable(scan: GearScanResult): void {
  editable.splice(0, editable.length);
  for (const item of scan.items) {
    const category = categories.includes(item.category) ? item.category : '其他';
    const low = Number(item.confidence) < 0.6 || scan.uncertain.some((note) => note.includes(item.name));
    editable.push({
      ...item,
      category,
      categoryIndex: categories.indexOf(category),
      brandModel: [item.brand, item.model].filter(Boolean).join(' / '),
      priceText: item.estimatedPrice !== null && item.estimatedPrice !== undefined ? String(item.estimatedPrice) : '',
      notes: item.notes || '',
      lowConfidence: low,
      checked: !low,
    });
  }
}
function conditionLabel(value: string): string {
  return ({ new: '全新', good: '良好', worn: '有磨损', unknown: '不确定' } as Record<string, string>)[value] || '不确定';
}
function onPickCategory(index: number, event: { detail: { value: number | string } }): void {
  const idx = Number(event.detail.value) || 0;
  editable[index].categoryIndex = idx;
  editable[index].category = categories[idx] || '其他';
}

async function saveSelected(): Promise<void> {
  const chosen = editable.filter((item) => item.checked);
  if (!chosen.length || stage.value === 'saving') return;
  stage.value = 'saving';
  const payload = chosen.map((item) => {
    const price = Number(item.priceText);
    const notesParts = [
      item.model ? `型号 ${item.model}` : '',
      `成色：${conditionLabel(item.condition)}（AI 识别参考）`,
      item.notes,
    ].filter(Boolean).join('；').slice(0, 300);
    return {
      name: item.name.trim().slice(0, 80),
      category: item.category,
      brand: item.brandModel.split('/')[0].trim().slice(0, 60),
      notes: notesParts,
      purchasePrice: Number.isFinite(price) && price >= 0 ? price : 0,
    };
  });
  if (payload.some((item) => !item.name)) {
    stage.value = 'result';
    showToast('存在未填写名称的装备，请补充或取消勾选', 'warning');
    return;
  }
  try {
    const saved = await bulkCreateGear(payload);
    savedCount.value = saved.count;
    stage.value = 'done';
    showToast(`已入库 ${saved.count} 件装备`, 'success');
    const scanId = result.value?.scanId || '';
    emit('saved', { scanId, count: saved.count });
  } catch (error) {
    stage.value = 'result';
    showToast(error instanceof Error ? error.message : '入库失败，请重试', 'error');
  }
}
function goManual(): void {
  closeAll();
  navigateSafe(withQuery('/pages/gear/gear', { manual: '1' }));
}
function goMyGear(): void {
  closeAll();
  navigateSafe('/pages/gear/gear');
}
onUnmounted(() => {
  if (abortController) abortController.cancelled = true;
  if (previewUrl.value.startsWith('blob:')) {
    // #ifdef H5
    try { URL.revokeObjectURL(previewUrl.value); } catch { /* noop */ }
    // #endif
  }
});
// 供装备页页头「拍照入库」贴纸按钮直接唤起选图
defineExpose({ startPick });
</script>

<style scoped>
.cam-wrap { flex: none; }
.cam-btn {
  width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center;
  background: var(--he-color-panel); color: var(--he-color-text); border: 2px solid var(--he-color-border);
  box-shadow: 2px 2px 0 var(--pop-ink); cursor: pointer;
}
.cam-btn:focus-visible { outline: 3px solid #FF6B3A; outline-offset: 2px; }
.cam-btn:active { transform: translate(1px, 1px); box-shadow: 1px 1px 0 var(--pop-ink); }
.cam-overlay { position: fixed; inset: 0; z-index: 130; background: rgba(10, 20, 15, 0.5); display: flex; align-items: flex-end; justify-content: center; padding: 24px 12px calc(16px + env(safe-area-inset-bottom)); }
.cam-sheet { width: min(680px, 100%); max-height: 88vh; overflow-y: auto; background: var(--he-color-panel); color: var(--he-color-text); border: 2.5px solid var(--he-color-border); border-radius: 26px; box-shadow: 6px 6px 0 var(--pop-ink); padding: 16px; display: flex; flex-direction: column; gap: 12px; }
.cam-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.cam-title { font-size: 17px; font-weight: 800; color: var(--he-color-text); }
.cam-close { width: 44px; height: 44px; display: grid; place-items: center; border: 2px solid var(--he-color-border); border-radius: 50%; background: var(--he-color-panel); color: var(--he-color-text); cursor: pointer; }
.cam-body { display: flex; flex-direction: column; gap: 10px; }
.cam-preview { width: 100%; height: 220px; border-radius: 18px; border: 2px solid var(--he-color-border); background: var(--he-color-surface); }
.cam-privacy, .cam-sub, .cam-est, .cam-conf, .cam-cond { font-size: 12px; color: var(--he-color-muted); line-height: 1.6; }
.cam-input, .scan-input, .scan-name { min-height: 44px; border: 2px solid var(--he-color-border); border-radius: 999px; padding: 0 14px; font-size: 13px; font-weight: 600; color: var(--he-color-text); background: var(--he-color-panel); box-sizing: border-box; }
.cam-input:focus, .scan-input:focus, .scan-name:focus { border-color: var(--he-color-accent); outline: 3px solid #FF6B3A; outline-offset: 1px; }
.cam-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.cam-scanning { display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 18px 0; text-align: center; }
.cam-scan-art { width: 84px; height: 84px; border-radius: 24px; background: var(--he-color-accent); color: var(--he-color-on-accent); border: 2px solid var(--he-color-border); display: grid; place-items: center; animation: cam-bob 1.2s ease-in-out infinite alternate; }
.cam-status { font-size: 15px; font-weight: 800; color: var(--he-color-text); }
.cam-error-title { font-size: 15px; font-weight: 800; color: var(--he-color-danger); }
.cam-error-msg { font-size: 13px; line-height: 1.7; color: var(--he-color-text); }
.cam-scene { font-size: 13px; font-weight: 700; color: var(--he-color-text); }
.cam-empty { display: flex; flex-direction: column; gap: 10px; }
.cam-list { max-height: 46vh; }
.scan-item { border: 2px solid var(--he-color-border); border-radius: 20px; padding: 12px; margin-bottom: 10px; display: flex; flex-direction: column; gap: 8px; background: var(--he-color-panel); }
.scan-item.uncertain { border-color: var(--he-color-caution); box-shadow: 0 0 0 2px rgba(255, 107, 58, 0.22); }
.scan-head { display: flex; align-items: center; gap: 8px; }
.scan-check { width: 30px; height: 30px; min-width: 30px; border-radius: 9px; border: 2px solid var(--he-color-border); background: var(--he-color-panel); color: var(--he-color-on-accent); display: grid; place-items: center; cursor: pointer; }
.scan-check.on { background: var(--he-color-accent); }
.scan-check.on::after { content: ''; width: 7px; height: 12px; border: solid var(--he-color-on-accent, #14261C); border-width: 0 2.5px 2.5px 0; transform: rotate(45deg); margin-top: -3px; }
.scan-name { flex: 1; min-width: 0; font-weight: 800; }
.scan-flag { font-size: 11px; font-weight: 800; color: #81340D; background: #FFE2C9; border: 1.5px solid var(--he-color-caution); border-radius: 999px; padding: 2px 8px; white-space: nowrap; }
.scan-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.scan-label { font-size: 12px; font-weight: 700; color: var(--he-color-muted); min-width: 68px; }
.scan-picker { min-height: 40px; display: inline-flex; align-items: center; padding: 0 12px; border-radius: 999px; border: 2px solid var(--he-color-border); font-size: 13px; font-weight: 700; color: var(--he-color-text); background: var(--he-color-surface); }
.scan-input { flex: 1; min-width: 110px; font-weight: 600; }
.scan-price { max-width: 120px; }
.scan-notes { width: 100%; }
.scan-reason { font-size: 12px; color: #81340D; font-weight: 700; }
.cam-uncertain { font-size: 12px; color: var(--he-color-muted); line-height: 1.6; }
.cam-done { display: flex; flex-direction: column; gap: 10px; }
.cam-done-title { font-size: 18px; font-weight: 800; color: var(--he-color-text); }
@keyframes cam-bob { from { transform: translateY(0); } to { transform: translateY(-6px); } }
@media (prefers-reduced-motion: reduce) { .cam-scan-art { animation: none; } }
</style>
