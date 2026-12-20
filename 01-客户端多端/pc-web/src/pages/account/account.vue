<!-- 账号与多端页面（pages/account/account.vue）
  职责：邮箱验证码注册/登录/重置密码（FastAPI 签发 JWT）、资料修改、多端登录设备管理、退出与账号注销；
  展示按端分类的功能矩阵（H5 / 桌面端 / App / 微信小程序），登录后装备/行程/足垫数据跨端同步。 -->
<template>
  <view class="app-page">
    <view class="star-layer"></view>
    <view class="page-body">
      <AppNav active="account" :version="version" />

      <view class="hero">
        <view class="hero-title">账号与多端</view>
        <view class="hero-desc">
          账号体系由本平台 FastAPI + SQLite 提供：支持真实邮箱验证码注册/登录、密码登录、重置密码、多端设备会话管理与注销。登录后装备账本、行程、足垫记录与 AI 模型配置按账号跨端同步；未登录时按端匿名标识隔离。
        </view>
        <view class="row" style="margin-top: 8px">
          <text class="he-chip accent">当前端：{{ platformLabel }}</text>
          <text class="he-chip">JWT 会话</text>
          <text class="he-chip">邮箱验证码</text>
          <text class="he-chip info">{{ auth.smtpConfigured ? 'SMTP 已配置' : (auth.devMode ? '演示模式（devCode）' : 'SMTP 未配置') }}</text>
        </view>
      </view>

      <view v-if="session.token && session.user" class="he-card">
        <view class="row-between">
          <view class="section-title" style="margin-bottom: 0">当前账号</view>
          <button class="he-btn ghost small" @click="doLogout">退出登录</button>
        </view>
        <view class="kv-row"><text class="kv-key">昵称</text><text class="kv-val">{{ session.user.nickname }}</text></view>
        <view class="kv-row"><text class="kv-key">邮箱</text><text class="kv-val">{{ session.user.email }} · {{ session.user.emailVerified ? '已验证' : '未验证' }}</text></view>
        <view class="kv-row"><text class="kv-key">当前设备</text><text class="kv-val">{{ session.info?.platform }} · 登录于 {{ formatTime(session.info?.createdAt) }}</text></view>
        <view class="row" style="margin-top: 8px">
          <input v-model="nickname" class="he-input" style="flex: 1; min-width: 160px" maxlength="30" placeholder="修改昵称" />
          <button class="he-btn ghost small" @click="saveNickname">保存昵称</button>
        </view>
        <view class="row" style="margin-top: 8px">
          <button class="he-btn ghost small" @click="go('/pages/gear/gear')">装备账本</button>
          <button class="he-btn ghost small" @click="go('/pages/trips/trips')">行程与报告</button>
          <button class="he-btn ghost small" @click="go('/pages/insole/insole')">足垫数据</button>
        </view>
        <view v-if="message" class="ok-text" style="margin-top: 6px">{{ message }}</view>
        <view v-if="error" class="error-text" style="margin-top: 6px">{{ error }}</view>
      </view>

      <view v-else class="he-card">
        <view class="row-between">
          <view class="mode-tabs">
            <view v-for="item in modes" :key="item.key" class="mode-tab" :class="{ on: mode === item.key }" @click="switchMode(item.key)"><text>{{ item.label }}</text></view>
          </view>
          <text class="tiny muted">{{ modeHint }}</text>
        </view>

        <view class="field">
          <text class="field-label">邮箱</text>
          <input v-model="form.email" class="he-input" type="text" maxlength="120" placeholder="name@example.com" />
        </view>

        <view v-if="mode !== 'loginPassword'" class="field">
          <text class="field-label">邮箱验证码（{{ codeTtl }} 秒内有效）</text>
          <view class="row">
            <input v-model="form.code" class="he-input" style="flex: 1; min-width: 140px" maxlength="6" type="number" placeholder="6 位验证码" />
            <button class="he-btn ghost small" :disabled="sending" @click="sendCode">{{ sending ? '发送中…' : `获取${purposeLabel}验证码` }}</button>
          </view>
          <view v-if="devCode" class="notice warn" style="margin-top: 6px">
            SMTP 尚未配置（演示模式）：本次验证码为 <text style="font-weight: 800">{{ devCode }}</text>，点击此处可直接填入。
            <text class="link-text" @click="form.code = devCode">填入验证码</text>
          </view>
        </view>

        <view v-if="mode !== 'loginCode'" class="field">
          <text class="field-label">{{ mode === 'reset' ? '新密码（至少 8 位）' : '密码（至少 8 位）' }}</text>
          <input v-model="form.password" class="he-input" type="text" password maxlength="128" placeholder="至少 8 位，建议字母数字组合" />
        </view>

        <view v-if="mode === 'register'" class="field">
          <text class="field-label">昵称（可选）</text>
          <input v-model="form.nickname" class="he-input" maxlength="30" placeholder="默认使用邮箱前缀" />
        </view>

        <view class="row" style="margin-top: 10px">
          <button class="he-btn" :disabled="busy" @click="submit">{{ busy ? '提交中…' : submitLabel }}</button>
          <text v-if="codeSentMessage" class="small muted">{{ codeSentMessage }}</text>
        </view>
        <view class="row" style="margin-top: 6px">
          <text class="tiny muted">登录方式：</text>
          <text class="link-text" @click="switchMode('loginPassword')">密码登录</text>
          <text class="link-text" @click="switchMode('loginCode')">邮箱验证码登录</text>
          <text class="link-text" @click="switchMode('register')">注册</text>
          <text class="link-text" @click="switchMode('reset')">忘记密码</text>
        </view>
        <view v-if="error" class="error-text" style="margin-top: 6px">{{ error }}</view>
        <view v-if="message" class="ok-text" style="margin-top: 6px">{{ message }}</view>
      </view>

      <view v-if="session.token && session.user" class="he-card">
        <view class="row-between">
          <view class="section-title" style="margin-bottom: 0">AI 模型配置（Agent）</view>
          <text class="he-chip" :class="llm.mode === 'custom' || llm.engine.indexOf('DSH') >= 0 ? 'accent' : 'warn'">{{ engineLabel }}</text>
        </view>
        <view class="small muted" style="margin-top: 6px; line-height: 1.65">
          平台默认使用 <text style="font-weight: 700">DeepSeek Harness（DSH）SDK</text> 对规则引擎结论做中文摘要；你也可以配置自己的 OpenAI 兼容接口（如 OpenAI、DeepSeek、通义千问兼容模式、本地网关），API Key 加密保存且仅显示末 4 位。
        </view>
        <view class="row" style="margin-top: 10px">
          <view class="mode-tab" :class="{ on: llm.mode === 'default' }" @click="llm.mode = 'default'"><text>平台默认（DSH SDK）</text></view>
          <view class="mode-tab" :class="{ on: llm.mode === 'custom' }" @click="llm.mode = 'custom'"><text>自定义 OpenAI 兼容接口</text></view>
        </view>
        <view v-if="llm.mode === 'custom'" class="stack" style="margin-top: 10px">
          <view class="field">
            <text class="field-label">接口地址 Base URL（生产需 HTTPS）</text>
            <input v-model="llm.baseUrl" class="he-input" maxlength="300" placeholder="https://api.openai.com/v1" />
          </view>
          <view class="field">
            <text class="field-label">模型名称</text>
            <input v-model="llm.model" class="he-input" maxlength="80" placeholder="gpt-4o-mini / deepseek-chat / qwen-plus" />
          </view>
          <view class="field">
            <text class="field-label">API Key{{ llm.apiKeySet ? '（已保存 ' + llm.apiKeyMasked + '，留空表示不修改）' : '' }}</text>
            <input v-model="llm.apiKey" class="he-input" type="text" password maxlength="256" placeholder="sk-..." />
          </view>
        </view>
        <view class="row" style="margin-top: 10px">
          <button class="he-btn small" :disabled="llm.busy" @click="saveLlm">{{ llm.busy ? '保存中…' : '保存模型配置' }}</button>
          <button v-if="llm.mode === 'custom'" class="he-btn ghost small" :disabled="llm.testing || !llm.apiKeySet" @click="testLlm">{{ llm.testing ? '测试中…' : '测试连接' }}</button>
          <button v-if="llm.apiKeySet || llm.mode === 'custom'" class="he-btn ghost small" @click="resetLlm">恢复平台默认</button>
        </view>
        <view v-if="llm.message" class="ok-text" style="margin-top: 6px">{{ llm.message }}</view>
        <view v-if="llm.error" class="error-text" style="margin-top: 6px">{{ llm.error }}</view>
        <view v-if="llm.mode === 'default'" class="tiny muted" style="margin-top: 6px">
          DSH SDK：{{ llm.dshAvailable ? '已就绪' : '未安装/已禁用（将回退规则 Agent）' }} · 模型 {{ llm.dshModel }} · 服务端密钥{{ llm.deepseekConfigured ? '已配置' : '未配置' }}
        </view>
      </view>

      <view v-if="session.token && session.user" class="he-card">
        <view class="section-title">登录设备（多端会话）</view>
        <view v-if="!devices.length" class="empty-box">暂无设备会话</view>
        <view v-else class="stack">
          <view v-for="device in devices" :key="device.id" class="day-row" :class="{ target: device.current }">
            <view>
              <text class="small" style="font-weight: 600">{{ platformLabelOf(device.platform) }}</text>
              <text v-if="device.current" class="he-chip accent" style="margin-left: 6px">当前设备</text>
              <view class="tiny muted">{{ device.clientId }} · {{ formatTime(device.createdAt) }} 登录</view>
            </view>
            <button v-if="!device.current" class="he-btn ghost small" @click="kick(device.id)">下线</button>
            <text v-else class="tiny muted">本机</text>
          </view>
        </view>
      </view>

      <view class="he-card">
        <view class="section-title">多端功能分类（同一套 uni-app 代码）</view>
        <view class="stack">
          <view v-for="(platform, key) in platforms" :key="key" class="list-card" :class="{ selected: key === currentPlatform }">
            <view class="row-between">
              <view class="row">
                <text style="font-weight: 700; font-size: 14px">{{ platform.label }}</text>
                <text v-if="key === currentPlatform" class="he-chip accent">当前端</text>
                <text class="he-chip" :class="platform.status === 'ready' ? 'accent' : 'warn'">{{ platform.status === 'ready' ? '可用' : '规划中' }}</text>
              </view>
              <text class="tiny muted">3D 地球：{{ platform.globe }}</text>
            </view>
            <view class="chip-row" style="margin-top: 6px">
              <text v-for="feature in platform.features" :key="feature" class="he-chip">{{ featureLabel(feature) }}</text>
            </view>
            <view class="tiny muted" style="margin-top: 5px">{{ platform.notes }}</view>
          </view>
        </view>
      </view>

      <view v-if="session.token && session.user" class="he-card">
        <view class="section-title">注销账号</view>
        <view class="small muted">注销将永久删除账号及其名下的装备账本、行程与足垫记录，无法恢复。</view>
        <view class="row" style="margin-top: 8px">
          <input v-model="deletePassword" class="he-input" style="flex: 1; min-width: 160px" type="text" password placeholder="输入当前密码确认注销" />
          <button class="he-btn danger" @click="doDeleteAccount">注销账号</button>
        </view>
      </view>

      <view class="he-card">
        <view class="section-title">隐私与边界</view>
        <view class="bullet-list">
          <text class="bullet-item">· 仅在你主动提交时保存账号、装备、行程与模拟足垫记录；不采集真实位置轨迹与原始压力波形。</text>
          <text class="bullet-item">· 验证码 10 分钟有效，密码使用 scrypt 哈希存储，验证码只存 HMAC 摘要；登录令牌使用 JWT 并可在设备页单独下线。</text>
          <text class="bullet-item">· 平台是行前规划与安全辅助工具，不是医疗器械、导航或救援机构；天气与开放状态请以官方为准。</text>
        </view>
      </view>
      <view style="height: 24px"></view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import AppNav from '@/components/AppNav.vue';
import {
  deleteAccount, deleteLlmConfig, getLlmConfig, getMe, getMeta, listDevices, login, logout, register,
  requestCode, resetPassword, revokeDevice, saveLlmConfig, testLlmConfig, updateMe,
} from '@/api';
import { FEATURE_LABELS, detectPlatform, PLATFORM_LABELS } from '@/config/platforms';
import { clearSession, restoreSession, session, setSession } from '@/store/session';
import type { LLMConfigResponse, PlatformInfo } from '@/types';

type Mode = 'loginPassword' | 'loginCode' | 'register' | 'reset';
const modes: { key: Mode; label: string }[] = [
  { key: 'loginPassword', label: '密码登录' },
  { key: 'loginCode', label: '验证码登录' },
  { key: 'register', label: '注册' },
  { key: 'reset', label: '重置密码' },
];
const MODE_HINT: Record<Mode, string> = {
  loginPassword: '使用邮箱 + 密码登录', loginCode: '向邮箱发送验证码登录（未设密码也能用）',
  register: '先获取验证码，再设置密码完成注册', reset: '验证码校验后设置新密码，所有设备将下线',
};

const version = ref('v0.0.3');
const mode = ref<Mode>('loginPassword');
const form = reactive({ email: '', code: '', password: '', nickname: '' });
const busy = ref(false);
const sending = ref(false);
const error = ref('');
const message = ref('');
const codeSentMessage = ref('');
const devCode = ref('');
const codeTtl = ref(600);
const nickname = ref('');
const deletePassword = ref('');
const devices = ref<Awaited<ReturnType<typeof listDevices>>['items']>([]);
const platforms = ref<Record<string, PlatformInfo>>({});
const auth = reactive({ smtpConfigured: false, devMode: true });
const llm = reactive({
  mode: 'default' as 'default' | 'custom', baseUrl: '', model: '', apiKey: '', apiKeySet: false, apiKeyMasked: '',
  engine: 'rule-agent', dshAvailable: false, dshModel: 'deepseek-flash', deepseekConfigured: false,
  busy: false, testing: false, message: '', error: '',
});
const currentPlatform = detectPlatform();

const modeHint = computed(() => MODE_HINT[mode.value]);
const platformLabel = computed(() => PLATFORM_LABELS[currentPlatform] || 'H5 / PC Web');
const engineLabel = computed(() => {
  if (llm.mode === 'custom') return '自定义 OpenAI 兼容接口';
  if (llm.engine.indexOf('DSH') >= 0) return `DSH SDK · ${llm.dshModel}`;
  return '规则 Agent（未配置 DSH）';
});
const submitLabel = computed(() => ({ loginPassword: '登录', loginCode: '验证码登录', register: '注册并登录', reset: '重置密码' }[mode.value]));
const purposeLabel = computed(() => (mode.value === 'register' ? '注册' : mode.value === 'reset' ? '重置密码' : '登录'));
const purpose = computed<'register' | 'login' | 'reset'>(() => (mode.value === 'register' ? 'register' : mode.value === 'reset' ? 'reset' : 'login'));

function platformLabelOf(key: string) {
  return PLATFORM_LABELS[key] || key;
}

function featureLabel(key: string) {
  return FEATURE_LABELS[key] || key;
}

function formatTime(seconds?: number) {
  if (!seconds) return '—';
  const date = new Date(seconds * 1000);
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`;
}

function switchMode(next: Mode) {
  mode.value = next;
  error.value = '';
  message.value = '';
  devCode.value = '';
  codeSentMessage.value = '';
}


function applyLlm(response: LLMConfigResponse) {
  llm.mode = response.config.mode;
  llm.baseUrl = response.config.baseUrl || '';
  llm.model = response.config.model || '';
  llm.apiKeySet = response.config.apiKeySet;
  llm.apiKeyMasked = response.config.apiKeyMasked;
  llm.apiKey = '';
  llm.engine = response.defaults.engine;
  llm.dshAvailable = Boolean(response.defaults.dsh?.available);
  llm.dshModel = response.defaults.model || 'deepseek-flash';
  llm.deepseekConfigured = Boolean(response.defaults.dsh?.deepseekConfigured);
}

async function loadLlm() {
  if (!session.token) return;
  try {
    applyLlm(await getLlmConfig());
  } catch { /* 账号页其余功能不受模型配置加载失败影响 */ }
}

async function saveLlm() {
  if (llm.mode === 'custom' && (!llm.baseUrl.trim() || !llm.model.trim())) {
    llm.error = '请填写接口地址与模型名称';
    return;
  }
  llm.busy = true; llm.message = ''; llm.error = '';
  try {
    const res = await saveLlmConfig({
      mode: llm.mode,
      baseUrl: llm.baseUrl.trim(),
      model: llm.model.trim(),
      apiKey: llm.apiKey.trim(),
    });
    applyLlm(res);
    llm.message = res.message || '模型配置已保存';
  } catch (err) {
    llm.error = err instanceof Error ? err.message : '保存模型配置失败';
  } finally {
    llm.busy = false;
  }
}

async function testLlm() {
  llm.testing = true; llm.message = ''; llm.error = '';
  try {
    const res = await testLlmConfig();
    llm.message = `连接成功 · ${res.model} · ${res.latencyMs}ms · 返回：${res.reply}`;
  } catch (err) {
    llm.error = err instanceof Error ? err.message : '模型接口测试失败';
  } finally {
    llm.testing = false;
  }
}

async function resetLlm() {
  llm.busy = true; llm.message = ''; llm.error = '';
  try {
    const res = await deleteLlmConfig();
    applyLlm(res);
    llm.message = res.message || '已恢复平台默认模型';
  } catch (err) {
    llm.error = err instanceof Error ? err.message : '恢复默认失败';
  } finally {
    llm.busy = false;
  }
}

async function loadDevices() {
  if (!session.token) { devices.value = []; return; }
  try { devices.value = (await listDevices()).items; } catch { devices.value = []; }
}

async function sendCode() {
  if (!form.email.trim()) { error.value = '请先填写邮箱'; return; }
  sending.value = true;
  error.value = '';
  devCode.value = '';
  codeSentMessage.value = '';
  try {
    const res = await requestCode(form.email.trim(), purpose.value);
    codeTtl.value = res.expiresIn;
    codeSentMessage.value = res.message + `（${res.expiresIn} 秒内有效）`;
    if (res.devCode) devCode.value = res.devCode;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '验证码发送失败';
  } finally {
    sending.value = false;
  }
}

async function submit() {
  error.value = '';
  message.value = '';
  busy.value = true;
  try {
    if (mode.value === 'register') {
      const res = await register({ email: form.email.trim(), code: form.code.trim(), password: form.password, nickname: form.nickname.trim() });
      setSession(res);
      nickname.value = res.user.nickname;
      message.value = '注册成功，已登录。';
      await loadDevices();
      await loadLlm();
    } else if (mode.value === 'reset') {
      const res = await resetPassword({ email: form.email.trim(), code: form.code.trim(), newPassword: form.password });
      message.value = res.message || '密码已重置，请重新登录';
      mode.value = 'loginPassword';
      form.code = '';
      form.password = '';
    } else {
      const payload = mode.value === 'loginPassword'
        ? { email: form.email.trim(), password: form.password }
        : { email: form.email.trim(), code: form.code.trim() };
      const res = await login(payload);
      setSession(res);
      nickname.value = res.user.nickname;
      message.value = '登录成功，多端数据将按账号同步。';
      await loadDevices();
      await loadLlm();
    }
  } catch (err) {
    error.value = err instanceof Error ? err.message : '操作失败';
  } finally {
    busy.value = false;
  }
}

async function saveNickname() {
  if (!nickname.value.trim()) return;
  try {
    const res = await updateMe(nickname.value.trim());
    if (session.user) session.user = res.user;
    message.value = '昵称已更新。';
  } catch (err) {
    error.value = err instanceof Error ? err.message : '修改失败';
  }
}

async function doLogout() {
  try { await logout(); } catch { /* 即使服务端失败也清理本地会话 */ }
  clearSession();
  devices.value = [];
  llm.mode = 'default'; llm.baseUrl = ''; llm.model = ''; llm.apiKey = ''; llm.apiKeySet = false; llm.apiKeyMasked = ''; llm.message = ''; llm.error = '';
  message.value = '已退出登录。';
}

async function kick(id: string) {
  try {
    await revokeDevice(id);
    await loadDevices();
  } catch (err) {
    error.value = err instanceof Error ? err.message : '下线失败';
  }
}

function doDeleteAccount() {
  if (!deletePassword.value) { error.value = '请输入当前密码'; return; }
  uni.showModal({
    title: '注销账号',
    content: '将永久删除账号及名下的装备、行程、足垫记录，确定继续吗？',
    success: async (res) => {
      if (!res.confirm) return;
      try {
        await deleteAccount(deletePassword.value);
        clearSession();
        deletePassword.value = '';
        devices.value = [];
        message.value = '账号及关联数据已删除。';
      } catch (err) {
        error.value = err instanceof Error ? err.message : '注销失败';
      }
    },
  });
}

function go(url: string) {
  uni.navigateTo({ url });
}

onMounted(async () => {
  restoreSession();
  if (session.user) nickname.value = session.user.nickname;
  try {
    const meta = await getMeta();
    version.value = meta.version;
    platforms.value = meta.platforms || {};
    auth.smtpConfigured = meta.auth.smtpConfigured;
    auth.devMode = meta.auth.devMode;
    codeTtl.value = meta.auth.codeTtlSeconds;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '元信息加载失败';
  }
  if (session.token) {
    try {
      const me = await getMe();
      session.user = me.user;
      session.info = me.session;
      nickname.value = me.user.nickname;
      platforms.value = me.platforms || platforms.value;
    } catch {
      clearSession();
    }
    await loadDevices();
    await loadLlm();
  }
});
</script>
