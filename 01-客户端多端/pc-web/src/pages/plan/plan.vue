<!-- 规划页（pages/plan/plan.vue · v0.8 双模式：AI 推荐 / 手动规划）
  职责：模式分段 [AI 推荐] [手动规划]（?mode=ai|manual 直达，默认 ai）。
  - AI 推荐：唯一承载 AgentPanel（山野搭子 · AI 规划助手）的页面：文字/语音/拍照识别装备、路线/装备/组合规划卡片；
    推荐路线自动收录到「我的路线（source=ai）」、推荐装备自动写入「推荐装备（source=ai）」并展示已收录状态。
  - 手动规划：保留 v0.4 全部表单与结果（三套方案、五维评分、检查单、应急卡、天气、边界声明），
    新增结果卡片「保存到我的路线」（已保存态）、装备清单逐项「加入我的装备 / 想买」与「查看推荐装备」。
  红线：规则引擎负责安全必需项与风险提示，AI 只做摘要不改判；平台不是导航、向导或救援机构。 -->
<template>
  <PageShell active="plan" :version="version">
    <view class="plan-wrap">
    <!-- v0.9：移动端 AI 模式也保留紧凑页头（标题+一行说明），不再隐藏 -->
    <PageHeader v-if="mode === 'ai'" :class="{ compact: isMobile && mode === 'ai' }" icon="paperplane" eyebrow="PLANNER" title="规划" desc="AI 推荐对话规划路线与装备；手动规划按条件匹配路线并生成方案。评分与安全提示由规则引擎计算。" />

    <view v-if="mode==='manual'" class="atlas-banner">手动规划<text>在山野间，规划属于你的徒步路线</text></view>
    <view class="plan-mode-row">
      <view class="plan-mode-seg" role="tablist" aria-label="规划模式">
        <view
          v-for="m in modeItems" :key="m.key" class="plan-mode-item" :class="{ on: mode === m.key }"
          role="tab" tabindex="0" :aria-selected="mode === m.key ? 'true' : 'false'"
          @click="switchMode(m.key)" @keydown.enter.prevent="switchMode(m.key)"
        >{{ m.label }}</view>
      </view>
      <text class="plan-mode-hint">{{ mode === 'ai' ? '对话结果自动收录到「我的路线」与「推荐装备」' : '手动填条件生成方案，可保存到我的路线并加入装备台账' }}</text>
    </view>

    <!-- ============ AI 推荐（Agent 对话） ============ -->
    <view v-show="mode === 'ai'" class="plan-ai">
      <view v-if="!isMobile" class="plan-ai-aside">
        <AppCard>
          <text class="pa-title">山野搭子 · AI 规划助手</text>
          <text class="pa-desc">可以让我：</text>
          <text class="pa-line">· 只规划路线：说目的地、天数、体能，获得可解释的路线方案；</text>
          <text class="pa-line">· 只规划装备：说场景与预算，获得来源与不确定项清晰的装备建议；</text>
          <text class="pa-line">· 路线和装备一起：如「周末香山半天新手要带什么装备」。</text>
          <text class="pa-line">· 拍照识别装备：拍照 → 识别确认卡（低置信默认不勾选）→ 勾选批量入库；</text>
          <text class="pa-line">· 语音提问：按住/点击麦克风，上滑或 Esc 取消，转写文本只回填输入框。</text>
          <text class="pa-note">推荐路线自动落入「我的路线」，推荐装备自动写入「推荐装备」并去重；装备须你确认「加入我的装备」才进入台账。结论为行前参考，出发前请向官方复核开放、预约与天气。</text>
          <view class="pa-actions">
            <AppButton variant="ghost" size="sm" icon="map-pin" @click="goIndex">在地球上查看</AppButton>
            <AppButton variant="ghost" size="sm" icon="list" @click="goMyRoutes">我的路线</AppButton>
            <AppButton variant="ghost" size="sm" icon="gear" @click="goRecommendGear">推荐装备</AppButton>
          </view>
        </AppCard>
        <AppCard v-if="recentRoutes.length">
          <text class="pa-title">已收录的 AI 路线</text>
          <view v-for="item in recentRoutes" :key="item.id" class="pa-recent-row">
            <text class="pa-recent-name">{{ item.title }}</text>
            <text class="pa-recent-go" role="button" tabindex="0" @click="openMyRoutes" @keydown.enter.prevent="openMyRoutes">查看 ›</text>
          </view>
        </AppCard>
      </view>
      <view class="plan-ai-chat" :class="{ mobile: isMobile }">
        <AgentPanel :agent-info="agentInfo" :initial-draft="agentDraft" @locate="onLocate" />
      </view>
    </view>

    <!-- ============ 手动规划 ============ -->
    <view v-show="mode === 'manual'">
      <view v-show="!result" class="plan-form-wrap" :class="{ concealed: !!result }">
        <view class="atlas-aside">规划你的<view>下一段山野</view><text>从一条合适的路线开始，走进山林。</text></view>
        <view class="atlas-filter">
          <picker :range="activities" :value="activities.indexOf(form.activity)" @change="form.activity=activities[$event.detail.value]">{{ form.activity }} ▾</picker>
          <picker :range="fitOptions" :value="fitOptions.indexOf(form.fitness)" @change="form.fitness=fitOptions[$event.detail.value]">{{ form.fitness }} ▾</picker>
          <picker :range="durations" range-key="label" :value="durations.findIndex(d=>d.key===form.durationKey)" @change="form.durationKey=durations[$event.detail.value].key">{{ currentHours() }} 小时 ▾</picker>
          <text class="atlas-note">活动类型 · 体能自评 · 目标时长</text>
        </view>
        <TrailSketch />
        <AppCard class="plan-form-card">
          <view class="atlas-pines" />
          <view class="atlas-sub">行程偏好</view>
          <view class="pf-grid">
            <view class="pf-section">
              <text class="field-label">出发日期</text>
              <picker mode="date" :value="form.date" @change="onDatePick">
                <view class="he-input pf-picker">{{ form.date || '选择日期（可留空）' }} ▾</view>
              </picker>
            </view>
            <view class="pf-section">
              <text class="field-label">预算（元，可留空）</text>
              <input v-model="budgetText" class="he-input" type="number" maxlength="7" placeholder="如 500" aria-label="预算" />
            </view>
          </view>

          <view class="pf-section">
            <text class="field-label">同行</text>
            <view class="chip-row">
              <AppChip v-for="p in partyOptions" :key="p" :label="p" :selected="form.party === p" @change="form.party = p" />
            </view>
          </view>
          <view class="pf-section">
            <text class="field-label">风险偏好</text>
            <view class="chip-row">
              <AppChip v-for="r in riskOptions" :key="r" :label="r" :selected="form.riskTolerance === r" @change="form.riskTolerance = r" />
            </view>
          </view>

          <view class="pf-more-toggle" role="button" tabindex="0" :aria-expanded="moreOpen ? 'true' : 'false'" @click="moreOpen = !moreOpen" @keydown.enter.prevent="moreOpen = !moreOpen">
            <text>{{ moreOpen ? '收起更多选项' : '更多选项（已有装备 / 紧急联系人）' }}</text>
          </view>
          <view v-if="moreOpen" class="pf-more">
            <text class="field-label">已有装备（可多选）</text>
            <view class="chip-row">
              <AppChip v-for="g in ownedOptions" :key="g" :label="g" :selected="form.ownedGear.includes(g)" @change="toggleOwned(g)" />
            </view>
            <text class="field-label">紧急联系人（可选）</text>
            <input v-model="form.emergencyContact" class="he-input" maxlength="100" placeholder="姓名与电话，例如：李四 13900000000" aria-label="紧急联系人" />
          </view>

          <text v-if="hintRoute" class="pf-hint">已从「{{ hintRoute }}」带入，可调整条件后生成方案。</text>
          <text v-if="error" class="field-error">{{ error }}</text>
          <view class="atlas-note">方案仅依据表单和路线库生成，不包含草图。</view><view class="pf-submit">
            <AppButton variant="primary" size="lg" icon="paperplane" :loading="loading" loading-text="生成中…" :disabled="loading" @click="generate">生成方案</AppButton>
          </view>
        </AppCard>
      </view>

      <view v-if="result" class="plan-result">
        <view class="pr-head">
          <view>
            <text class="pr-title">{{ resultTitle }}</text>
            <text class="pr-sub">{{ result.summary?.headline || '规则引擎按匹配分排序，安全必需项与风险提示不可被 AI 改写。' }}</text>
          </view>
          <AppButton variant="ghost" size="sm" icon="undo" @click="backToForm">修改条件</AppButton>
        </view>

        <AppEmpty v-if="!result.options.length" title="暂无可用方案" desc="当前条件过严或信息不足，请调整时长、体能或预算后重试。" cta-text="修改条件" @cta="backToForm" />

        <scroll-view v-else scroll-x class="pr-options">
          <view class="pr-options-row">
            <view
              v-for="opt in result.options" :key="opt.roleKey" class="pr-option" :class="{ on: activeRole === opt.roleKey }"
              role="button" tabindex="0" :aria-pressed="activeRole === opt.roleKey" @click="activeRole = opt.roleKey" @keydown.enter.prevent="activeRole = opt.roleKey"
            >
              <view class="pr-option-top">
                <text class="pr-role">{{ opt.role }}</text>
                <text class="pr-score">{{ opt.score }}<text class="pr-score-unit"> 分</text></text>
              </view>
              <text class="pr-name">{{ opt.route.name }}</text>
              <text class="pr-meta">{{ opt.route.distanceKm }} km · 爬升 {{ opt.route.ascentM }} m · {{ opt.route.durationHours }} h</text>
              <text class="pr-reason">{{ opt.reasons[0] || opt.route.summary }}</text>
            </view>
          </view>
        </scroll-view>

        <template v-if="activeOption">
          <AppCard class="pr-detail">
            <view class="pr-detail-head">
              <text class="pr-detail-title">{{ activeOption.role }} · {{ activeOption.route.name }}</text>
              <AppTag :tone="activeOption.roleKey === 'challenge' ? 'warn' : activeOption.roleKey === 'bailout' ? 'info' : 'accent'" :label="activeOption.score + ' 分'" />
            </view>
            <TrailProfile :key="activeOption.route.id" :route="activeOption.route" /><text class="pr-detail-meta">{{ activeOption.route.region }} · {{ activeOption.route.type }} · 难度 {{ activeOption.route.difficulty }} · 风险{{ activeOption.route.riskLevel }} · 来源 {{ activeOption.source.label }} · 更新 {{ activeOption.updatedAt }}</text>

            <text class="pr-block-title">五维评分</text>
            <view class="pr-bars">
              <view v-for="bar in breakdownBars" :key="bar.key" class="bar-row">
                <text class="bar-label">{{ bar.label }}</text>
                <view class="bar-track"><view class="bar-fill" :style="{ width: Math.max(4, bar.value) + '%' }" /></view>
                <text class="bar-val">{{ bar.value }}</text>
              </view>
            </view>

            <view v-if="activeOption.reasons.length" class="pr-lines">
              <text class="pr-block-title">推荐理由</text>
              <text v-for="(line, i) in activeOption.reasons" :key="'rs' + i" class="pr-line">· {{ line }}</text>
            </view>
            <view v-if="activeOption.cautions.length" class="pr-lines">
              <text class="pr-block-title">风险提示</text>
              <text v-for="(line, i) in activeOption.cautions" :key="'ct' + i" class="pr-line warn">· {{ line }}</text>
            </view>
            <view v-if="activeOption.uncertainties.length" class="pr-lines">
              <text class="pr-block-title">不确定项</text>
              <text v-for="(line, i) in activeOption.uncertainties" :key="'un' + i" class="pr-line">· {{ line }}</text>
            </view>

            <!-- 折叠面板：装备清单 / 检查单 / 应急卡 / 天气窗口 / 边界声明 -->
            <view class="pr-fold" role="button" tabindex="0" :aria-expanded="fold.gear ? 'true' : 'false'" @click="fold.gear = !fold.gear" @keydown.enter.prevent="fold.gear = !fold.gear">
              <text class="pr-fold-title">装备清单（{{ activeOption.gear.summary.total }} 项，缺口 {{ activeOption.gear.summary.missingRequired }} 项，约 ¥{{ activeOption.gear.summary.estimatedCost.low }}–{{ activeOption.gear.summary.estimatedCost.high }}）</text>
              <text class="pr-fold-icon">{{ fold.gear ? '−' : '+' }}</text>
            </view>
            <view v-if="fold.gear" class="pr-fold-body">
              <view v-for="item in activeOption.gear.items" :key="item.id" class="gear-row">
                <view class="gear-check" :class="{ owned: item.owned }"><text>{{ item.owned ? '✓' : item.necessity.slice(0, 1) }}</text></view>
                <view class="gear-main">
                  <text class="gear-name">{{ item.name }} <text class="tiny muted">{{ item.category }} · {{ item.necessity }} · ¥{{ item.priceRange[0] }}–{{ item.priceRange[1] }}</text></text>
                  <text class="gear-sub">{{ item.why }}</text>
                  <view class="gear-item-actions">
                    <AppButton variant="ghost" size="sm" icon="plus" :loading="gearBusy === gearItemKey(item) + ':join'" :disabled="gearJoined[gearItemKey(item)]" @click="joinPlanGear(item)">{{ gearJoined[gearItemKey(item)] ? '已加入' : '加入我的装备' }}</AppButton>
                    <AppButton variant="ghost" size="sm" icon="star" :loading="gearBusy === gearItemKey(item) + ':wish'" :disabled="gearWished[gearItemKey(item)]" @click="wishPlanGear(item)">{{ gearWished[gearItemKey(item)] ? '已想买' : '想买' }}</AppButton>
                  </view>
                </view>
              </view>
              <text v-if="activeOption.gear.notes.length" class="tiny muted">{{ activeOption.gear.notes.join('；') }}</text>
              <view class="gear-foot-action">
                <AppButton variant="text" size="sm" icon="gear" @click="goRecommendGear">查看推荐装备 ›</AppButton>
              </view>
            </view>

            <view class="pr-fold" role="button" tabindex="0" :aria-expanded="fold.checklist ? 'true' : 'false'" @click="fold.checklist = !fold.checklist" @keydown.enter.prevent="fold.checklist = !fold.checklist">
              <text class="pr-fold-title">出发前检查单（{{ activeOption.checklist.length }} 项）</text>
              <text class="pr-fold-icon">{{ fold.checklist ? '−' : '+' }}</text>
            </view>
            <view v-if="fold.checklist" class="pr-fold-body">
              <text v-for="item in activeOption.checklist" :key="item.id" class="pr-line">· {{ item.label }}：{{ item.detail }}</text>
            </view>

            <view class="pr-fold" role="button" tabindex="0" :aria-expanded="fold.emergency ? 'true' : 'false'" @click="fold.emergency = !fold.emergency" @keydown.enter.prevent="fold.emergency = !fold.emergency">
              <text class="pr-fold-title">应急卡</text>
              <text class="pr-fold-icon">{{ fold.emergency ? '−' : '+' }}</text>
            </view>
            <view v-if="fold.emergency" class="pr-fold-body">
              <text class="pr-line">紧急联系人：{{ activeOption.emergencyCard.contact || '未填写（建议出发前告知亲友行程）' }}</text>
              <text class="pr-line">最近救援：{{ activeOption.emergencyCard.nearestRescue.name }} {{ activeOption.emergencyCard.nearestRescue.phone }}</text>
              <text class="pr-line">下撤出口：{{ activeOption.emergencyCard.exits.join(' / ') }}</text>
              <text class="pr-line">集合点：{{ activeOption.emergencyCard.meetingPoint }}</text>
              <text class="pr-line tiny muted">{{ activeOption.emergencyCard.boundary }}</text>
            </view>

            <view class="pr-fold" role="button" tabindex="0" :aria-expanded="fold.weather ? 'true' : 'false'" @click="fold.weather = !fold.weather" @keydown.enter.prevent="fold.weather = !fold.weather">
              <text class="pr-fold-title">天气窗口（{{ result.weather?.available ? '可用' : '不可用/降级' }}）</text>
              <text class="pr-fold-icon">{{ fold.weather ? '−' : '+' }}</text>
            </view>
            <view v-if="fold.weather" class="pr-fold-body">
              <template v-if="result.weather?.available">
                <text class="pr-line">来源 {{ result.weather.source }} · 获取时间 {{ result.weather.fetchedAt || '—' }}</text>
                <view v-for="day in result.weather.window || []" :key="day.date" class="day-row" :class="{ target: day.date === result.weather.targetDate }">
                  <text class="day-date">{{ day.date }}</text>
                  <text class="day-weather">{{ day.weather }} {{ day.tempMinC }}~{{ day.tempMaxC }}℃</text>
                  <text class="day-risk">{{ day.risks.join('；') || '常规关注' }}</text>
                </view>
                <text v-if="result.weather.warnings?.length" class="pr-line warn">{{ result.weather.warnings.join('；') }}</text>
                <text class="pr-line tiny muted">{{ result.weather.note || '天气为模型预报，出发前请复核当地气象部门最新预警。' }}</text>
              </template>
              <text v-else class="pr-line">天气暂不可用（{{ result.weather?.reason || '未获取' }}），请以当地气象部门为准；不以猜测替代。</text>
            </view>

            <view class="pr-fold" role="button" tabindex="0" :aria-expanded="fold.boundary ? 'true' : 'false'" @click="fold.boundary = !fold.boundary" @keydown.enter.prevent="fold.boundary = !fold.boundary">
              <text class="pr-fold-title">边界声明</text>
              <text class="pr-fold-icon">{{ fold.boundary ? '−' : '+' }}</text>
            </view>
            <view v-if="fold.boundary" class="pr-fold-body">
              <text v-for="(line, i) in result.boundaries || []" :key="'bd' + i" class="pr-line tiny muted">· {{ line }}</text>
            </view>
          </AppCard>

          <view class="pr-actions">
            <view class="atlas-note">仅保存选定方案，不保存示意草图。</view><AppButton variant="primary" size="lg" icon="star" :loading="saving" :disabled="saving || saved" @click="saveToMine">{{ saved ? '已保存到我的路线' : '保存到我的路线' }}</AppButton>
            <AppButton variant="ghost" size="lg" icon="map-pin" @click="openDetail">查看路线详情</AppButton>
            <AppButton variant="ghost" size="lg" icon="gear" @click="goRecommendGear">查看推荐装备</AppButton>
          </view>
          <text class="pr-foot">以上为行前参考；路线开放、预约与天气请向官方复核。平台不是导航、专业向导或救援机构。</text>
        </template>
      </view>
    </view>
    </view>
  </PageShell>
</template>

<script setup lang="ts">
import TrailProfile from "@/components/ui/TrailProfile.vue";
import TrailSketch from "@/components/map/TrailSketch.vue";
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import AgentPanel from '@/components/agent/AgentPanel.vue';
import { showToast } from '@/components/ui/feedback';
import {
  createGear, createGearRecommendation, createMyRoute, createPlan, getMeta, listMyRoutes, updateGearRecommendationStatus,
} from '@/api';
import { navigateSafe, takePlanningQuery, withQuery } from '@/services/nav';
import type { AgentRecommendationRoute, GearItem, PlanOption, PlanResponse, UserRoute } from '@/types';

const version = ref('v0.0.3');
type PlanMode = 'ai' | 'manual';
const modeItems: Array<{ key: PlanMode; label: string }> = [
  { key: 'ai', label: 'AI 推荐' },
  { key: 'manual', label: '手动规划' },
];
const mode = ref<PlanMode>('ai');
const isMobile = ref(uni.getWindowInfo().windowWidth <= 900);
const agentInfo = ref<Record<string, unknown>>({});
const agentDraft = ref('');
const recentRoutes = ref<UserRoute[]>([]);
let pendingQuery = '';

const activities = ['徒步登山', '越野跑', '骑行', '滑雪', '自驾', '攀岩', '水上'];
const durations = [
  { key: 'half', label: '半日', hours: 4 },
  { key: 'one', label: '1 日', hours: 8 },
  { key: 'two', label: '2 日+', hours: 16 },
];
const fitOptions = ['新手', '进阶', '挑战'];
const partyOptions = ['独行', '朋友', '家庭', '团队'];
const riskOptions = ['保守', '均衡', '进取'];
const ownedOptions = ['鞋靴', '鞋垫', '匹配袜', '背包', '冲锋衣', '头灯', '登山杖', '急救包'];

const form = reactive({
  activity: '徒步登山',
  durationKey: 'half',
  date: '',
  fitness: '新手',
  party: '朋友',
  riskTolerance: '均衡',
  ownedGear: [] as string[],
  emergencyContact: '',
});
const budgetText = ref('');
const moreOpen = ref(false);
const loading = ref(false);
const error = ref('');
const result = ref<PlanResponse | null>(null);
const activeRole = ref('');
const saving = ref(false);
const saved = ref(false);
const hintRoute = ref('');
const fold = reactive({ gear: true, checklist: false, emergency: false, weather: true, boundary: false });
const gearBusy = ref('');
const gearJoined = reactive<Record<string, boolean>>({});
const gearWished = reactive<Record<string, boolean>>({});
const LEDGER_CATS = ['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他'];

const activeOption = computed<PlanOption | null>(() => {
  const options = result.value?.options || [];
  return options.find((item) => item.roleKey === activeRole.value) || options[0] || null;
});
/** 结果标题按后端实际返回数量展示：0 套给调整条件出口，1 套直接展示，2 套及以上才提示切换对比 */
const resultTitle = computed(() => {
  const count = result.value?.options.length || 0;
  if (count === 0) return '暂无可用方案，请调整条件';
  if (count === 1) return '为你匹配 1 套方案';
  return `为你匹配 ${count} 套方案，可切换对比`;
});
const breakdownBars = computed(() => {
  const b = activeOption.value?.breakdown;
  if (!b) return [];
  return [
    { key: 'fitness', label: '体能匹配', value: Number((b as Record<string, number>).fitness) || 0 },
    { key: 'time', label: '时间匹配', value: Number((b as Record<string, number>).time) || 0 },
    { key: 'season', label: '季节匹配', value: Number((b as Record<string, number>).season) || 0 },
    { key: 'risk', label: '风险可控', value: Number((b as Record<string, number>).risk) || 0 },
    { key: 'support', label: '补给支援', value: Number((b as Record<string, number>).support) || 0 },
  ];
});

/** 当前 hash 查询参数（H5）；非 H5 返回 null */
function readHashParams(): URLSearchParams | null {
  // #ifdef H5
  if (typeof window !== 'undefined') {
    const hash = window.location.hash || '';
    const qIndex = hash.indexOf('?');
    return new URLSearchParams(qIndex >= 0 ? hash.slice(qIndex + 1) : '');
  }
  // #endif
  return null;
}
function paramsKey(modeValue: string, activity: string, routeName: string): string {
  return [modeValue, activity, routeName].join('|');
}
/** 手动切模式时同步 URL 的 mode 并保留 activity/routeName 等其他参数（replaceState，不产生新历史） */
function syncModeToUrl(next: PlanMode): void {
  // #ifdef H5
  if (typeof window === 'undefined') return;
  const hash = window.location.hash || '';
  const qIndex = hash.indexOf('?');
  const path = (qIndex >= 0 ? hash.slice(0, qIndex) : hash).replace(/^#/, '') || '/pages/plan/plan';
  const params = new URLSearchParams(qIndex >= 0 ? hash.slice(qIndex + 1) : '');
  params.set('mode', next);
  const url = `${window.location.pathname}${window.location.search}#${path}?${params.toString()}`;
  try {
    window.history.replaceState(window.history.state, '', url);
  } catch {
    window.location.replace(url);
  }
  // #endif
}
function switchMode(next: PlanMode): void {
  if (mode.value === next) return;
  mode.value = next;
  syncModeToUrl(next);
  lastAppliedKey = paramsKey(next, String(readHashParams()?.get('activity') || ''), String(readHashParams()?.get('routeName') || ''));
}
function gearItemKey(item: GearItem): string {
  return `${activeRole.value || 'opt'}::${item.id}`;
}
function ledgerCategoryOf(category: string): string {
  if (LEDGER_CATS.includes(category)) return category;
  if (category === '背包') return '背负';
  if (category === '安全') return '急救';
  return '其他';
}
async function joinPlanGear(item: GearItem): Promise<void> {
  const key = gearItemKey(item);
  if (gearBusy.value || gearJoined[key]) return;
  gearBusy.value = key + ':join';
  try {
    const mid = item.priceRange && item.priceRange.length >= 2 ? Math.round((item.priceRange[0] + item.priceRange[1]) / 2) : 0;
    await createGear({
      name: item.name, category: ledgerCategoryOf(item.category), purchasePrice: mid,
      notes: `来自手动规划装备清单；${item.why}`.slice(0, 300),
    });
    gearJoined[key] = true;
    showToast('已加入「我的装备」', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '加入失败，请稍后重试', 'error');
  } finally {
    gearBusy.value = '';
  }
}
async function wishPlanGear(item: GearItem): Promise<void> {
  const key = gearItemKey(item);
  if (gearBusy.value || gearWished[key]) return;
  gearBusy.value = key + ':wish';
  try {
    const created = await createGearRecommendation({
      name: item.name, category: ledgerCategoryOf(item.category), priceRange: item.priceRange || [],
      reason: item.why, sourceType: 'builtin', uncertainty: '来自规划装备清单的品类参考，非实时价格；以商家页面为准。',
    });
    await updateGearRecommendationStatus(created.item.id, 'wishlist');
    gearWished[key] = true;
    showToast('已标记想买，可在「装备 → 推荐装备」查看', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '操作失败，请稍后重试', 'error');
  } finally {
    gearBusy.value = '';
  }
}
function goRecommendGear(): void { navigateSafe('/pages/gear/gear?tab=recommended'); }
function goMyRoutes(): void { navigateSafe('/pages/routes/routes?tab=mine'); }
function openMyRoutes(): void { navigateSafe('/pages/routes/routes?tab=mine'); }
function goIndex(): void { navigateSafe('/pages/index/index'); }
/** AI 路线卡「在地球上查看」：跳回首页并按 routeId 触发落地镜头 */
function onLocate(route: AgentRecommendationRoute): void {
  if (!route.routeId) return;
  navigateSafe(withQuery('/pages/index/index', { focusRouteId: route.routeId }));
}

function onDatePick(e: { detail: { value: string } }): void {
  form.date = e.detail.value || '';
}
function toggleOwned(value: string): void {
  const index = form.ownedGear.indexOf(value);
  if (index >= 0) form.ownedGear.splice(index, 1);
  else form.ownedGear.push(value);
}
function currentHours(): number {
  return durations.find((item) => item.key === form.durationKey)?.hours || 4;
}
function buildBrief(): Record<string, unknown> {
  const budget = budgetText.value.trim() === '' ? null : Number(budgetText.value);
  return {
    query: [hintRoute.value, form.activity, `${currentHours()}小时`, form.fitness].filter(Boolean).join(' '),
    activity: form.activity,
    hours: currentHours(),
    fitness: form.fitness,
    date: form.date,
    party: form.party,
    budget: Number.isFinite(budget as number) ? budget : null,
    riskTolerance: form.riskTolerance,
    ownedGear: [...form.ownedGear],
    emergencyContact: form.emergencyContact.trim(),
  };
}
async function generate(): Promise<void> {
  if (loading.value) return;
  error.value = '';
  if (budgetText.value.trim() !== '' && !(Number(budgetText.value) >= 0)) {
    error.value = '预算需为非负数字，或留空';
    return;
  }
  loading.value = true;
  try {
    const data = await createPlan(buildBrief());
    result.value = data;
    activeRole.value = data.options[0]?.roleKey || '';
    saved.value = false;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '生成方案失败，请稍后重试';
  } finally {
    loading.value = false;
  }
}
function backToForm(): void {
  result.value = null;
}
async function saveToMine(): Promise<void> {
  const option = activeOption.value;
  if (!option || saving.value || saved.value) return;
  saving.value = true;
  try {
    await createMyRoute({
      source: 'manual', libraryRouteId: '', title: `${option.route.name}（${option.role}）`,
      activity: option.route.type, summary: option.reasons[0] || option.route.summary,
      distanceKm: option.route.distanceKm, ascentM: option.route.ascentM, durationHours: option.route.durationHours,
      difficulty: option.route.difficulty, score: option.score,
      lat: option.route.center.lat, lon: option.route.center.lon,
      plan: { role: option.role, roleKey: option.roleKey, breakdown: option.breakdown, brief: result.value?.brief, reasons: option.reasons },
    });
    saved.value = true;
    showToast('已保存到「我的路线 · 手动规划」', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '保存失败，请稍后重试', 'error');
  } finally {
    saving.value = false;
  }
}
function openDetail(): void {
  const route = activeOption.value?.route;
  if (!route) return;
  navigateSafe(withQuery('/pages/route/detail', { id: route.id }));
}

let lastAppliedKey = '';
function applyModeFromOptions(options: Record<string, string> | undefined): void {
  const rawMode = options?.mode === 'manual' || options?.mode === 'ai' ? options.mode : '';
  if (rawMode) mode.value = rawMode;
  // 从旧入口（如路线详情「带入规划」）进入且未带 mode 时走手动规划并预填，保持旧链接语义
  if (!rawMode && options?.routeName) mode.value = 'manual';
  if (options?.activity && activities.includes(options.activity)) form.activity = options.activity;
  applyRoutePrefill(options?.routeName || '', options?.activity || '');
  lastAppliedKey = paramsKey(rawMode, options?.activity || '', options?.routeName || '');
}
/** 带入路线时只预填输入框（AI 模式）与提示（手动模式），不自动发送、不覆盖用户正在编辑的草稿 */
function applyRoutePrefill(routeName: string, activity: string): void {
  if (!routeName) return;
  hintRoute.value = routeName;
  if (mode.value === 'ai' && !agentDraft.value.trim()) {
    agentDraft.value = `帮我规划「${routeName}」${activity ? `（${activity}）` : ''}的路线和装备`.slice(0, 500);
  }
}
/** H5 复用页面实例/同页 hash 切换时按 URL 同步参数：仅合法且变化的参数生效，相同参数不重放 */
function applyParamsFromHash(): void {
  const params = readHashParams();
  if (!params) return;
  const rawMode = params.get('mode') || '';
  const activity = params.get('activity') || '';
  const routeName = params.get('routeName') || '';
  if (!rawMode && !activity && !routeName) return;
  if (paramsKey(rawMode, activity, routeName) === lastAppliedKey) return;
  lastAppliedKey = paramsKey(rawMode, activity, routeName);
  if (rawMode === 'ai' || rawMode === 'manual') mode.value = rawMode;
  if (activity && activities.includes(activity)) form.activity = activity;
  applyRoutePrefill(routeName, activity);
}
function onHashChange(): void {
  applyParamsFromHash();
}
onLoad((options: Record<string, string> | undefined) => {
  applyModeFromOptions(options);
});
onShow(() => {
  applyParamsFromHash();
  const text = takePlanningQuery();
  if (text) pendingQuery = text;
  if (pendingQuery) {
    hintRoute.value = pendingQuery;
    mode.value = 'manual';
    pendingQuery = '';
  }
  if (mode.value === 'ai') void refreshRecent();
});
onMounted(async () => {
  // #ifdef H5
  window.addEventListener('hashchange', onHashChange);
  // #endif
  try {
    const meta = await getMeta();
    version.value = meta.version;
    agentInfo.value = (meta.agent as Record<string, unknown>) || {};
  } catch { /* 版本号与 Agent 信息非阻塞 */ }
  void refreshRecent();
});
async function refreshRecent(): Promise<void> {
  try {
    const data = await listMyRoutes({ source: 'ai' });
    recentRoutes.value = (data.items || []).slice(0, 5);
  } catch { /* 忽略侧栏刷新失败 */ }
}
onUnmounted(() => {
  // #ifdef H5
  window.removeEventListener('hashchange', onHashChange);
  // #endif
});
</script>

<style scoped>
/* v0.9：标题、模式行、表单与 AI 面板统一 1080px 居中容器，左边缘一致 */
.plan-wrap { width: 100%; max-width: 1080px; margin: 0 auto; box-sizing: border-box; }
/* 仅桌面去掉 56px 页面底部留白，使 AI 面板高度恰好贴合视口；移动保留 140px 让出底栏 */
@media (min-width: 901px) { :deep(.page-body) { padding-bottom: 12px !important; } }
.plan-mode-row { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 14px; }
.plan-mode-seg { display: inline-grid; grid-template-columns: 1fr 1fr; gap: 6px; background: var(--he-color-surface); border: 2px solid var(--he-color-border); border-radius: 18px; padding: 4px; box-shadow: 2px 2px 0 var(--pop-ink); min-width: 260px; }
.plan-mode-item { min-height: 44px; padding: 0 18px; display: flex; align-items: center; justify-content: center; border-radius: 13px; border: 2px solid transparent; font-size: 14px; font-weight: 700; color: var(--he-color-muted); cursor: pointer; }
.plan-mode-item.on { background: var(--he-color-accent); color: var(--he-color-on-accent); border-color: var(--he-color-border); box-shadow: 1.5px 1.5px 0 var(--pop-ink); }
.plan-mode-hint { font-size: 12px; font-weight: 500; color: var(--he-color-muted); line-height: 1.5; }

.plan-ai { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: 16px; align-items: start; max-width: none; }
.plan-ai-aside { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
.pa-title { font-size: 15px; font-weight: 700; color: var(--he-color-text); display: block; margin-bottom: 6px; }
.pa-desc { font-size: 12.5px; font-weight: 500; color: var(--he-color-muted); display: block; margin-bottom: 4px; }
.pa-line { font-size: 12.5px; font-weight: 500; color: var(--he-color-text); line-height: 1.65; display: block; text-wrap: pretty; }
.pa-note { font-size: 11.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.6; display: block; margin-top: 8px; text-wrap: pretty; }
.pa-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.pa-recent-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-height: 44px; border-top: 1px solid var(--he-line); }
.pa-recent-row:first-of-type { border-top: 0; }
.pa-recent-name { font-size: 12.5px; font-weight: 600; color: var(--he-color-text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; }
.pa-recent-go { font-size: 12px; font-weight: 700; color: var(--he-link); cursor: pointer; flex: none; min-height: 44px; display: inline-flex; align-items: center; padding: 0 4px; }
/* 桌面 AI 面板：按实际可用高度适配视口（顶栏+页头+模式行），首屏完整露出输入行且整页不出现纵向滚动 */
.plan-ai-chat { min-width: 0; height: calc(100dvh - 356px); min-height: 400px; max-height: none; }
.plan-ai-chat.mobile { height: calc(100dvh - 340px); min-height: 300px; max-height: none; }
.plan-ai-chat :deep(.agent-panel) { height: 100%; }

.plan-form-wrap { width: 100%; }
.plan-form-card { display: flex; flex-direction: column; gap: 14px; }
.pf-section { display: flex; flex-direction: column; gap: 6px; }
.pf-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.pf-picker { display: flex; align-items: center; min-height: 42px; }
.pf-seg { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; background: var(--he-color-surface); border: 2px solid var(--he-color-border); border-radius: 16px; padding: 4px; }
.pf-seg-item { min-height: 46px; border-radius: 12px; border: 2px solid transparent; display: flex; flex-direction: column; align-items: center; justify-content: center; cursor: pointer; color: var(--he-color-muted); }
.pf-seg-item.on { background: var(--he-color-accent); color: var(--he-color-on-accent); border-color: var(--he-color-border); box-shadow: 1.5px 1.5px 0 var(--pop-ink); }
.pf-seg-title { font-size: 14px; font-weight: 800; }
.pf-seg-sub { font-size: 11px; font-weight: 700; opacity: 0.8; }
.pf-more-toggle { min-height: 44px; display: flex; align-items: center; font-size: 13px; font-weight: 700; color: var(--he-link); cursor: pointer; }
.pf-more { display: flex; flex-direction: column; gap: 8px; padding: 10px; border-radius: 16px; border: 1px solid var(--he-line); background: var(--he-color-surface); }
.pf-hint { font-size: 12px; color: var(--he-color-muted); font-weight: 500; }
.pf-submit { display: flex; justify-content: flex-end; }

.plan-result { display: flex; flex-direction: column; gap: 14px; }
.pr-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.pr-title { font-size: 18px; font-weight: 800; color: var(--he-color-text); display: block; }
.pr-sub { font-size: 12.5px; font-weight: 500; color: var(--he-color-muted); line-height: 1.6; display: block; margin-top: 2px; max-width: 62ch; }
.pr-options { width: 100%; }
.pr-options-row { display: flex; gap: 10px; padding-bottom: 4px; }
.pr-option {
  flex: 0 0 250px; display: flex; flex-direction: column; gap: 3px; padding: 12px; border-radius: 20px;
  background: var(--he-color-panel); border: 2px solid var(--he-color-border); box-shadow: 3px 3px 0 var(--pop-ink); cursor: pointer; box-sizing: border-box;
}
.pr-option.on { background: var(--he-color-accent); color: var(--he-color-on-accent); }
.pr-option-top { display: flex; align-items: center; justify-content: space-between; }
.pr-role { font-size: 12px; font-weight: 800; padding: 1px 8px; border-radius: 999px; border: 1.5px solid var(--he-color-border); background: var(--he-color-panel); color: var(--he-color-text); }
.pr-score { font-size: 22px; font-weight: 800; font-family: var(--he-font-num); }
.pr-score-unit { font-size: 11px; font-weight: 700; }
.pr-name { font-size: 14px; font-weight: 800; line-height: 1.4; overflow-wrap: anywhere; }
.pr-meta { font-size: 12px; font-weight: 700; opacity: 0.85; }
.pr-reason { font-size: 12px; line-height: 1.55; opacity: 0.9; }

.pr-detail { display: flex; flex-direction: column; gap: 8px; }
.pr-detail-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.pr-detail-title { font-size: 16px; font-weight: 800; color: var(--he-color-text); }
.pr-detail-meta { font-size: 12px; color: var(--he-color-muted); line-height: 1.6; }
.pr-block-title { font-size: 13px; font-weight: 800; color: var(--he-color-text); margin-top: 4px; }
.pr-bars { display: flex; flex-direction: column; gap: 6px; }
.pr-lines { display: flex; flex-direction: column; gap: 3px; }
.pr-line { font-size: 12.5px; color: var(--he-color-text); line-height: 1.65; overflow-wrap: anywhere; }
.pr-line.warn { color: var(--he-color-caution); font-weight: 700; }
.pr-fold { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-height: 46px; padding: 0 12px; border-radius: 14px; border: 2px solid var(--he-color-border); background: var(--he-color-surface); cursor: pointer; margin-top: 4px; }
.pr-fold-title { font-size: 13px; font-weight: 800; color: var(--he-color-text); }
.pr-fold-icon { font-size: 18px; font-weight: 800; color: var(--he-color-text); }
.pr-fold-body { display: flex; flex-direction: column; gap: 6px; padding: 10px 4px 2px; }
.gear-row { display: flex; gap: 8px; align-items: flex-start; }
.gear-check { width: 24px; height: 24px; border-radius: 8px; border: 2px solid var(--he-color-border); background: var(--he-color-panel); display: grid; place-items: center; font-size: 12px; font-weight: 800; color: var(--he-color-text); flex: none; }
.gear-check.owned { background: var(--he-color-accent); color: var(--he-color-on-accent); }
.gear-main { display: flex; flex-direction: column; gap: 2px; min-width: 0; flex: 1; }
.gear-name { font-size: 13px; font-weight: 800; color: var(--he-color-text); line-height: 1.45; }
.gear-sub { font-size: 12px; color: var(--he-color-muted); line-height: 1.55; }
.gear-item-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
.gear-foot-action { display: flex; justify-content: flex-end; }
.pr-actions { display: flex; gap: 10px; flex-wrap: wrap; }
.pr-foot { font-size: 12px; color: var(--he-color-muted); line-height: 1.6; }
.day-row { display: grid; grid-template-columns: 92px 1fr; gap: 4px 10px; padding: 8px 10px; border-radius: 12px; background: var(--he-color-surface); font-size: 12px; }
.day-row.target { outline: 2px solid var(--he-color-caution); }
.day-weather { font-weight: 700; color: var(--he-color-text); }
.day-risk { grid-column: 1 / -1; color: var(--he-color-caution); font-weight: 700; }
@media (max-width: 900px) {
  .plan-ai { display: flex; flex-direction: column; }
  .plan-ai-aside { display: none; }
  .plan-ai-chat { width: 100%; }
  /* 移动端紧凑页头：保留标题+一行说明（省略号），隐藏眉标，压缩上下留白 */
  :deep(.page-header.compact) { margin-bottom: 8px !important; padding: 0 !important; gap: 0 !important; }
  :deep(.page-header.compact .page-header-eyebrow-row) { display: none; }
  :deep(.page-header.compact .page-header-title) { font-size: 22px; }
  :deep(.page-header.compact .page-header-desc) { margin-top: 2px; font-size: 12px !important; line-height: 1.4 !important; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
  .plan-mode-row { margin-bottom: 10px; gap: 6px 10px; }
  .plan-mode-hint { font-size: 11.5px; }
}
@media (max-width: 560px) {
  .pf-grid { grid-template-columns: 1fr; }
  .pf-submit :deep(.app-btn-wrap) { width: 100%; }
  .plan-mode-seg { min-width: 0; width: 100%; }
}
</style>
