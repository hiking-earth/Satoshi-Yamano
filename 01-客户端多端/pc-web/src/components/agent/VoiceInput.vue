<!-- 语音输入（components/agent/VoiceInput.vue）
  职责：Agent 输入行的麦克风按钮与录音浮层：按住/点击开始录音（H5 MediaRecorder / 小程序 RecorderManager），
  显示波形与计时，上滑或 Esc 取消，松手/停止后上传 /api/agent/transcribe 转写并把文本回填输入框（不自动发送）。
  红线：音频只在请求内存中提交、不落盘；转写失败保留输入框并提示原因；权限被拒提示开启方式；不做任何"常见语音转写"伪造。 -->
<template>
  <view class="voice-wrap">
    <view
      class="voice-btn"
      :class="{ recording: state === 'recording', busy: state === 'transcribing' || state === 'requesting' }"
      role="button"
      tabindex="0"
      aria-label="语音输入"
      :aria-pressed="state === 'recording'"
      @pointerdown.prevent="onDown"
      @pointerup.prevent="onUp"
      @pointercancel.prevent="onCancel"
      @pointerleave="onLeave"
      @touchmove.stop.prevent="onMove"
      @keydown.enter.prevent="onKeyToggle"
      @keydown.space.prevent="onKeyToggle"
    >
      <svg v-if="state !== 'recording' && state !== 'transcribing'" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
        <rect x="9" y="3" width="6" height="11" rx="3" fill="none" stroke="currentColor" stroke-width="2" />
        <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
      </svg>
      <svg v-else-if="state === 'recording'" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><rect x="6" y="6" width="12" height="12" rx="2.5" fill="currentColor" /></svg>
      <view v-else class="voice-dots"><view class="dot" /><view class="dot" /><view class="dot" /></view>
    </view>

    <!-- 录音浮层（全屏轻遮罩，含波形/计时/取消提示） -->
    <view v-if="overlayVisible" class="voice-overlay" @touchmove.stop.prevent>
      <view class="voice-panel" :class="{ cancel: cancelArmed }">
        <view v-if="state === 'recording'" class="voice-bars" aria-hidden="true">
          <view v-for="i in 9" :key="i" class="bar" :style="{ height: barHeight(i) + 'px', animationDelay: (i * 0.08) + 's' }" />
        </view>
        <view v-if="state === 'recording'" class="voice-time">{{ timeText }}</view>
        <text v-if="state === 'recording'" class="voice-hint">{{ cancelArmed ? '松开手指，取消发送' : '松开发送 · 上滑取消' }}</text>
        <text v-else-if="state === 'transcribing'" class="voice-hint">正在转写…</text>
        <text v-else-if="state === 'requesting'" class="voice-hint">正在请求麦克风权限…</text>
        <view v-if="state === 'recording' || state === 'transcribing'" class="voice-cancel-row">
          <AppButton variant="ghost" size="sm" @click="cancelAll">取消</AppButton>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import AppButton from '@/components/ui/AppButton.vue';
import { showNotify, showToast } from '@/components/ui/feedback';
import { transcribeAudio } from '@/api';
import { upload } from '@/api/http';

const props = withDefaults(defineProps<{ disabled?: boolean; maxChars?: number }>(), { disabled: false, maxChars: 500 });
const emit = defineEmits<{ (e: 'text', text: string): void }>();

const state = ref<'idle' | 'requesting' | 'recording' | 'transcribing'>('idle');
const seconds = ref(0);
const cancelArmed = ref(false);
const overlayVisible = computed(() => state.value === 'recording' || state.value === 'transcribing' || state.value === 'requesting');
const timeText = computed(() => {
  const m = Math.floor(seconds.value / 60);
  const s = seconds.value % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
});
function barHeight(i: number): number {
  // 静态波形（reduced-motion 时 CSS 关闭动画）：高度按索引错落，不影响真实音量解析
  return 8 + ((i * 7) % 22);
}

let holdStart = 0;
let openedAt = 0;
let tapMode = false;
let cancelRequested = false;
let pointerStartY = 0;
let timer: ReturnType<typeof setInterval> | undefined;
let autoStop: ReturnType<typeof setTimeout> | undefined;
const MAX_MS = 60000;
const MIN_MS = 600;

/* —— H5 MediaRecorder 状态 —— */
// #ifdef H5
let mediaRecorder: MediaRecorder | null = null;
let mediaStream: MediaStream | null = null;
let chunks: Blob[] = [];
let startedAt = 0;
let mimeUsed = 'audio/webm';
function pickMime(): string {
  const candidates = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus'];
  const MR = (window as unknown as { MediaRecorder?: typeof MediaRecorder }).MediaRecorder;
  if (!MR || typeof MR.isTypeSupported !== 'function') return 'audio/webm';
  return candidates.find((type) => MR.isTypeSupported(type)) || 'audio/webm';
}
// #endif
// #ifndef H5
// 小程序/App：RecorderManager（16k 单声道 mp3，最长 60 秒）
let recorder: UniApp.RecorderManager | null = null;
let recorderStartedAt = 0;
// #endif

function clearTimers(): void {
  if (timer) { clearInterval(timer); timer = undefined; }
  if (autoStop) { clearTimeout(autoStop); autoStop = undefined; }
}

function startTicker(): void {
  clearTimers();
  seconds.value = 0;
  timer = setInterval(() => {
    seconds.value = Math.min(60, Math.floor((Date.now() - holdStart) / 1000));
  }, 200);
  autoStop = setTimeout(() => { if (state.value === 'recording') void stopAndSend(); }, MAX_MS);
}

async function begin(): Promise<void> {
  if (props.disabled || state.value !== 'idle') return;
  state.value = 'requesting';
  cancelArmed.value = false;
  cancelRequested = false;
  // #ifdef H5
  if (typeof window === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
    state.value = 'idle';
    showNotify('当前环境不支持录音（需要 HTTPS 或 localhost），请直接用文字输入', 'warning');
    return;
  }
  try {
    const policy = (document as Document & { featurePolicy?: { allowsFeature(name: string): boolean } }).featurePolicy;
    if (policy && !policy.allowsFeature('microphone')) {
      state.value = 'idle';
      showNotify('当前页面策略未允许录音，请使用文字输入', 'warning');
      return;
    }
    mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    if (cancelRequested) { cleanupH5(); state.value = 'idle'; return; }
  } catch (error) {
    state.value = 'idle';
    const name = (error as { name?: string })?.name || '';
    showNotify(name === 'NotFoundError' ? '未找到麦克风，请改用文字输入' : name === 'NotAllowedError' ? '麦克风权限被拒绝，请在浏览器/系统设置中允许后重试，或直接输入文字' : '无法打开麦克风，请检查设备或改用文字输入', 'warning');
    return;
  }
  try {
    mimeUsed = pickMime();
    chunks = [];
    mediaRecorder = new MediaRecorder(mediaStream, { mimeType: mimeUsed });
    mediaRecorder.ondataavailable = (ev) => { if (ev.data && ev.data.size > 0) chunks.push(ev.data); };
    mediaRecorder.onerror = () => { cleanupH5(); state.value = 'idle'; showToast('录音出错，请重试', 'error'); };
    mediaRecorder.onstop = () => { void handleRecorded(); };
    mediaRecorder.start(200);
    holdStart = Date.now();
    openedAt = holdStart;
    state.value = 'recording';
    // 浮层出现后 pointerup 会落到遮罩上：用 window 级监听兜底（按钮自身的 @pointerup 仍保留）
    window.addEventListener('pointerup', onGlobalUp);
    window.addEventListener('pointermove', onGlobalMove);
    startTicker();
  } catch {
    cleanupH5();
    state.value = 'idle';
    showNotify('当前浏览器不支持录音，请直接输入文字', 'warning');
  }
  // #endif
  // #ifndef H5
  try {
    recorder = uni.getRecorderManager();
    recorder.onStart(() => { holdStart = Date.now(); state.value = 'recording'; startTicker(); });
    recorder.onError(() => { clearTimers(); state.value = 'idle'; showToast('录音失败，请检查麦克风权限', 'error'); });
    recorder.onStop((res: { tempFilePath: string; duration?: number }) => { void handleRecorderStop(res); });
    const auth = (await new Promise<string>((resolve) => {
      uni.authorize({ scope: 'scope.record', success: () => resolve('ok'), fail: () => resolve('deny') });
    })) as string;
    if (auth !== 'ok') {
      state.value = 'idle';
      showNotify('未授权麦克风，请在设置中开启「录音」权限后重试，或直接输入文字', 'warning');
      return;
    }
    recorder.start({ format: 'mp3', sampleRate: 16000, numberOfChannels: 1, encodeBitRate: 48000, duration: MAX_MS });
  } catch {
    state.value = 'idle';
    showNotify('当前端暂不支持录音，请直接输入文字', 'warning');
  }
  // #endif
}

// #ifdef H5
function cleanupH5(): void {
  clearTimers();
  try { mediaRecorder?.stop(); } catch { /* 已停止 */ }
  mediaRecorder = null;
  mediaStream?.getTracks().forEach((track) => track.stop());
  mediaStream = null;
}
async function handleRecorded(): Promise<void> {
  const duration = Date.now() - startedAt;
  const mime = mimeUsed.split(';')[0];
  const chunksCopy = chunks.slice();
  chunks = [];
  cleanupTracksOnly();
  if (cancelRequested) { chunks = []; state.value = 'idle'; return; }
  if (duration < MIN_MS) {
    state.value = 'idle';
    showToast('说话时间太短', 'warning');
    return;
  }
  const blob = new Blob(chunksCopy, { type: mime });
  if (blob.size > 5 * 1024 * 1024) {
    state.value = 'idle';
    showToast('录音文件过大，请控制在 60 秒内', 'warning');
    return;
  }
  const ext = mime.includes('mp4') ? 'mp4' : mime.includes('ogg') ? 'ogg' : 'webm';
  await sendToAsr({ kind: 'blob', blob, filename: `voice.${ext}`, durationMs: duration, mime });
}
function cleanupTracksOnly(): void {
  clearTimers();
  window.removeEventListener('pointerup', onGlobalUp);
  window.removeEventListener('pointermove', onGlobalMove);
  mediaStream?.getTracks().forEach((track) => track.stop());
  mediaStream = null;
  mediaRecorder = null;
}
function onGlobalUp(e: PointerEvent): void {
  if (state.value !== 'recording') return;
  const held = Date.now() - holdStart;
  if (cancelArmed.value) { cancelAll(); return; }
  if (held < 300 && tapMode === false && e.type === 'pointerup' && Date.now() - openedAt < 320) { tapMode = true; return; }
  void stopAndSend();
}
function onGlobalMove(e: PointerEvent): void {
  if (state.value !== 'recording') return;
  pointerStartY = pointerStartY || e.clientY;
  if (pointerStartY && pointerStartY - e.clientY > 60) cancelArmed.value = true;
}
// #endif

// #ifndef H5
async function handleRecorderStop(res: { tempFilePath: string; duration?: number }): Promise<void> {
  const duration = res.duration || (Date.now() - recorderStartedAt);
  cleanupRecorder();
  if (cancelRequested) { state.value = 'idle'; return; }
  if (duration < MIN_MS) { state.value = 'idle'; showToast('说话时间太短', 'warning'); return; }
  await sendToAsr({ kind: 'path', path: res.tempFilePath, filename: 'voice.mp3', durationMs: duration, mime: 'audio/mpeg' });
}
function cleanupRecorder(): void {
  clearTimers();
  recorder = null;
}
// #endif

type AsrSource = { kind: 'blob'; blob: Blob; filename: string; durationMs: number; mime: string } | { kind: 'path'; path: string; filename: string; durationMs: number; mime: string };
async function sendToAsr(src: AsrSource): Promise<void> {
  state.value = 'transcribing';
  startedAt = startedAt || Date.now();
  try {
    let text = '';
    if (src.kind === 'blob') {
      const result = await transcribeAudio(src.blob, src.filename, src.durationMs);
      text = result.text || '';
    } else {
      // #ifndef H5
      const result = await upload<{ text: string }>('/api/agent/transcribe', src.path, src.filename, 'audio', { durationMs: String(Math.round(src.durationMs)) });
      text = result.text || '';
      // #endif
    }
    if (!text.trim()) {
      showToast('没听清，再说一次', 'warning');
      state.value = 'idle';
      return;
    }
    // 输入框上限 500 字：由父组件截断并在超出时提示
    emit('text', text.slice(0, props.maxChars));
    state.value = 'idle';
    showToast('已转写到输入框，可编辑后发送', 'success');
  } catch (error) {
    state.value = 'idle';
    const message = error instanceof Error ? error.message : '语音转写失败，请重试或直接输入文字';
    showToast(message, 'error');
  }
}

async function stopAndSend(): Promise<void> {
  if (state.value !== 'recording') return;
  clearTimers();
  // 时长统一在 onstop 回调里按 holdStart 计算（H5 取 holdStart，小程序优先用 recorder 返回的 duration）
  // #ifdef H5
  startedAt = holdStart;
  if (mediaRecorder && mediaRecorder.state !== 'inactive') mediaRecorder.stop();
  // #endif
  // #ifndef H5
  recorderStartedAt = holdStart;
  try { recorder?.stop(); } catch { state.value = 'idle'; }
  // #endif
}

function cancelAll(): void {
  cancelRequested = true;
  // #ifdef H5
  if (typeof window !== 'undefined') { window.removeEventListener('pointerup', onGlobalUp); window.removeEventListener('pointermove', onGlobalMove); }
  // #endif
  cancelArmed.value = true;
  clearTimers();
  if (state.value === 'recording') {
    // #ifdef H5
    try { mediaRecorder?.stop(); } catch { state.value = 'idle'; }
    // #endif
    // #ifndef H5
    try { recorder?.stop(); } catch { state.value = 'idle'; }
    // #endif
  } else if (state.value === 'transcribing' || state.value === 'requesting') {
    cleanupTracksOnlySafe();
    state.value = 'idle';
  }
}
function cleanupTracksOnlySafe(): void {
  // #ifdef H5
  cleanupTracksOnly();
  // #endif
  state.value = 'idle';
}

/* —— 指针交互：按住说话；短按切换模式（再次点击停止） —— */
function onDown(e: PointerEvent): void {
  if (props.disabled) return;
  if (state.value === 'recording') { void stopAndSend(); return; }
  if (state.value !== 'idle') return;
  // 录音浮层是 fixed 全屏元素，会盖住按钮；捕获指针，保证松手/取消事件仍回到按钮
  try { (e.currentTarget as HTMLElement | null)?.setPointerCapture?.(e.pointerId); } catch { /* 不支持时靠取消按钮兜底 */ }
  pointerStartY = e.clientY || 0;
  holdStart = Date.now();
  tapMode = false;
  void begin().then(() => {
    // 若按下不足 300ms 即松开，则由 onUp 判断为点击模式继续录音
  });
}
function onUp(_e: PointerEvent): void {
  if (state.value !== 'recording') return;
  const held = Date.now() - holdStart;
  if (held < 300) { tapMode = true; return; }
  if (cancelArmed.value) { cancelAll(); return; }
  void stopAndSend();
}
function onMove(e: TouchEvent | PointerEvent): void {
  if (state.value !== 'recording') return;
  const clientY = 'touches' in e ? (e.touches?.[0]?.clientY ?? 0) : (e as PointerEvent).clientY;
  if (pointerStartY && pointerStartY - clientY > 60) cancelArmed.value = true;
  else if (clientY) cancelArmed.value = false;
}
function onLeave(): void { /* 移出按钮不自动取消，由取消按钮或 Esc 处理 */ }
function onCancel(): void { if (state.value === 'recording') cancelAll(); }
function onKeyToggle(e: KeyboardEvent): void {
  if (props.disabled) return;
  if (state.value === 'recording') { void stopAndSend(); return; }
  if (state.value === 'idle') { tapMode = true; void begin(); }
  void e;
}

function onEsc(e: KeyboardEvent): void {
  if (e.key === 'Escape' && state.value === 'recording') cancelAll();
}
// #ifdef H5
function onVisibilityChange(): void {
  if (typeof document !== 'undefined' && document.hidden && state.value === 'recording') void stopAndSend();
}
// #endif
onMounted(() => {
  // #ifdef H5
  window.addEventListener('keydown', onEsc);
  document.addEventListener('visibilitychange', onVisibilityChange);
  // #endif
});
onUnmounted(() => {
  // #ifdef H5
  window.removeEventListener('keydown', onEsc);
  document.removeEventListener('visibilitychange', onVisibilityChange);
  // #endif
  clearTimers();
  cancelRequested = true;
  // #ifdef H5
  try { mediaRecorder?.stop(); } catch { /* noop */ }
  mediaStream?.getTracks().forEach((track) => track.stop());
  // #endif
});
</script>

<style scoped>
.voice-wrap { position: relative; flex: none; }
.voice-btn {
  width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center;
  background: var(--he-color-panel); color: var(--he-color-text);
  border: 2px solid var(--he-color-border); box-shadow: 2px 2px 0 var(--pop-ink); cursor: pointer;
  transition: background-color var(--pop-hover, 180ms), transform var(--pop-press, 96ms);
}
.voice-btn:focus-visible { outline: 3px solid #FF6B3A; outline-offset: 2px; }
.voice-btn.recording { background: var(--he-color-caution, #FF6B3A); color: var(--he-color-on-accent); animation: voice-pulse 1.1s ease-in-out infinite; }
.voice-btn.busy { opacity: 0.75; }
.voice-dots { display: flex; gap: 3px; }
.voice-dots .dot { width: 4px; height: 4px; border-radius: 50%; background: currentColor; animation: voice-dot 1s ease-in-out infinite; }
.voice-dots .dot:nth-child(2) { animation-delay: 0.15s; }
.voice-dots .dot:nth-child(3) { animation-delay: 0.3s; }
.voice-overlay {
  position: fixed; inset: 0; z-index: 120; background: rgba(10, 20, 15, 0.42);
  display: flex; align-items: flex-end; justify-content: center; padding: 0 14px calc(110px + var(--syz-safe-bottom));
}
.voice-panel {
  width: min(420px, 100%); background: var(--he-color-panel); color: var(--he-color-text);
  border: 2px solid var(--he-color-border); border-radius: 24px; box-shadow: 5px 5px 0 var(--pop-ink);
  padding: 16px 18px; display: flex; flex-direction: column; align-items: center; gap: 8px;
}
.voice-panel.cancel { border-color: var(--he-color-danger, #E5484D); }
.voice-bars { display: flex; align-items: center; gap: 5px; height: 34px; }
.voice-bars .bar { width: 5px; border-radius: 999px; background: var(--he-color-caution, #FF6B3A); animation: voice-bar 0.9s ease-in-out infinite alternate; }
.voice-time { font-family: var(--he-font-mono); font-size: 18px; font-weight: 800; }
.voice-hint { font-size: 13px; font-weight: 700; color: var(--he-color-muted); text-align: center; }
.voice-cancel-row { margin-top: 4px; }
@keyframes voice-bar { from { transform: scaleY(0.45); } to { transform: scaleY(1.15); } }
@keyframes voice-pulse { 50% { box-shadow: 0 0 0 7px rgba(255, 107, 58, 0.28); } }
@keyframes voice-dot { 0%, 100% { opacity: 0.3; } 50% { opacity: 1; } }
@media (prefers-reduced-motion: reduce) {
  .voice-btn, .voice-bars .bar, .voice-dots .dot { animation: none !important; transition: none !important; }
}
</style>
