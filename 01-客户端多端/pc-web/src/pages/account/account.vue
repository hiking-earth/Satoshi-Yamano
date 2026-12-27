<!-- 个人中心按需展示访客说明、登录和受保护的设置，沿用原账号与模型服务。 -->
<template>
  <PageShell active="account" :version="version" :max-width="1120" account-page>
    <view class="personal">
      <view class="identity">
        <view>
          <view class="heading">个人中心<text v-if="demo" class="env">演示模式</text></view>
          <text class="identity-note">{{ loggedIn ? (session.user?.nickname || '用户')+' · '+maskedEmail : '访客 · 登录后可跨设备同步' }}</text>
        </view>
        <AppButton :variant="loggedIn?'ghost':'primary'" @click="goSection(loggedIn?'account':'auth')">{{ loggedIn?'账号管理':'登录' }}</AppButton>
      </view>
      <view v-if="loggedIn && canReview" class="review-entry">
        <AppButton variant="ghost" icon="checkmarkempty" @click="navigateSafe('/pages/admin/route-review')">路线审查</AppButton>
      </view>
      <AppNotice v-if="metaError" tone="danger" :text="metaError" />
      <view class="dashboard">
        <view class="common">
          <text class="section-label">常用功能</text>
          <view class="shortcuts">
            <view v-for="item in shortcuts" :key="item.title" role="button" tabindex="0" class="quick surface"
              @click="item.open()" @keydown.enter.prevent="item.open()" @keydown.space.prevent="item.open()">
              <view class="symbol"><UniIcons :type="item.icon" size="21" color="currentColor"/></view>
              <text class="row-name">{{item.title}}</text><text class="caption">{{item.desc}}</text>
            </view>
          </view>
          <view id="theme-trigger" class="theme-trigger surface" role="button" tabindex="0" :aria-label="'更改外观主题，当前'+themeDef.name"
            @click="openTheme" @keydown.enter.prevent="openTheme" @keydown.space.prevent="openTheme">
            <view><text class="row-name">外观主题</text><text class="caption">{{ themeDef.name }}</text></view>
            <view class="palette" aria-hidden="true"><view v-for="(c,index) in themeDef.swatch" :key="index" :style="{background:c}" /></view>
            <text>更改 ›</text>
          </view>
        </view>
        <view>
          <text class="section-label">账号与设置</text>
          <view class="surface settings">
            <view v-for="item in settings" :key="item.key" class="setting" role="button" tabindex="0"
              :aria-expanded="section===item.key" @click="toggleSection(item.key)"
              @keydown.enter.prevent="toggleSection(item.key)" @keydown.space.prevent="toggleSection(item.key)">
              <UniIcons :type="item.icon" size="20" color="currentColor"/>
              <view class="setting-copy"><text class="row-name">{{ item.title }}</text><text class="caption">{{item.desc}}</text></view>
              <view v-if="!loggedIn && item.key!=='privacy'" class="lock"><UniIcons type="locked" size="14" color="currentColor"/>需登录</view>
              <text class="arrow">{{section===item.key?'−':'›'}}</text>
            </view>
            <view class="setting"><UniIcons type="info" size="20" color="currentColor"/><text class="setting-copy row-name">关于与版本</text><text class="caption">{{ version }}</text></view>
          </view>
        </view>
      </view>
      <view v-if="section" id="settings-detail" class="detail">
        <view class="detail-head">
          <text>{{ section==='auth' ? (requested ? '登录后可管理'+sectionTitle(requested) : '登录或注册') : sectionTitle(section) }}</text>
          <view class="collapse" role="button" tabindex="0" @click="closeSection" @keydown.enter.prevent="closeSection" @keydown.space.prevent="closeSection">{{ section==='auth'?'取消':'收起' }}</view>
        </view>
    <view v-if="!loggedIn && section==='auth'" id="sec-auth" class="auth-wrap">
      <AppCard class="auth-card">
        <view class="auth-grid">
          <view class="auth-aside">
            <text class="auth-eyebrow">邮箱账号</text>
            <text class="auth-title">随时接着上一次探索</text>
            <view class="auth-points">
              <text class="bullet-item">· 验证码 {{ Math.round(codeTtl / 60) || 10 }} 分钟内有效，60 秒后可重新发送。</text>
              <text class="bullet-item">· 仅在你主动提交时保存账号、装备、行程与模拟足垫记录；不采集真实位置轨迹与原始压力波形。</text>
              <text class="bullet-item">· 平台是行前规划与安全辅助工具，不是医疗器械、导航或救援机构；天气与开放状态请以官方为准。</text>
            </view>
          </view>

          <view class="auth-main">
            <view class="tab-row" role="tablist" aria-label="账号操作">
              <AppChip
                v-for="item in tabs"
                :key="item.key"
                :label="item.label"
                :selected="tab === item.key"
                @change="switchTab(item.key)"
              />
            </view>

            <view v-if="tab === 'login'" class="method-row">
              <AppChip label="密码登录" :selected="loginMethod === 'password'" @change="switchLoginMethod('password')" />
              <AppChip label="验证码登录" :selected="loginMethod === 'code'" @change="switchLoginMethod('code')" />
            </view>
            <text class="auth-hint">{{ modeHint }}</text>

            <view class="field">
              <text class="field-label">邮箱</text>
              <wd-input
                v-model="form.email" class="email-field" :focus="emailFocus"
                type="text"
                aria-label="邮箱"
                placeholder="name@example.com"
                :maxlength="120"
                clearable
              />
              <text v-if="fieldErrors.email" class="field-error">{{ fieldErrors.email }}</text>
              <text v-else-if="form.email && !emailValid" class="field-error">邮箱格式不正确，请检查后重试</text>
            </view>

            <view v-if="showCodeField" class="field">
              <text class="field-label">邮箱验证码（{{ codeTtl }} 秒内有效）</text>
              <view class="code-row">
                <view class="code-input">
                  <wd-input v-model="form.code" type="number" aria-label="邮箱验证码" placeholder="6 位验证码" :maxlength="6" clearable />
                </view>
                <AppButton
                  variant="ghost"
                  size="md"
                  icon="email"
                  :loading="sending"
                  loading-text="发送中…"
                  :disabled="!emailValid || cooldownActive"
                  @click="sendCode"
                >
                  {{ cooldownActive ? `重新获取 (${remaining}s)` : '获取验证码' }}
                </AppButton>
              </view>
              <text v-if="fieldErrors.code" class="field-error">{{ fieldErrors.code }}</text>
              <text v-if="initialized && !auth.devMode && !auth.smtpConfigured" class="field-error">邮箱验证暂不可用</text>
              <view v-if="auth.devMode" class="dev-box">
                <AppNotice
                  tone="warn"
                  :text="devCode
                    ? `演示模式（devMode）：本次验证码为 ${devCode}，仅开发/演示环境显示，生产环境不返回。`
                    : '演示环境会在此显示验证码。'"
                />
                <AppButton v-if="devCode" variant="text" size="sm" icon="checkmarkempty" @click="fillDevCode">填入验证码</AppButton>
              </view>
            </view>

            <view v-if="showPasswordField" class="field">
              <text class="field-label">{{ tab === 'reset' ? '新密码（至少 8 位）' : '密码（至少 8 位）' }}</text>
              <wd-input
                v-model="form.password"
                type="text"
                aria-label="密码"
                :show-password="true"
                placeholder="至少 8 位，建议字母与数字组合"
                :maxlength="128"
                clearable
              />
              <text v-if="fieldErrors.password" class="field-error">{{ fieldErrors.password }}</text>
            </view>

            <view v-if="tab === 'register'" class="field">
              <text class="field-label">昵称（可选）</text>
              <wd-input
                v-model="form.nickname"
                type="text"
                aria-label="昵称（可选）"
                placeholder="默认使用邮箱前缀"
                :maxlength="30"
                clearable
              />
              <text v-if="fieldErrors.nickname" class="field-error">{{ fieldErrors.nickname }}</text>
            </view>

            <view class="submit-row">
              <AppButton
                variant="primary"
                size="lg"
                block
                icon="paperplane"
                :loading="busy"
                loading-text="提交中…"
                @click="submit"
              >
                {{ submitLabel }}
              </AppButton>
            </view>

            <view v-if="submitError" class="status-slot">
              <AppNotice tone="danger" :text="submitError" />
            </view>
            <view v-if="infoMessage" class="status-slot">
              <AppNotice tone="ok" :text="infoMessage" />
            </view>

            <text class="auth-foot">登录即表示同意本平台按最小必要原则保存账号与你主动提交的记录；详情见隐私与边界说明。</text>
          </view>
        </view>
      </AppCard>
    </view>
    <view v-if="loggedIn && section==='account'" id="sec-account" class="account-layout">
      <AppCard>
        <SectionTitle icon="person" title="当前账号" />
        <view class="profile-grid">
          <view class="profile-info">
            <view class="user-monogram">{{ session.user?.nickname?.slice(0,1) || '我' }}</view>
            <KeyValueRow label="昵称" :value="session.user?.nickname || '—'" />
            <KeyValueRow label="邮箱" :value="`${session.user?.email || '—'} · ${session.user?.emailVerified ? '已验证' : '未验证'}`" mono />
            <KeyValueRow label="当前设备" :value="`${platformLabelOf(session.info?.platform || '')} · 登录于 ${formatTime(session.info?.createdAt)}`" mono />
          </view>
          <view class="profile-edit">
            <text class="field-label">修改昵称</text>
            <view class="nickname-row">
              <view class="nickname-input">
                <wd-input v-model="nickname" type="text" aria-label="修改昵称" placeholder="修改昵称" :maxlength="30" clearable />
              </view>
              <AppButton variant="ghost" size="md" icon="checkmarkempty" :loading="savingNickname" loading-text="保存中…" :disabled="!nickname.trim()" @click="saveNickname">保存昵称</AppButton>
            </view>
            <text v-if="profileError" class="field-error">{{ profileError }}</text>
          </view>
        </view>
      </AppCard>

      <AppCard>
        <view class="card-head">
          <SectionTitle icon="phone" title="我的设备" />
          <AppTag tone="info" :label="`${devices.length} 台会话`" />
        </view>
        <text class="card-desc">可单独退出其他设备。</text>
        <AppSkeleton v-if="devicesLoading" variant="list" :rows="2" :loading="true" />
        <AppEmpty v-else-if="!devices.length" title="暂无设备会话" desc="登录后这里会列出各端的登录设备。" />
        <view v-else class="device-list">
          <view v-for="device in devices" :key="device.id" class="device-row" :class="{ current: device.current }">
            <view class="device-main">
              <view class="chip-row">
                <AppTag tone="info" :label="platformLabelOf(device.platform)" />
                <AppTag v-if="device.current" tone="accent" label="当前设备" />
              </view>
              <text class="device-ua">{{ device.userAgent || '未知设备信息' }}</text>
              <text class="tiny muted mono">{{ formatTime(device.createdAt) }} 登录</text>
            </view>
            <view class="device-action">
              <AppButton
                v-if="!device.current"
                variant="ghost"
                size="sm"
                icon="minus"
                :loading="kickingId === device.id"
                loading-text="下线中…"
                @click="kick(device)"
              >下线</AppButton>
              <text v-else class="tiny muted">当前设备不可下线</text>
            </view>
          </view>
        </view>
      </AppCard>

      <AppCard>
        <SectionTitle icon="contact" title="多端功能分类" />
        <text class="card-desc">查看各设备支持的功能。</text>
        <view class="platform-grid">
          <AppCard
            v-for="[key, platform] in platformList"
            :key="key"
            padding="sm"
            class="platform-card"
            :class="{ current: key === currentPlatform }"
          >
            <view class="platform-head">
              <text class="platform-name">{{ platform.label }}</text>
              <AppTag :tone="platform.status === 'ready' ? 'accent' : 'warn'" :label="platform.status === 'ready' ? '可用' : '规划中'" />
            </view>
            <view class="chip-row">
              <AppTag v-if="key === currentPlatform" tone="accent" label="当前端" />
              <AppTag tone="neutral" :label="`3D 地球：${platform.globe}`" />
            </view>
            <view class="chip-row">
              <AppTag v-for="feature in platform.features" :key="feature" tone="neutral" :label="featureLabel(feature)" />
            </view>
            <text class="platform-notes">{{ platform.notes }}</text>
          </AppCard>
        </view>
      </AppCard>
      <AppCard class="account-danger">
        <view class="card-head">
          <SectionTitle icon="info" title="账号注销" />
          <AppButton variant="ghost" size="sm" :icon="dangerOpen ? 'arrow-up' : 'arrow-down'" :aria-expanded="dangerOpen" @click="toggleDanger">{{ dangerOpen ? '收起' : '展开注销账号' }}</AppButton>
        </view>
        <view v-if="dangerOpen" class="danger-body">
          <AppNotice tone="danger" text="注销将永久删除账号及其名下的装备账本、行程与复盘、足垫记录和 AI 模型配置，无法恢复。需输入当前密码并二次确认。" />
          <view class="field">
            <text class="field-label">当前密码（用于确认注销）</text>
            <wd-input
              v-model="deletePassword"
              type="text"
              aria-label="当前密码（用于确认注销）"
              :show-password="true"
              placeholder="输入当前密码"
              :maxlength="128"
              clearable
            />
          </view>
          <text v-if="deleteError" class="field-error">{{ deleteError }}</text>
          <view class="danger-actions">
            <AppButton
              variant="danger"
              size="md"
              icon="trash"
              :loading="deleting"
              loading-text="注销中…"
              @click="doDeleteAccount"
            >注销账号</AppButton>
          </view>
        </view>
        <text v-else class="tiny muted">折叠区：注销账号需输入密码并二次确认，删除后数据不可恢复。</text>
      </AppCard>

      <view class="sign-out">
          <AppButton variant="ghost" size="md" icon="back" :loading="loggingOut" loading-text="退出中…" @click="doLogout">退出登录</AppButton>

      </view>
    </view>
    <view v-if="loggedIn && section==='llm'" class="account-layout">
      <AppCard id="sec-llm">
        <view class="card-head">
          <SectionTitle icon="settings" title="AI 模型配置（Agent）" />
          <AppTag
            :tone="llm.savedMode === 'custom' ? 'accent' : 'neutral'"
            :label="llm.savedMode === 'custom' ? '当前来源：我的模型' : '当前来源：平台默认'"
          />
        </view>
        <text class="card-desc">
          平台默认使用 DeepSeek Harness（DSH）SDK 对规则引擎结论做中文摘要（模型 {{ llm.dshModel }}，{{ llm.dshAvailable ? '服务端已就绪' : '当前不可用，将回退规则 Agent' }}）；你也可以配置自己的 OpenAI 兼容接口。API Key 由服务端 Fernet 加密存储，界面只显示掩码。
        </text>

        <view class="chip-row llm-mode-row">
          <AppChip label="平台默认（DSH SDK）" :selected="llm.editMode === 'default'" @change="switchLlmMode('default')" />
          <AppChip label="自定义 OpenAI 兼容接口" :selected="llm.editMode === 'custom'" @change="switchLlmMode('custom')" />
        </view>

        <view v-if="llm.editMode === 'custom'" class="llm-form">
          <view class="field">
            <text class="field-label">接口地址 Base URL（生产需 HTTPS 公网地址）</text>
            <wd-input
              v-model="llm.baseUrl"
              type="text"
              aria-label="接口地址 Base URL"
              :placeholder="llm.sampleBaseUrl || 'https://api.openai.com/v1'"
              :maxlength="300"
              clearable
            />
          </view>
          <view class="field">
            <text class="field-label">模型名称</text>
            <wd-input
              v-model="llm.model"
              type="text"
              aria-label="模型名称"
              :placeholder="llm.sampleModel || 'gpt-4o-mini / deepseek-chat'"
              :maxlength="80"
              clearable
            />
          </view>
          <view class="field">
            <text class="field-label">API Key{{ llm.apiKeySet ? `（已保存 ${llm.apiKeyMasked}，留空则不修改）` : '' }}</text>
            <!-- Key 输入使用原生 password 属性，不提供明文切换（N60：任何情况下界面不出现完整 Key） -->
            <input
              v-model="llm.apiKey"
              aria-label="API Key"
              class="he-input api-key-input"
              :password="true"
              maxlength="256"
              :placeholder="llm.apiKeySet ? `已配置：${llm.apiKeyMasked}，留空则不修改` : 'sk-...'"
            />
            <text class="tiny muted">不显示明文、不写入日志或控制台；保存成功后仅保留掩码。</text>
          </view>
        </view>

        <text v-if="llm.editMode === 'default' && llm.savedMode === 'custom'" class="llm-tip">保存后将清除已保存的自定义接口配置，恢复平台默认 DSH SDK。</text>
        <text v-if="llm.editMode === 'custom' && (llm.savedMode !== 'custom' || !llm.apiKeySet || llm.busy)" class="llm-tip">配置保存成功后方可测试连接。</text>

        <view class="llm-actions">
          <AppButton
            variant="primary"
            size="md"
            icon="checkmarkempty"
            :loading="llm.busy"
            loading-text="保存中…"
            @click="saveLlm"
          >保存配置</AppButton>
          <AppButton
            v-if="llm.editMode === 'custom'"
            variant="ghost"
            size="md"
            icon="link"
            :loading="llm.testing"
            loading-text="测试中…"
            :disabled="llm.savedMode !== 'custom' || !llm.apiKeySet || llm.busy"
            @click="testLlm"
          >测试连接</AppButton>
          <AppButton
            v-if="llm.savedMode === 'custom' || llm.apiKeySet"
            variant="ghost"
            size="md"
            icon="refresh"
            :disabled="llm.busy || llm.testing"
            @click="resetLlm"
          >恢复平台默认</AppButton>
        </view>

        <view v-if="llm.savedMode === 'custom'" class="llm-current">
          <KeyValueRow label="已存地址" :value="llm.savedBaseUrl || '—'" mono />
          <KeyValueRow label="已存模型" :value="llm.savedModel || '—'" mono />
          <KeyValueRow label="已存密钥" :value="llm.apiKeySet ? llm.apiKeyMasked : '未设置 API Key'" mono />
        </view>

        <view v-if="llm.message" class="status-slot"><AppNotice tone="ok" :text="llm.message" /></view>
        <view v-if="llm.error" class="status-slot"><AppNotice tone="danger" :text="llm.error" /></view>
        <view v-if="llm.testMessage" class="status-slot"><AppNotice tone="ok" :text="llm.testMessage" /></view>
        <view v-if="llm.testError" class="status-slot"><AppNotice tone="danger" :text="llm.testError" /></view>
      </AppCard>
    </view>
    <view v-if="section==='privacy'" class="account-layout">
      <AppCard id="sec-privacy">
        <SectionTitle icon="locked" title="隐私与边界" />
        <view class="bullet-list">
          <text class="bullet-item">· 仅在你主动提交时保存账号、装备、行程与模拟足垫记录；不采集真实位置轨迹与原始压力波形。</text>
          <text class="bullet-item">· 验证码 {{ Math.round(codeTtl / 60) || 10 }} 分钟内有效。可在设备列表中退出其他设备。</text>
          <text class="bullet-item">· 平台是行前规划与安全辅助工具，不是医疗器械、导航或救援机构；天气与开放状态请以官方为准。</text>
        </view>
      </AppCard>
    </view>
      </view>
    </view>

    <!-- 主题选择 Sheet：即时切换并保存（登录同步账号偏好） -->
    <view v-if="themeSheet" class="theme-overlay" @click.self="closeDialog()">
      <view class="theme-sheet" role="dialog" aria-modal="true" @keydown.esc.prevent="closeDialog" @keydown.tab="trapFocus" aria-label="外观主题">
        <view class="theme-head">
          <text class="theme-title">选择外观主题</text>
          <view class="theme-close" @keydown.space.prevent="closeDialog" role="button" tabindex="0" aria-label="关闭主题选择" @click="closeDialog()" @keydown.enter.prevent="closeDialog()">关闭</view>
        </view>
        <view class="theme-grid">
          <view
            v-for="item in themeList" :key="item.id" class="theme-card"
            :class="{ on: item.id === themeState.id, coming: item.status !== 'ready' }"
            role="button" tabindex="0" :aria-disabled="item.status !== 'ready'"
            :aria-label="item.name + (item.status === 'ready' ? '' : '（敬请期待）')"
            @keydown.space.prevent="pickTheme(item)" @click="pickTheme(item)" @keydown.enter.prevent="pickTheme(item)"
          >
            <view class="theme-card-top">
              <view class="theme-globe" :style="{ background: 'radial-gradient(circle at 35% 32%, ' + item.globe.oceanLight + ', ' + item.globe.oceanDeep + ' 68%)', borderColor: item.globe.ink }">
                <view class="theme-globe-land" :style="{ background: item.globe.landDark }" />
              </view>
              <view class="theme-swatches"><view v-for="c in item.swatch" :key="c" class="mine-swatch" :style="{ background: c }" /></view>
            </view>
            <text class="theme-name">{{ item.name }}</text>
            <text class="theme-en">{{ item.enName }}</text>
            <view class="theme-tags">
              <text class="theme-tag">{{ item.mode === 'dark' ? '暗色' : '浅色' }}</text>
              <text v-if="item.id === themeState.id" class="theme-tag on">当前使用</text>
              <text v-else-if="item.status !== 'ready'" class="theme-tag coming-tag">敬请期待</text>
            </view>
          </view>
        </view>
        <text class="theme-note">主题同时作用于地球、地图与插画；未上线的主题会显示「敬请期待」。</text>
      </view>
    </view>
    <view style="height: 24px" />
  </PageShell>
</template>

<script setup lang="ts">
import { computed, nextTick, provide, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import { onBackPress, onLoad, onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
// @ts-ignore uni-app 编译器解析 uni-ui 组件
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue'
import { demoEnabled } from '@/demo/demo-panel'
import SectionTitle from '@/components/ui/SectionTitle.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppNotice from '@/components/ui/AppNotice.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import KeyValueRow from '@/components/ui/KeyValueRow.vue';
import { showConfirm, showToast } from '@/components/ui/feedback';
import {
  deleteAccount, deleteLlmConfig, getLlmConfig, getMe, getMeta, listDevices, login, logout, register,
  requestCode, resetPassword, revokeDevice, saveLlmConfig, testLlmConfig, updateMe,
} from '@/api';
import { FEATURE_LABELS, detectPlatform, PLATFORM_LABELS } from '@/config/platforms';
import {permissions} from '@/api/review'
import { clearSession, consumeDemoResetNotice, restoreSession, session, setSession } from '@/store/session';
import { consumeDirty, markDirty } from '@/store/dirty';
import { uiState } from '@/store/ui-state';
import { THEMES, getTheme } from '@/theme/themes';
import { setTheme, themeState } from '@/store/theme';
import { ACCOUNT_PATH, normalizeHashPath, navigateSafe, accountDestination, type AccountSection } from '@/services/nav';
import type { ThemeDefinition } from '@/types';
import type { AuthResponse, LLMConfigResponse, PlatformInfo, SessionInfo } from '@/types';

type AuthTab = 'login' | 'register' | 'reset';
type LoginMethod = 'password' | 'code';
type LlmMode = 'default' | 'custom';
type Purpose = 'register' | 'login' | 'reset';

const tabs: { key: AuthTab; label: string }[] = [
  { key: 'login', label: '登录' },
  { key: 'register', label: '注册' },
  { key: 'reset', label: '重置密码' },
];
const MODE_HINT: Record<string, string> = {
  'login-password': '使用邮箱 + 密码登录',
  'login-code': '向邮箱发送 6 位验证码登录（未设密码也能用）',
  register: '先获取验证码，再设置密码完成注册',
  reset: '验证码校验后设置新密码，所有设备将下线',
};
const PLATFORM_ORDER = ['h5', 'desktop', 'app', 'mp-weixin'];
const COOLDOWN_KEY = 'syz_code_cooldown';

const version = ref('v0.0.3');
// v0.4 我的/设置：主题选择面板与足垫入口
const themeSheet = ref(false);
const themeList = THEMES;
const themeDef = computed(() => getTheme(themeState.id));
function pickTheme(item: ThemeDefinition): void {
  if (item.status !== 'ready') {
    showToast(`「${item.name}」敬请期待`, 'warning');
    return;
  }
  const changed = setTheme(item.id);
  if (changed) showToast(`已切换主题：${item.name}`, 'success');
}
function goTrips(): void {
  // 从「我的」进入行程：底栏高亮「我的」、返回文案「返回我的」
  navigateSafe('/pages/trips/trips?from=mine');
}
function goMyRoutes(): void {
  navigateSafe('/pages/routes/routes?tab=mine');
}
function goMyGear(): void {
  navigateSafe('/pages/gear/gear?tab=mine');
}
function goInsole(): void {
  navigateSafe('/pages/insole/insole');
}

const demo=import.meta.env.DEV && demoEnabled()
const shortcuts=[
  {title:'我的路线',icon:'map',desc:'收藏与已保存方案',open:goMyRoutes},
  {title:'我的装备',icon:'gear',desc:'装备台账与更换提醒',open:goMyGear},
  {title:'行程与复盘',icon:'calendar',desc:'对照计划与实际行程',open:goTrips},
  {title:'足垫数据',icon:'heart',desc:'模拟数据 · 非医疗用途',open:goInsole},
]
const settings=[
  {key:'llm',icon:'settings',title:'AI 模型配置',desc:'平台默认或自定义模型'},
  {key:'account',icon:'person',title:'账号与安全',desc:'昵称、设备与登录管理'},
  {key:'privacy',icon:'locked',title:'隐私与边界',desc:'数据用途与服务说明'},
] as const
const maskedEmail=computed(()=>{
  const [user,host]=session.user?.email?.split('@') || []
  return user && host ? user.slice(0,1)+'***@'+host : '邮箱未设置'
})
const section=ref<AccountSection>()
const requested=ref<AccountSection>()
const emailFocus=ref(false)
function sectionTitle(key:AccountSection){
  return settings.find(item=>item.key===key)?.title
}
function closeSection(){
  section.value=requested.value=undefined
  emailFocus.value=false
  devCode.value=llm.apiKey=''
  form.password=form.code=deletePassword.value=''
  dangerOpen.value=false
}
function toggleSection(key:AccountSection){
  if(section.value===key) closeSection()
  else goSection(key)
}
async function goSection(key:AccountSection){
  const target=accountDestination(key,loggedIn.value)
  requested.value=target!==key && target==='auth' ? key : undefined
  if(target==='auth') switchTab('login')
  if(section.value!==target){
    devCode.value=llm.apiKey=''
    form.password=form.code=deletePassword.value=''
    dangerOpen.value=false
  }
  section.value=target
  emailFocus.value=false
  await nextTick()
  if(section.value!==target) return
  // #ifdef H5
  requestAnimationFrame(()=>{
    if(section.value!==target) return
    const detail=document.getElementById('settings-detail')
    detail?.scrollIntoView({block:'start'})
    if(target==='auth') detail?.querySelector<HTMLInputElement>('.email-field input')?.focus({preventScroll:true})
  })
  // #endif
  // #ifndef H5
  uni.pageScrollTo({selector:'#settings-detail',offsetTop:-84,duration:0})
  emailFocus.value=target==='auth'
  // #endif
}
function openTheme(){
  themeSheet.value=true
  // #ifdef H5
  nextTick(()=>document.querySelector<HTMLElement>('.theme-close')?.focus())
  // #endif
}
function closeDialog(){
  if(!themeSheet.value) return false
  themeSheet.value=false
  // #ifdef H5
  nextTick(()=>document.getElementById('theme-trigger')?.focus())
  // #endif
  return true
}
function trapFocus(event:KeyboardEvent){
  // #ifdef H5
  const nodes=document.querySelectorAll<HTMLElement>('.theme-sheet [tabindex="0"]')
  const first=nodes[0],last=nodes[nodes.length-1]
  if(document.activeElement===(event.shiftKey?first:last)){
    event.preventDefault()
    ;(event.shiftKey?last:first)?.focus()
  }
  // #endif
}
provide('account-actions',{login:()=>goSection('auth'),closeDialog})
const initialized = ref(false);
const currentPlatform = detectPlatform();
const tab = ref<AuthTab>('login');
const loginMethod = ref<LoginMethod>('password');
const form = reactive({ email: uiState.accountForm.email || '', code: '', password: '', nickname: '' });
const fieldErrors = reactive({ email: '', code: '', password: '', nickname: '' });
const busy = ref(false);
const sending = ref(false);
const submitError = ref('');
const infoMessage = ref('');
const devCode = ref('');
const codeTtl = ref(600);
const metaError = ref('');
const auth = reactive({ smtpConfigured: false, devMode: false });

const nickname = ref('');
const savingNickname = ref(false);
const profileError = ref('');
const devices = ref<SessionInfo[]>([]);
const devicesLoading = ref(false);
const kickingId = ref('');
const platforms = ref<Record<string, PlatformInfo>>({});
const loggingOut = ref(false);

const dangerOpen = ref(false);
const deletePassword = ref('');
const deleteError = ref('');
const deleting = ref(false);

const llm = reactive({
  savedMode: 'default' as LlmMode,
  editMode: 'default' as LlmMode,
  savedBaseUrl: '',
  savedModel: '',
  baseUrl: '',
  model: '',
  apiKey: '',
  apiKeySet: false,
  apiKeyMasked: '',
  engine: 'rule-agent',
  dshAvailable: false,
  dshModel: 'deepseek-flash',
  deepseekConfigured: false,
  sampleBaseUrl: '',
  sampleModel: '',
  busy: false,
  testing: false,
  message: '',
  error: '',
  testMessage: '',
  testError: '',
});

/* —— 验证码冷却：截止时间戳持久化本地，跨页/重进继续倒计时（I10/N55） —— */
const cooldown = reactive({ email: '', purpose: '', deadline: 0 });
const nowMs = ref(Date.now());
const remaining = computed(() => {
  if (!cooldown.deadline) return 0;
  const active = cooldown.email === form.email.trim().toLowerCase()
    && cooldown.purpose === purpose.value
    && cooldown.deadline > nowMs.value;
  return active ? Math.ceil((cooldown.deadline - nowMs.value) / 1000) : 0;
});
const cooldownActive = computed(() => remaining.value > 0);
let tickTimer: ReturnType<typeof setInterval> | null = null;

function startTick(): void {
  if (tickTimer) return;
  tickTimer = setInterval(() => {
    nowMs.value = Date.now();
    if (cooldown.deadline && cooldown.deadline <= nowMs.value) {
      cooldown.deadline = 0;
      try { uni.removeStorageSync(COOLDOWN_KEY); } catch { /* 存储不可用时忽略 */ }
    }
  }, 1000);
}

function restoreCooldown(): void {
  try {
    const raw = uni.getStorageSync(COOLDOWN_KEY);
    if (!raw) return;
    const parsed = (typeof raw === 'string' ? JSON.parse(raw) : raw) as { email?: string; purpose?: string; deadline?: number };
    if (parsed && typeof parsed.deadline === 'number' && parsed.deadline > Date.now()) {
      cooldown.email = String(parsed.email || '');
      cooldown.purpose = String(parsed.purpose || '');
      cooldown.deadline = parsed.deadline;
      nowMs.value = Date.now();
    } else {
      uni.removeStorageSync(COOLDOWN_KEY);
    }
  } catch {
    // 缓存损坏时忽略
  }
}

function startCooldown(seconds: number): void {
  const safe = Math.max(1, Math.ceil(Number(seconds) || 60));
  cooldown.email = form.email.trim().toLowerCase();
  cooldown.purpose = purpose.value;
  cooldown.deadline = Date.now() + safe * 1000;
  nowMs.value = Date.now();
  try {
    uni.setStorageSync(COOLDOWN_KEY, JSON.stringify({
      email: cooldown.email,
      purpose: cooldown.purpose,
      deadline: cooldown.deadline,
    }));
  } catch {
    // 持久化失败不影响本次倒计时
  }
}

/* —— 派生状态 —— */
const canReview=ref(false)
async function checkReview(){
  const token=session.token
  canReview.value=false
  if(!token || demo)return
  try{const access=await permissions();canReview.value=session.token===token && !!access.role}catch{ /* 普通账号无入口 */ }
}
watch(()=>session.token,checkReview)
onShow(checkReview)
const loggedIn = computed(() => Boolean(session.token && session.user));

const purpose = computed<Purpose>(() => (tab.value === 'register' ? 'register' : tab.value === 'reset' ? 'reset' : 'login'));
const emailValid = computed(() => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim()));
const showCodeField = computed(() => tab.value === 'register' || tab.value === 'reset' || (tab.value === 'login' && loginMethod.value === 'code'));
const showPasswordField = computed(() => tab.value !== 'login' || loginMethod.value === 'password');
const modeHint = computed(() => (tab.value === 'login' ? MODE_HINT[`login-${loginMethod.value}`] : MODE_HINT[tab.value]));
const submitLabel = computed(() => (tab.value === 'register' ? '注册并登录' : tab.value === 'reset' ? '重置密码' : '登录'));
const platformList = computed(() => {
  const entries = Object.entries(platforms.value);
  return entries.sort((a, b) => {
    const ai = PLATFORM_ORDER.indexOf(a[0]);
    const bi = PLATFORM_ORDER.indexOf(b[0]);
    return (ai < 0 ? 99 : ai) - (bi < 0 ? 99 : bi);
  });
});

function platformLabelOf(key: string): string {
  return PLATFORM_LABELS[key] || key || '未知端';
}

function featureLabel(key: string): string {
  return FEATURE_LABELS[key] || key;
}

function formatTime(seconds?: number): string {
  if (!seconds) return '—';
  const date = new Date(seconds * 1000);
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`;
}

watch(() => form.email, (value) => {
  uiState.accountForm.email = value;
});

function clearFieldErrors(): void {
  fieldErrors.email = '';
  fieldErrors.code = '';
  fieldErrors.password = '';
  fieldErrors.nickname = '';
  submitError.value = '';
}

/** 切换标签：清错误与验证码输入，保留邮箱（I10） */
function switchTab(next: AuthTab): void {
  if (tab.value === next) return;
  tab.value = next;
  form.code = '';
  devCode.value = '';
  infoMessage.value = '';
  clearFieldErrors();
}

function switchLoginMethod(next: LoginMethod): void {
  if (loginMethod.value === next) return;
  loginMethod.value = next;
  form.code = '';
  devCode.value = '';
  infoMessage.value = '';
  clearFieldErrors();
}

function fillDevCode(): void {
  if (!devCode.value) return;
  form.code = devCode.value;
  fieldErrors.code = '';
}

function validateEmail(): boolean {
  const email = form.email.trim();
  if (!email) {
    fieldErrors.email = '请填写邮箱';
    return false;
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    fieldErrors.email = '邮箱格式不正确，请检查后重试';
    return false;
  }
  fieldErrors.email = '';
  return true;
}

function validateForm(): boolean {
  let ok = validateEmail();
  if (showCodeField.value) {
    if (!/^\d{6}$/.test(form.code.trim())) {
      fieldErrors.code = '请输入 6 位数字验证码';
      ok = false;
    } else {
      fieldErrors.code = '';
    }
  }
  if (showPasswordField.value) {
    if (form.password.length < 8) {
      fieldErrors.password = '密码至少 8 位';
      ok = false;
    } else {
      fieldErrors.password = '';
    }
  }
  if (tab.value === 'register' && form.nickname.trim().length > 30) {
    fieldErrors.nickname = '昵称最多 30 个字符';
    ok = false;
  }
  return ok;
}

async function sendCode(): Promise<void> {
  if (sending.value || cooldownActive.value) return;
  submitError.value = '';
  infoMessage.value = '';
  devCode.value = '';
  if (!validateEmail()) return;
  sending.value = true;
  try {
    const res = await requestCode(form.email.trim(), purpose.value);
    codeTtl.value = res.expiresIn || codeTtl.value;
    startCooldown(res.resendAfter || 60);
    infoMessage.value = `${res.message || '验证码已发送'}（${res.expiresIn} 秒内有效）`;
    if (res.devCode && auth.devMode && section.value==='auth') devCode.value = res.devCode;
  } catch (err) {
    const wrapped = err as Error & { status?: number; retryAfter?: number };
    if (wrapped.status === 429 && wrapped.retryAfter) {
      startCooldown(wrapped.retryAfter);
      submitError.value = wrapped.message || `发送过于频繁，请 ${wrapped.retryAfter} 秒后重试`;
    } else {
      submitError.value = wrapped.message || '验证码发送失败，请稍后重试';
    }
  } finally {
    sending.value = false;
  }
}

async function submit(): Promise<void> {
  if (busy.value) return;
  submitError.value = '';
  infoMessage.value = '';
  if (!validateForm()) return;
  busy.value = true;
  try {
    if (tab.value === 'register') {
      const res = await register({
        email: form.email.trim(),
        code: form.code.trim(),
        password: form.password,
        nickname: form.nickname.trim() || undefined,
      });
      await onAuthed(res, '注册成功，已登录');
    } else if (tab.value === 'reset') {
      const email = form.email.trim();
      await resetPassword({ email, code: form.code.trim(), newPassword: form.password });
      tab.value = 'login';
      loginMethod.value = 'password';
      form.email = email;
      form.code = '';
      form.password = '';
      form.nickname = '';
      devCode.value = '';
      clearFieldErrors();
      infoMessage.value = '密码已重置，所有设备已下线，请使用新密码登录。';
      showToast('密码已重置，请重新登录', 'success');
    } else {
      const payload = loginMethod.value === 'password'
        ? { email: form.email.trim(), password: form.password }
        : { email: form.email.trim(), code: form.code.trim() };
      const res = await login(payload);
      await onAuthed(res, '登录成功');
    }
  } catch (err) {
    submitError.value = err instanceof Error ? err.message : '操作失败，请稍后重试';
  } finally {
    busy.value = false;
  }
}

async function onAuthed(res: AuthResponse, message: string): Promise<void> {
  const destination=requested.value
  setSession(res);
  closeSection()
  if(destination) void goSection(destination)
  nickname.value = res.user.nickname || '';
  form.password = '';
  form.code = '';
  form.nickname = '';
  devCode.value = '';
  submitError.value = '';
  infoMessage.value = '';
  clearFieldErrors();
  if (res.platforms) platforms.value = res.platforms;
  await loadAccountData();
  markDirty('all-business');
  showToast(message, 'success');
}

/* —— 账号数据 —— */
function resetLlmState(): void {
  llm.savedMode = 'default';
  llm.editMode = 'default';
  llm.savedBaseUrl = '';
  llm.savedModel = '';
  llm.baseUrl = '';
  llm.model = '';
  llm.apiKey = '';
  llm.apiKeySet = false;
  llm.apiKeyMasked = '';
  llm.engine = 'rule-agent';
  llm.dshAvailable = false;
  llm.dshModel = 'deepseek-flash';
  llm.deepseekConfigured = false;
  llm.sampleBaseUrl = '';
  llm.sampleModel = '';
  llm.busy = false;
  llm.testing = false;
  llm.message = '';
  llm.error = '';
  llm.testMessage = '';
  llm.testError = '';
}

async function loadDevices(): Promise<void> {
  if (!session.token) {
    devices.value = [];
    return;
  }
  devicesLoading.value = true;
  try {
    devices.value = (await listDevices()).items || [];
  } catch {
    if (session.token) showToast('设备列表加载失败，请稍后重试', 'error');
  } finally {
    devicesLoading.value = false;
  }
}

function applyLlm(response: LLMConfigResponse): void {
  const config = response.config;
  const defaults = response.defaults;
  llm.savedMode = config.mode;
  llm.editMode = config.mode;
  llm.savedBaseUrl = config.baseUrl || '';
  llm.savedModel = config.model || '';
  llm.baseUrl = config.baseUrl || '';
  llm.model = config.model || '';
  llm.apiKey = '';
  llm.apiKeySet = Boolean(config.apiKeySet);
  llm.apiKeyMasked = config.apiKeyMasked || '';
  llm.engine = defaults.engine || 'rule-agent';
  llm.dshAvailable = Boolean(defaults.dsh?.available);
  llm.dshModel = defaults.model || defaults.dsh?.model || 'deepseek-flash';
  llm.deepseekConfigured = Boolean(defaults.dsh?.deepseekConfigured);
  llm.sampleBaseUrl = defaults.sampleBaseUrl || '';
  llm.sampleModel = defaults.sampleModel || '';
}

async function loadLlm(): Promise<void> {
  if (!session.token) return;
  try {
    applyLlm(await getLlmConfig());
  } catch {
    // 模型配置加载失败不影响账号页其他区块；错误保留在下次操作时提示
  }
}

async function loadAccountData(): Promise<void> {
  if (!session.token) return;
  try {
    const me = await getMe();
    session.user = me.user;
    session.info = me.session;
    nickname.value = me.user.nickname || '';
    if (me.platforms) platforms.value = me.platforms;
  } catch {
    if (!session.token) {
      devices.value = [];
      resetLlmState();
      return;
    }
  }
  await Promise.all([loadDevices(), loadLlm()]);
}

async function saveNickname(): Promise<void> {
  if (savingNickname.value) return;
  profileError.value = '';
  const value = nickname.value.trim();
  if (!value) {
    profileError.value = '昵称不能为空';
    return;
  }
  if (value.length > 30) {
    profileError.value = '昵称最多 30 个字符';
    return;
  }
  savingNickname.value = true;
  try {
    const res = await updateMe(value);
    if (session.user) session.user = res.user;
    nickname.value = res.user.nickname || value;
    showToast('昵称已更新', 'success');
  } catch (err) {
    profileError.value = err instanceof Error ? err.message : '修改失败，请稍后重试';
  } finally {
    savingNickname.value = false;
  }
}

async function doLogout(): Promise<void> {
  if (loggingOut.value) return;
  loggingOut.value = true;
  try {
    await logout();
  } catch {
    // 即使服务端失败也清理本地会话
  }
  clearSession();
  closeSection()
  devices.value = [];
  nickname.value = '';
  deletePassword.value = '';
  deleteError.value = '';
  dangerOpen.value = false;
  resetLlmState();
  loggingOut.value = false;
  markDirty('all-business');
  showToast('已退出登录', 'success');
}

async function kick(device: SessionInfo): Promise<void> {
  if (device.current || kickingId.value) return;
  const ok = await showConfirm({
    title: '下线该设备',
    msg: `确定让「${platformLabelOf(device.platform)} · ${device.clientId}」下线吗？该设备需要重新登录。`,
    confirmButtonText: '下线',
    cancelButtonText: '取消',
  });
  if (!ok) return;
  kickingId.value = device.id;
  try {
    await revokeDevice(device.id);
    devices.value = devices.value.filter((item) => item.id !== device.id);
    showToast('设备已下线', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '下线失败，请稍后重试', 'error');
  } finally {
    kickingId.value = '';
  }
}

function toggleDanger(): void {
  dangerOpen.value = !dangerOpen.value;
  if (!dangerOpen.value) {
    deletePassword.value = '';
    deleteError.value = '';
  }
}

async function doDeleteAccount(): Promise<void> {
  if (deleting.value) return;
  deleteError.value = '';
  if (!deletePassword.value) {
    deleteError.value = '请输入当前密码确认注销';
    return;
  }
  const ok = await showConfirm({
    title: '注销账号（不可恢复）',
    msg: '将永久删除账号及其名下的装备账本、行程与复盘、足垫记录和 AI 模型配置，无法恢复。确定继续吗？',
    confirmButtonText: '确认注销',
    cancelButtonText: '取消',
  });
  if (!ok) return;
  deleting.value = true;
  try {
    await deleteAccount(deletePassword.value);
    clearSession();
    closeSection()
    devices.value = [];
    nickname.value = '';
    deletePassword.value = '';
    dangerOpen.value = false;
    resetLlmState();
    markDirty('all-business');
    showToast('账号及关联数据已删除', 'success');
  } catch (err) {
    deleteError.value = err instanceof Error ? err.message : '注销失败，请检查密码后重试';
  } finally {
    deleting.value = false;
  }
}

/* —— AI 模型配置 —— */
function switchLlmMode(next: LlmMode): void {
  if (llm.busy || llm.testing || llm.editMode === next) return;
  llm.editMode = next;
  llm.error = '';
  llm.message = '';
  llm.testError = '';
  llm.testMessage = '';
}

async function saveLlm(): Promise<void> {
  if (llm.busy) return;
  llm.error = '';
  llm.message = '';
  llm.testError = '';
  llm.testMessage = '';
  if (llm.editMode === 'custom') {
    if (!llm.baseUrl.trim()) {
      llm.error = '请填写接口地址 Base URL';
      return;
    }
    if (!llm.model.trim()) {
      llm.error = '请填写模型名称';
      return;
    }
  }
  llm.busy = true;
  try {
    const res = await saveLlmConfig({
      mode: llm.editMode,
      baseUrl: llm.baseUrl.trim(),
      model: llm.model.trim(),
      apiKey: llm.apiKey.trim(),
    });
    applyLlm(res);
    llm.message = res.message || '模型配置已保存';
    markDirty('plan');
    showToast('模型配置已保存', 'success');
  } catch (err) {
    llm.error = err instanceof Error ? err.message : '保存模型配置失败，请稍后重试';
  } finally {
    llm.busy = false;
  }
}

async function testLlm(): Promise<void> {
  if (llm.testing || llm.busy || llm.savedMode !== 'custom' || !llm.apiKeySet) return;
  llm.testing = true;
  llm.testError = '';
  llm.testMessage = '';
  llm.message = '';
  llm.error = '';
  try {
    const res = await testLlmConfig();
    llm.testMessage = `连接成功 · ${res.model} · 延迟 ${res.latencyMs}ms`;
    showToast('连接测试通过', 'success');
  } catch (err) {
    llm.testError = err instanceof Error ? err.message : '模型接口测试失败，请检查配置';
  } finally {
    llm.testing = false;
  }
}

async function resetLlm(): Promise<void> {
  if (llm.busy || llm.testing) return;
  const ok = await showConfirm({
    title: '恢复平台默认模型',
    msg: '将删除已保存的自定义接口地址、模型与 API Key，恢复使用平台默认 DSH SDK。确定继续吗？',
    confirmButtonText: '恢复默认',
    cancelButtonText: '取消',
  });
  if (!ok) return;
  llm.busy = true;
  llm.error = '';
  llm.message = '';
  llm.testError = '';
  llm.testMessage = '';
  try {
    const res = await deleteLlmConfig();
    applyLlm(res);
    llm.message = res.message || '已恢复平台默认模型';
    markDirty('plan');
    showToast('已恢复平台默认模型', 'success');
  } catch (err) {
    llm.error = err instanceof Error ? err.message : '恢复默认失败，请稍后重试';
  } finally {
    llm.busy = false;
  }
}

let focusAuth=false
onLoad(options=>{ focusAuth=options?.focus==='auth' })
// H5 在同一路径复用页面实例。按本次实际链接重读入口，不沿用上次展开的表单。
function handleEntry(){
  // #ifdef H5
  if(normalizeHashPath(location.hash)!==ACCOUNT_PATH){
    closeSection()
    themeSheet.value=false
    return
  }
  focusAuth=new URLSearchParams(location.hash.split('?')[1] || '').get('focus')==='auth'
  // #endif
  if(!focusAuth) return
  focusAuth=false
  void goSection('auth')
}
onMounted(async () => {
  restoreSession();
  // #ifdef H5
  window.addEventListener('hashchange',handleEntry)
  // #endif
  handleEntry()
  restoreCooldown();
  startTick();
  if (consumeDemoResetNotice()) showToast('演示数据已重置，请重新登录', 'info');
  if (session.user) nickname.value = session.user.nickname || '';
  if (!form.email && uiState.accountForm.email) form.email = uiState.accountForm.email;

  try {
    const meta = await getMeta();
    version.value = meta.version;
    platforms.value = meta.platforms || {};
    auth.smtpConfigured = meta.auth.smtpConfigured;
    auth.devMode = meta.auth.devMode;
    codeTtl.value = meta.auth.codeTtlSeconds || 600;
  } catch (err) {
    metaError.value = err instanceof Error ? err.message : '元信息加载失败';
  }

  if (session.token) await loadAccountData();
  initialized.value = true;
});

onShow(() => {
  if (initialized.value && consumeDirty('account')) void loadAccountData();
  // #ifndef H5
  if(initialized.value) handleEntry()
  // #endif
})
onBackPress(()=>closeDialog())
onUnmounted(() => {
  // #ifdef H5
  window.removeEventListener('hashchange',handleEntry)
  // #endif
  if (tickTimer) {
    clearInterval(tickTimer);
    tickTimer = null;
  }
});
</script>

<style scoped>
/* —— 未登录玻璃卡（桌面左右分栏） —— */
.auth-wrap {
  display: flex;
  justify-content: center;
  padding: 8px 0 16px;
}
.auth-card {
  width: 100%;
  max-width: 960px;
  border-radius: var(--he-home-panel-radius);
  background: var(--he-glass-bg);
  backdrop-filter: var(--he-glass-filter);
  box-shadow: var(--he-shadow-lg), var(--he-card-highlight);
}
.auth-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: var(--he-space-6);
  align-items: start;
}
.auth-aside {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding-right: var(--he-space-6);
  border-right: 1px solid var(--he-color-border);
  min-width: 0;
}
.auth-eyebrow {
  font-size: var(--he-fs-11);
  letter-spacing: var(--he-tracking-eyebrow);
  color: var(--he-color-muted);
}
.auth-title {
  font-size: var(--he-fs-22);
  font-weight: 800;
  line-height: var(--he-leading-title);
  letter-spacing: var(--he-tracking-zh-title);
  color: var(--he-color-text);
}

.auth-points {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 4px;
}
.auth-main {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}
.tab-row,
.method-row,
.chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.method-row {
  margin-top: 10px;
}
.auth-hint {
  display: block;
  margin-top: 8px;
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
}
.code-row {
  display: flex;
  gap: 8px;
  align-items: center;
}
.code-input {
  flex: 1 1 auto;
  min-width: 0;
}
.dev-box {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-top: 4px;
}
.submit-row {
  margin-top: 16px;
}
.status-slot {
  margin-top: 10px;
}
.auth-foot {
  display: block;
  margin-top: 12px;
  font-size: var(--he-fs-11);
  line-height: 1.55;
  color: var(--he-color-muted);
}

/* —— 已登录布局 —— */
.account-layout {
  display: flex;
  flex-direction: column;
  gap: var(--he-section-gap);
  padding-bottom: 8px;
  width: 100%;
  max-width: 960px;
  margin: 0 auto;
}
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.card-head :deep(.ui-section-title) {
  margin-bottom: 0;
}
.card-desc {
  display: block;
  margin: 8px 0 12px;
  font-size: var(--he-fs-12);
  line-height: var(--he-leading-zh);
  color: var(--he-color-muted);
  max-width: 42em;
}
.profile-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
  gap: var(--he-space-6);
  margin-top: 10px;
  align-items: start;
}
.profile-edit {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
}
.nickname-row {
  display: flex;
  gap: 8px;
  align-items: center;
}
.nickname-input {
  flex: 1 1 auto;
  min-width: 0;
}
.device-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.device-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 12px;
  min-height: 56px;
  border-radius: var(--he-control-radius-sm);
  border: 1px solid var(--he-color-border);
  background: rgba(255, 255, 255, 0.025);
}
.device-row.current {
  border-color: rgba(var(--he-color-accent-rgb), 0.4);
  background: rgba(var(--he-color-accent-rgb), 0.05);
}
.device-main {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
  flex: 1 1 auto;
}
.device-ua {
  display: block;
  font-size: var(--he-fs-11);
  line-height: 1.5;
  color: var(--he-color-body-soft);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.device-action {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  min-width: 96px;
}
.platform-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
.platform-card {
  min-width: 0;
  gap: 6px;
}
.platform-card.current {
  border-color: rgba(var(--he-color-accent-rgb), 0.4);
  box-shadow: var(--he-shadow-sm), inset 0 1px 0 rgba(var(--he-color-accent-rgb), 0.2), var(--he-card-bottom-edge);
}
.platform-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.platform-name {
  font-size: var(--he-fs-14);
  font-weight: 700;
  color: var(--he-color-text);
  line-height: var(--he-leading-title);
}
.platform-notes {
  display: block;
  font-size: var(--he-fs-11);
  line-height: 1.55;
  color: var(--he-color-muted);
}

/* —— AI 模型配置 —— */
.llm-mode-row {
  margin-bottom: 10px;
}
.llm-form {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 4px 12px;
}
.llm-form .field:last-child {
  grid-column: span 2;
}
.api-key-input {
  letter-spacing: 0.08em;
}
.llm-tip {
  display: block;
  margin-top: 6px;
  font-size: var(--he-fs-11);
  line-height: 1.55;
  color: var(--he-color-warning);
}
.llm-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}
.llm-current {
  margin-top: 10px;
  padding: 8px 10px;
  border-radius: var(--he-control-radius-sm);
  border: 1px solid var(--he-color-border);
  background: rgba(255, 255, 255, 0.025);
}

/* —— 危险区 —— */
.danger-body {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-top: 8px;
}
.danger-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 8px;
}

.field-error {
  font-size: var(--he-fs-12);
  line-height: 1.45;
  color: var(--he-color-danger);
  display: block;
}

@media (max-width: 959px) {
  .auth-grid {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--he-space-4);
  }
  .auth-main { order: -1; }
  .auth-aside {
    padding-right: 0;
    padding-bottom: var(--he-space-4);
    border-right: 0;
    border-bottom: 1px solid var(--he-color-border);
  }
  .profile-grid {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--he-space-4);
  }
}

@media (max-width: 767px) {
  .platform-grid,
  .llm-form {
    grid-template-columns: minmax(0, 1fr);
  }
  .llm-form .field:last-child {
    grid-column: span 1;
  }
  .device-row {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }
  .device-action {
    min-width: 0;
    justify-content: flex-start;
  }
  .code-row,
  .nickname-row {
    flex-wrap: wrap;
  }
  .code-input,
  .nickname-input {
    flex: 1 1 160px;
  }
}
.user-monogram { width:56px; height:56px; background:var(--he-color-accent); color:var(--he-color-on-accent); border:2px solid var(--he-color-border); border-radius:50%; display:grid; place-items:center; font-size:24px; font-weight:700; margin-bottom:12px; }
.account-layout :deep(.account-danger) { border-color: var(--he-color-danger) !important; background: var(--he-color-soft-warn) !important; }
.device-row.current { background: var(--he-color-soft-accent); border-color: var(--he-color-border); }
.device-ua { overflow-wrap:anywhere; }
.auth-main { min-width:0; }
.auth-points { line-height:1.7; }
@media(max-width:560px){.auth-aside { border:0; padding-top:20px; }}
</style>

<style scoped>
.personal{padding:24px 0 12px;color:var(--he-color-text);font-size:14px;line-height:1.5}
.identity,.setting,.theme-trigger,.detail-head{display:flex;align-items:center;gap:12px}
.identity,.detail-head{justify-content:space-between}
.identity{margin-bottom:24px}
.heading{display:flex;align-items:center;gap:10px;font-size:28px;line-height:1.3;font-weight:800}
.identity-note,.caption,.env{display:block;color:var(--he-color-muted);overflow-wrap:anywhere;font-weight:500}
.identity-note{margin-top:6px}
.env,.caption,.lock{font-size:13px}
.dashboard{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.section-label{display:block;font-size:17px;font-weight:800;margin-bottom:12px}
.surface{background:var(--he-color-panel);border:1px solid var(--he-line);border-radius:18px;box-shadow:0 3px 10px #14261c06}
.shortcuts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.quick{display:flex;flex-direction:column;align-items:flex-start;padding:16px;gap:4px}
.symbol{display:grid;place-items:center;width:36px;height:36px;background:var(--he-color-soft-accent);border-radius:12px;margin-bottom:4px}
.row-name{display:block;font-weight:750;font-size:16px}
.theme-trigger{margin-top:12px;padding:16px;font-weight:700}
.theme-trigger>view:first-child,.setting-copy{flex:1;min-width:0}
.palette,.theme-swatches{display:flex;border-radius:6px;overflow:hidden;border:1px solid var(--he-line)}
.palette>view,.mine-swatch{width:16px;height:18px}
.settings{padding:0 18px}
.setting{min-height:68px;padding:12px 0;box-sizing:border-box}
.setting+.setting{border-top:1px solid var(--he-line)}
.setting .caption{margin-top:3px}
.lock{display:flex;gap:4px;align-items:center;color:var(--he-color-muted)}
.arrow{font-size:22px}
.personal [role=button]{cursor:pointer}
.personal [role=button]:focus-visible,.theme-card:focus-visible,.theme-close:focus-visible{outline:3px solid var(--he-color-caution);outline-offset:2px}
.quick:hover,.setting[role=button]:hover,.theme-trigger:hover{background:var(--he-color-surface)}
.detail{margin:20px auto 0;max-width:960px}
.detail-head{font-size:17px;font-weight:750;margin-bottom:8px}
.collapse{min-width:44px;line-height:44px;text-align:center;font-size:14px}
.sign-out{text-align:right}
.personal .detail :deep(.app-card){border-width:1px!important;box-shadow:none!important;border-radius:18px!important}
@media(max-width:900px){
 .personal{padding-top:14px}
 .heading{font-size:24px}
 .identity{margin-bottom:16px}
 .identity-note{font-size:13px}
 .dashboard{grid-template-columns:minmax(0,1fr);gap:16px}
 .quick{padding:12px;gap:3px}
 .row-name{font-size:15px}
 .caption,.lock{font-size:12px}
 .section-label{margin-bottom:8px}
 .theme-trigger{padding:12px}
 .setting{gap:8px}
 .settings{padding:0 12px}
 .detail{margin-top:12px}
}
@media(max-width:359px){.shortcuts{grid-template-columns:1fr}.theme-trigger{flex-wrap:wrap}.palette{order:3}.identity{flex-wrap:wrap}}
.theme-overlay { position: fixed; inset: 0; z-index: 120; background: rgba(10, 20, 15, 0.5); display: flex; align-items: flex-end; justify-content: center; padding: 20px 12px calc(16px + var(--syz-safe-bottom)); box-sizing: border-box; }
.theme-sheet { width: min(860px, 100%); max-height: 86vh; overflow-y: auto; background: var(--he-color-panel); color: var(--he-color-text); border: 2.5px solid var(--he-color-border); border-radius: 26px; box-shadow: 6px 6px 0 var(--pop-ink); padding: 16px; box-sizing: border-box; }
.theme-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 10px; }
.theme-title { font-size: 17px; font-weight: 800; color: var(--he-color-text); }
.theme-close { min-height: 44px; padding: 0 14px; border-radius: 999px; border: 2px solid var(--he-color-border); background: var(--he-color-panel); color: var(--he-color-text); font-size: 13px; font-weight: 800; display: inline-flex; align-items: center; cursor: pointer; }
.theme-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 10px; }
.theme-card { display: flex; flex-direction: column; gap: 4px; padding: 12px; border-radius: 20px; border: 2px solid var(--he-color-border); background: var(--he-color-surface); cursor: pointer; min-height: 132px; box-sizing: border-box; }
.theme-card.on { box-shadow: 0 0 0 3px var(--he-color-caution), 2px 2px 0 var(--pop-ink); }
.theme-card.coming { opacity: 0.55; cursor: not-allowed; }
.theme-card-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 4px; }
.theme-globe { width: 38px; height: 38px; border-radius: 50%; border: 2.5px solid; position: relative; overflow: hidden; flex: none; }
.theme-globe-land { position: absolute; left: 18%; top: 30%; width: 44%; height: 36%; border-radius: 40% 60% 50% 50%; opacity: 0.9; }
.theme-name { font-size: 15px; font-weight: 800; color: var(--he-color-text); }
.theme-en { font-size: 11px; color: var(--he-color-muted); font-family: var(--he-font-mono); }
.theme-tags { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 4px; }
.theme-tag { font-size: 11px; font-weight: 600; padding: 1px 7px; border-radius: 999px; border: 1.5px solid var(--he-color-border); background: var(--he-color-panel); color: var(--he-color-text); }
.theme-tag.on { background: var(--he-color-accent); color: var(--he-color-on-accent); }
.theme-tag.coming-tag { background: var(--he-color-warning); color: var(--he-color-on-warning); }
.theme-note { display: block; margin-top: 10px; font-size: 12px; color: var(--he-color-muted); line-height: 1.6; }
</style>
