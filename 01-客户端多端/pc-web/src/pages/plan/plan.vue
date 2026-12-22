<!-- 规划工作台（pages/plan/plan.vue）
  职责：v4 规划页（I05）——桌面左栏 380px 吸顶需求卡 + Agent 卡，右栏结果区；移动单列堆叠 + 底部操作条。
  交互：输入停止 400ms 调 brief/parse（seq 丢弃旧响应）；followUps 点击追加输入重解析；手动条件优先并在
  摘要标注「手动」；已生成后改条件显示「条件已修改，重新生成以更新方案」；生成单飞；检查单按 roleKey 独立存内存、
  0 网络请求；复制应急卡 500ms 去重；保存行程单飞并置「已保存 · 查看行程」；Agent 对话结果需确认后应用。 -->
<template>
  <PageShell active="plan" :version="version">
    <PageHeader icon="compose" eyebrow="PLAN / 行前决策" title="路线规划" desc="说说想去哪、走多久、和谁一起。匹配后可查看路线、装备和出发检查单。">
      <template #actions>
        <AppButton v-if="planResult.plan" variant="ghost" size="md" icon="down" @click="scrollToResults">查看结果</AppButton>
      </template>
    </PageHeader>

    <view class="plan-layout" :class="{ drafting: !planResult.plan && !loading && !generateError }">
      <!-- 左栏：需求卡 + Agent 卡 -->
      <view class="plan-left">
        <AppCard>
          <SectionTitle icon="compose" title="出行条件" />
          <view class="field">
            <text class="field-label">你的出行想法</text>
            <textarea
              v-model="form.query"
              class="he-textarea"
              maxlength="300"
              aria-label="用一句话描述出行需求"
              placeholder="例如：周末想去嵩山徒步，我是新手，和朋友一起，预算 500"
            />
            <view class="parse-state">
              <text v-if="parsing" class="tiny muted">正在识别条件…</text>
              <text v-else-if="hints.length" class="tiny muted">已识别 {{ hints.length }} 条线索</text>
              <text v-if="form.query.trim().length" class="tiny muted mono">{{ form.query.trim().length }}/300</text>
            </view>
            <text v-if="draft.prefillNotice" class="tiny muted">{{ draft.prefillNotice }}</text>
            <view v-if="hints.length" class="chip-row">
              <AppTag v-for="hint in hints" :key="hint" tone="info" :label="hint" />
            </view>
            <view v-if="followUps.length" class="followups">
              <text class="tiny muted">补一句：</text>
              <view v-for="q in followUps" :key="q.field" class="followup-row">
                <AppChip :label="q.question" @click="appendText('，' + q.question)" />
                <AppChip v-for="opt in q.options" :key="opt" :label="opt" @click="applyFollowUp(q.field, opt)" />
              </view>
            </view>
          </view>

          <view class="field">
            <text class="field-label">运动类型{{ manualMark('activity') }}</text>
            <view class="chip-row">
              <AppChip v-for="item in activities" :key="item" :label="item" :selected="form.activity === item" @change="setManual('activity', item)" />
            </view>
          </view>

          <view class="plan-conditions">
          <view class="field">
            <text class="field-label">可支配时长{{ manualMark('hours') }}</text>
            <view class="chip-row">
              <AppChip v-for="h in [4, 6, 8, 12, 16]" :key="h" :label="`${h}h`" :selected="form.hours === h" @change="setManual('hours', h)" />
            </view>
          </view>

          <view class="field">
            <text class="field-label">体能自评{{ manualMark('fitness') }}</text>
            <view class="chip-row">
              <AppChip v-for="item in fitnessList" :key="item" :label="item" :selected="form.fitness === item" @change="setManual('fitness', item)" />
            </view>
          </view>

          <view class="field">
            <text class="field-label">同行情况{{ manualMark('party') }}</text>
            <view class="chip-row">
              <AppChip v-for="item in partyList" :key="item" :label="item" :selected="form.party === item" @change="setManual('party', item)" />
            </view>
          </view>

          <view class="field">
            <text class="field-label">风险偏好{{ manualMark('riskTolerance') }}</text>
            <view class="chip-row">
              <AppChip v-for="item in riskList" :key="item" :label="item" :selected="form.riskTolerance === item" @change="setManual('riskTolerance', item)" />
            </view>
          </view>

          <view class="field">
            <text class="field-label">装备预算（元，可选）{{ manualMark('budget') }}</text>
            <input v-model="budgetText" class="he-input" type="digit" aria-label="装备预算（元）" placeholder="用于评估装备缺口预算" />
          </view>

          </view>
          <view class="more-toggle" role="button" tabindex="0" :aria-expanded="moreOpen ? 'true' : 'false'" @click="moreOpen = !moreOpen">
            <text class="small">{{ moreOpen ? '收起更多条件' : '日期、已有装备与紧急联系人' }}</text>
          </view>
          <view v-if="moreOpen" class="more-fields">
            <view class="field">
              <text class="field-label">出发日期{{ manualMark('date') }}</text>
              <input v-model="dateInput" class="he-input" maxlength="10" aria-label="出发日期" placeholder="YYYY-MM-DD，用于季节与天气" />
            </view>
            <view class="field">
              <text class="field-label">已有装备（点亮后可复用，减少重复购买）{{ manualMark('ownedGear') }}</text>
              <view class="chip-row">
                <AppChip v-for="item in ownedOptions" :key="item.tag" :label="item.label" :selected="form.ownedGear.includes(item.tag)" @change="toggleOwned(item.tag)" />
              </view>
            </view>
            <view class="field">
              <text class="field-label">紧急联系人（仅随应急卡展示）</text>
              <input v-model="form.emergencyContact" class="he-input" maxlength="100" aria-label="紧急联系人姓名与电话" placeholder="姓名与电话" />
            </view>
          </view>

          <view v-if="manualFields.length" class="manual-summary">
            <text class="tiny muted">手动条件：{{ manualFields.map(labelOfField).join('、') }}（自动解析不会覆盖）</text>
          </view>

          <view v-if="formError" class="field-error">{{ formError }}</view>
          <view class="form-actions" :class="{ initial: !planResult.plan || !selectedOption }">
            <AppButton variant="primary" size="lg" block icon="paperplane" :loading="loading" loading-text="正在生成方案…" @click="generate">生成方案</AppButton>
            <AppButton variant="ghost" size="sm" icon="loop" :disabled="loading" @click="resetAll">重置条件</AppButton>
          </view>
        </AppCard>

        <AppCard>
          <AgentBox :brief="agentBrief" @plan="onAgentPlan" />
        </AppCard>
      </view>

      <!-- 右栏：结果区 -->
      <view v-if="planResult.plan || loading || generateError" class="plan-right">
        <view id="plan-results">
          <view v-if="loading && !planResult.plan" role="status"><text>正在生成路线方案…</text><view class="pending-line" /><AppSkeleton variant="detail" :loading="true" /></view>
          <AppError v-else-if="generateError" :message="generateError" title="生成方案失败" @retry="generate" />
          <view v-else-if="planResult.plan" class="result-flow">
            <view v-if="planResult.stale" class="stale-bar">
              <AppNotice tone="warn" text="条件已修改，重新生成以更新方案。下方结果仍基于旧条件，仅供参考。" />
            </view>
            <AppCard>
              <view class="summary-head">
                <view class="summary-main">
                  <text class="summary-eyebrow">方案摘要</text>
                  <text class="summary-title">{{ planResult.plan.summary.headline }}</text>
                </view>
                <view class="summary-badges">
                  <AppTag :tone="aiTone" :label="aiLabel" />
                  <AppTag v-if="planResult.stale" tone="warn" label="基于旧条件" />
                  <AppTag tone="neutral" :label="planResult.plan.version || version" />
                </view>
              </view>
              <text class="summary-text">{{ planResult.plan.summary.text }}</text>
              <view v-if="planResult.plan.ai?.summary" class="ai-summary">
                <AppNotice tone="info" :text="'AI 摘要（不替代规则校验）：' + planResult.plan.ai.summary" />
              </view>
              <text v-else-if="planResult.plan.ai?.note" class="tiny muted ai-note">{{ planResult.plan.ai.note }}</text>
              <view v-if="planResult.plan.conditions?.length" class="chip-row" style="margin-top: 8px">
                <AppTag v-for="cond in planResult.plan.conditions" :key="cond.key" tone="neutral" :label="`${cond.label}：${cond.value}`" />
              </view>
              <view v-if="planResult.plan.preliminary" class="preliminary">
                <AppNotice tone="warn" text="当前为初步方案：部分条件未填写，置信度会降低。补充以下信息可提升可信度：" />
                <view v-for="q in planResult.plan.followUps" :key="q.field" class="followup-row">
                  <AppChip :label="q.question" @click="appendText('，' + q.question)" />
                  <AppChip v-for="opt in q.options" :key="opt" :label="opt" @click="applyFollowUp(q.field, opt)" />
                </view>
              </view>
              <text v-if="planResult.plan.note" class="tiny muted" style="display: block; margin-top: 6px">{{ planResult.plan.note }}</text>
            </AppCard>

            <template v-if="!planOptions.length">
              <AppEmpty title="暂无可执行方案" desc="当前条件下没有匹配到可执行路线或方案，请调整条件后重新生成。" />
            </template>
            <template v-else>
            <view v-if="showOptionComparison" class="options-section">
              <SectionTitle icon="list" :title="optionsTitle" />
              <view class="options-grid">
                <AppCard
                  v-for="(item, index) in planOptions"
                  :key="item.roleKey + ':' + item.route.id"
                  :selected="index === planResult.selected"
                  :role="item.roleKey"
                  :hoverable="true"
                  clickable
                  padding="sm"
                  class="option-card"
                  @click="planResult.selected = index"
                >
                  <view class="option-top">
                    <AppTag :tone="roleTone(item.roleKey)" :label="item.role" />
                    <view class="option-score-box">
                      <text class="option-score" :class="'tone-' + roleTone(item.roleKey)"><AnimatedNumber :value="item.score" /></text>
                      <text class="tiny muted">匹配分 / 100</text>
                    </view>
                  </view>
                  <text class="option-name">{{ item.route.name }}</text>
                  <text class="tiny muted">{{ item.route.region }} · {{ item.route.type }} · 风险{{ item.route.riskLevel }}</text>
                  <view class="chip-row" style="margin-top: 6px">
                    <AppTag tone="neutral" :label="`${item.route.distanceKm} km`" />
                    <AppTag tone="neutral" :label="`爬升 ${item.route.ascentM} m`" />
                    <AppTag tone="neutral" :label="`约 ${item.route.durationHours} h`" />
                  </view>
                  <view class="breakdown">
                    <view v-for="row in breakdownRows" :key="row.key" class="bar-row">
                      <text class="bar-label">{{ row.label }}</text>
                      <view class="bar-track"><view class="bar-fill" :class="'fill-' + item.roleKey" :style="{ width: Math.round((item.breakdown[row.key] / row.max) * 100) + '%' }" /></view>
                      <text class="bar-val">{{ item.breakdown[row.key] }}/{{ row.max }}</text>
                    </view>
                  </view>
                  <view class="option-reasons">
                    <text v-for="r in item.reasons.slice(0, 2)" :key="r" class="reason-line">· {{ r }}</text>
                  </view>
                  <text v-if="item.cautions.length" class="caution-line">注意：{{ item.cautions[0] }}</text>
                  <text v-if="item.uncertainties.length" class="uncertain-line">不确定：{{ item.uncertainties[0] }}</text>
                  <text class="option-source">来源：{{ item.source.label }} · {{ item.updatedAt }} · 置信度 {{ item.confidence }}</text>
                </AppCard>
              </view>
            </view>

            <AppCard v-if="selectedOption" class="detail-card" :key="selectedOption.route.id">
              <view class="detail-head">
                <SectionTitle icon="map" :title="'方案详情：' + selectedOption.route.name" />
                <AppTag :tone="roleTone(selectedOption.roleKey)" :label="selectedOption.role + ' · ' + selectedOption.score + ' 分'" />
              </view>
              <text class="detail-summary">{{ selectedOption.route.summary }}</text>

              <view class="detail-tabs" role="tablist" aria-label="方案详情内容切换">
                <view v-for="tab in detailTabs" :key="tab.key" class="detail-tab" :class="{ on: detailTab === tab.key }" role="tab" tabindex="0" :aria-selected="detailTab === tab.key ? 'true' : 'false'" @click="detailTab = tab.key">
                  <text>{{ tab.label }}</text>
                </view>
              </view>

              <!-- 装备清单 -->
              <view v-if="detailTab === 'gear'" class="tab-body">
                <view class="chip-row">
                  <AppTag tone="accent" :label="`共 ${selectedOption.gear.summary.total} 项`" />
                  <AppTag tone="warn" :label="`必备缺口 ${selectedOption.gear.summary.missingRequired} 项`" />
                  <AppTag tone="info" :label="`预算 ¥${selectedOption.gear.summary.estimatedCost.low}–${selectedOption.gear.summary.estimatedCost.high}`" />
                </view>
                <view v-for="level in gearLevels" :key="level" class="gear-group">
                  <text class="gear-group-title">{{ level }}</text>
                  <view v-for="item in gearItems(level)" :key="item.id" class="gear-line" :class="{ owned: item.owned }">
                    <view class="gear-line-main">
                      <text class="gear-line-name">{{ item.name }}</text>
                      <AppTag v-if="item.owned" tone="accent" label="已有 ✓" />
                      <AppTag v-else-if="item.priority" tone="warn" :label="'缺口优先级 ' + item.priority" />
                      <AppTag v-if="item.canRent" tone="info" label="可租赁" />
                    </view>
                    <text class="tiny muted">{{ item.why }}{{ item.alt ? ' · 替代：' + item.alt : '' }} · ¥{{ item.priceRange[0] }}–{{ item.priceRange[1] }}</text>
                  </view>
                </view>
                <AppNotice v-if="selectedOption.gear.notes?.length" tone="info" :text="selectedOption.gear.notes.join('；')" />
              </view>

              <!-- 检查单 -->
              <view v-else-if="detailTab === 'checklist'" class="tab-body">
                <view class="check-head">
                  <text class="small">出发前检查单（勾选仅保存在本页内存，不发起网络请求）</text>
                  <view class="check-progress">
                    <ScoreRing :value="checkedCount" :max="selectedOption.checklist.length" :size="42" :stroke-width="4" :text="`${checkedCount}/${selectedOption.checklist.length}`" />
                    <AppButton variant="ghost" size="sm" icon="loop" @click="resetChecks">重置</AppButton>
                  </view>
                </view>
                <view v-for="item in selectedOption.checklist" :key="item.id" class="check-row" :class="{ done: isChecked(item.id) }" role="checkbox" tabindex="0" :aria-checked="isChecked(item.id) ? 'true' : 'false'" :aria-label="item.label" @click="toggleCheck(item.id)">
                  <view class="check-box" :class="{ on: isChecked(item.id) }"><text v-if="isChecked(item.id)">✓</text></view>
                  <view class="check-main">
                    <text class="check-label">{{ item.label }}</text>
                    <text class="tiny muted">{{ item.detail }}</text>
                  </view>
                </view>
              </view>

              <!-- 应急卡 -->
              <view v-else-if="detailTab === 'emergency'" class="tab-body">
                <view class="emergency-card">
                  <text class="emergency-title">应急卡 · {{ selectedOption.emergencyCard.routeName }}</text>
                  <KeyValueRow label="紧急联系人" :value="selectedOption.emergencyCard.contact || '未填写（建议出发前补充）'" mono />
                  <KeyValueRow label="集合与返程" :value="selectedOption.emergencyCard.meetingPoint" />
                  <KeyValueRow label="最近救援" :value="`${selectedOption.emergencyCard.nearestRescue.name} / ${selectedOption.emergencyCard.nearestRescue.phone}`" mono />
                  <KeyValueRow label="撤离线" :value="selectedOption.emergencyCard.exits.join('；')" />
                  <KeyValueRow label="行程摘要" :value="selectedOption.emergencyCard.planSummary" />
                  <text class="emergency-boundary">{{ selectedOption.emergencyCard.boundary }}</text>
                </view>
                <view class="row" style="margin-top: 8px">
                  <AppButton variant="primary" size="md" icon="compose" :loading="copying" loading-text="复制中…" @click="copyCard">复制应急卡</AppButton>
                  <AppButton variant="ghost" size="md" icon="folder-add" :loading="saving" loading-text="保存中…" @click="saveTrip">{{ savedCurrent ? '已保存 · 查看行程' : '保存到行程与复盘' }}</AppButton>
                </view>
              </view>

              <!-- 天气窗口 -->
              <view v-else class="tab-body">
                <template v-if="planResult.plan.weather">
                  <AppNotice v-if="!planResult.plan.weather.available" tone="warn" :text="`天气暂不可用（${planResult.plan.weather.reason || '接口失败'}）：${planResult.plan.weather.uncertainty || '请以当地气象部门预警为准。'}`" />
                  <template v-else>
                    <text class="small muted">来源：{{ planResult.plan.weather.source }} · 获取时间 {{ planResult.plan.weather.fetchedAt }} · 目标路线 {{ planResult.plan.weather.targetRouteName || selectedOption.route.name }}</text>
                    <view class="weather-list">
                      <view v-for="day in (planResult.plan.weather.window || [])" :key="day.date" class="weather-row" :class="{ target: day.date === planResult.plan.weather.targetDate }">
                        <text class="weather-date">{{ day.date.slice(5) }}</text>
                        <text class="weather-desc">{{ day.weather }}</text>
                        <text class="weather-temp">{{ day.tempMinC }}~{{ day.tempMaxC }}℃</text>
                        <text class="weather-rain">{{ day.precipitationMm }}mm</text>
                        <text class="weather-wind">{{ day.windMaxKmh }}km/h</text>
                        <AppTag v-if="day.risks?.length" tone="danger" :label="day.risks[0]" />
                      </view>
                    </view>
                    <AppNotice v-if="planResult.plan.weather.warnings?.length" tone="warn" :text="planResult.plan.weather.warnings.join('；')" />
                    <text class="tiny muted">天气为模型预报，存在不确定性；出发前请复核当地气象部门最新预警。</text>
                  </template>
                </template>
                <AppNotice v-else tone="warn" text="本次方案未返回天气窗口；请重新生成或出发前自行查询当地气象部门预报。" />
              </view>
            </AppCard>
            </template>

            <AppCard v-if="planResult.plan.boundaries?.length" class="boundary-card">
              <SectionTitle icon="info" title="行前边界与数据声明" size="sm" />
              <text v-for="line in planResult.plan.boundaries" :key="line" class="boundary-line">· {{ line }}</text>
            </AppCard>
          </view>
        </view>
      </view>
    </view>

    <!-- 移动端底部操作条 -->
    <view class="plan-mobile-bar">
      <template v-if="planResult.plan && selectedOption">
        <AppButton variant="ghost" size="md" icon="compose" @click="copyCard">复制应急卡</AppButton>
        <AppButton variant="primary" size="md" icon="folder-add" :loading="saving" loading-text="保存中…" @click="saveTrip">{{ savedCurrent ? '已保存 · 查看行程' : '保存行程' }}</AppButton>
      </template>
      <AppButton v-else variant="primary" size="md" block icon="paperplane" :loading="loading" loading-text="生成中…" @click="generate">生成方案</AppButton>
    </view>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, nextTick, onUnmounted, ref, watch } from 'vue';
import AnimatedNumber from '@/components/ui/AnimatedNumber.vue';
import { motionOff } from '@/services/motion';
import { takePlanningQuery } from '@/services/nav';
import { onLoad, onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import SectionTitle from '@/components/ui/SectionTitle.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppNotice from '@/components/ui/AppNotice.vue';
import AppSkeleton from '@/components/ui/AppSkeleton.vue';
import AppError from '@/components/ui/AppError.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import ScoreRing from '@/components/ui/ScoreRing.vue';
import KeyValueRow from '@/components/ui/KeyValueRow.vue';
import AgentBox from '@/components/AgentBox.vue';
import { createPlan, createTrip, getMeta, parseBrief } from '@/api';
import { showConfirm, showToast } from '@/components/ui/feedback';
import { navigateSafe } from '@/services/nav';
import { planOptionsTitle, shouldShowOptionComparison } from '@/services/plan-copy';
import { markDirty } from '@/store/dirty';
import { resetPlanResult, uiState } from '@/store/ui-state';
import type { ChecklistItem, GearItem, PlanOption, PlanResponse } from '@/types';

const version = ref('v0.0.3');
const draft = uiState.planDraft;
const form = draft.form;
const planResult = uiState.planResult;
const moreOpen = ref(false);
const detailTab = ref<'gear' | 'checklist' | 'emergency' | 'weather'>('gear');
const parsing = ref(false);
const loading = ref(false);
const saving = ref(false);
const copying = ref(false);
const generateError = ref('');
const formError = ref('');
const hints = ref<string[]>(draft.hints || []);
const followUps = ref<PlanResponse['followUps']>(draft.followUps || []);
let parseSeq = 0;
let parseTimer: ReturnType<typeof setTimeout> | undefined;
let lastCopyAt = 0;
let generating = false;

const activities = ['不限', '徒步登山', '越野跑', '骑行', '滑雪', '自驾', '攀岩', '水上'];
const fitnessList = ['新手', '进阶', '挑战'];
const partyList = ['独行', '朋友', '家庭', '团队'];
const riskList = ['保守', '均衡', '进取'];
const ownedOptions = [
  { tag: '鞋靴', label: '鞋靴' }, { tag: '背包', label: '背包' }, { tag: '防雨', label: '防雨层' },
  { tag: '照明', label: '头灯' }, { tag: '急救', label: '急救包' }, { tag: '导航', label: '离线地图' },
  { tag: '保暖', label: '保暖层' }, { tag: '饮水', label: '水具' }, { tag: '露营', label: '露营装备' },
  { tag: '骑行头盔', label: '骑行头盔' }, { tag: '雪具', label: '雪具' }, { tag: '雪镜', label: '雪镜' },
  { tag: '绳索', label: '攀岩装备' }, { tag: '防晒', label: '防晒' }, { tag: '修车', label: '修车工具' },
  { tag: '车载', label: '车载应急' }, { tag: '通信', label: '通信冗余' }, { tag: '水上', label: '水上浮具' },
];
const breakdownRows: { key: keyof PlanOption['breakdown']; label: string; max: number }[] = [
  { key: 'fitness', label: '体能', max: 25 }, { key: 'time', label: '时间', max: 25 },
  { key: 'season', label: '季节', max: 15 }, { key: 'risk', label: '风险', max: 20 }, { key: 'support', label: '补给', max: 15 },
];
const detailTabs = [
  { key: 'gear', label: '装备清单' }, { key: 'checklist', label: '检查单' },
  { key: 'emergency', label: '应急卡' }, { key: 'weather', label: '天气窗口' },
] as const;
const gearLevels = ['必备', '建议', '可选'] as const;

const manualFields = computed<string[]>(() => draft.manualFields || []);
const budgetText = computed({
  get: () => (form.budget === null || form.budget === undefined ? '' : String(form.budget)),
  set: (value: string) => { setManual('budget', value === '' ? null : Number(value) || null); },
});
const dateInput = computed({
  get: () => form.date || '',
  set: (value: string) => { setManual('date', value); },
});
const planOptions = computed<PlanOption[]>(() => planResult.plan?.options || []);
const optionsTitle = computed(() => planOptionsTitle(planOptions.value.length));
const showOptionComparison = computed(() => shouldShowOptionComparison(planOptions.value.length));
const selectedOption = computed<PlanOption | null>(() => planOptions.value[planResult.selected] || null);
const savedKey = computed(() => (selectedOption.value ? `${selectedOption.value.route.id}:${selectedOption.value.roleKey}` : ''));
const savedCurrent = computed(() => Boolean(savedKey.value && planResult.savedTripIds.includes(savedKey.value)));
const checkedCount = computed(() => {
  const option = selectedOption.value;
  if (!option) return 0;
  return option.checklist.filter((item) => planResult.checked[`${option.roleKey}:${item.id}`]).length;
});
const agentBrief = computed<Record<string, unknown>>(() => ({
  query: form.query,
  activity: form.activity,
  hours: form.hours,
  fitness: form.fitness,
  date: form.date,
  party: form.party,
  budget: form.budget,
  riskTolerance: form.riskTolerance,
  ownedGear: [...form.ownedGear],
  emergencyContact: form.emergencyContact,
}));
const aiTone = computed<'accent' | 'info' | 'neutral' | 'warn'>(() => {
  const mode = planResult.plan?.ai?.mode || '';
  if (!planResult.plan?.ai?.enabled) return 'warn';
  if (mode === 'custom-openai-sdk') return 'info';
  if (mode === 'dsh-sdk') return 'accent';
  return 'neutral';
});
const aiLabel = computed(() => {
  const ai = planResult.plan?.ai;
  if (!ai?.enabled) return '规则引擎';
  const map: Record<string, string> = {
    'dsh-sdk': 'DSH · ' + (ai.model || 'deepseek-flash'),
    'custom-openai-sdk': '我的模型 · ' + (ai.model || ''),
    'dashscope-sdk': '通义千问',
    'openai-sdk': 'OpenAI 兼容',
  };
  return map[ai.mode] || '规则引擎';
});

function roleTone(roleKey: string): 'accent' | 'caution' | 'info' {
  return roleKey === 'challenge' ? 'caution' : roleKey === 'bailout' ? 'info' : 'accent';
}
function labelOfField(field: string): string {
  const map: Record<string, string> = {
    activity: '运动类型', hours: '时长', fitness: '体能', party: '同行', riskTolerance: '风险偏好',
    budget: '预算', date: '日期', ownedGear: '已有装备', query: '描述',
  };
  return map[field] || field;
}
function manualMark(field: string): string {
  return manualFields.value.includes(field) ? ' · 手动' : '';
}
function persistDraft(): void {
  draft.hints = hints.value;
  draft.followUps = followUps.value;
}
function markStale(): void {
  if (planResult.plan) planResult.stale = true;
}
function touch(): void {
  draft.touched = true;
}
function setManual(field: string, value: string | number | null): void {
  if (field === 'hours' || field === 'budget') {
    (form as unknown as Record<string, unknown>)[field] = value === '' ? null : Number(value);
  } else {
    (form as unknown as Record<string, unknown>)[field] = value;
  }
  if (!draft.manualFields.includes(field)) draft.manualFields.push(field);
  touch();
  markStale();
}
function toggleOwned(tag: string): void {
  const index = form.ownedGear.indexOf(tag);
  if (index >= 0) form.ownedGear.splice(index, 1);
  else form.ownedGear.push(tag);
  if (!draft.manualFields.includes('ownedGear')) draft.manualFields.push('ownedGear');
  touch();
  markStale();
}
function appendText(text: string): void {
  const next = `${form.query || ''}${text}`.slice(0, 300);
  form.query = next;
  touch();
  markStale();
}
function applyFollowUp(field: string, value: string): void {
  if (field === 'activity' || field === 'fitness' || field === 'party' || field === 'date') setManual(field, value);
  else if (field === 'hours') setManual('hours', Number(value) || null);
  else appendText('，' + value);
  void parseQueryNow();
}

async function parseQueryNow(): Promise<void> {
  const text = form.query.trim();
  const my = ++parseSeq;
  if (!text) {
    hints.value = [];
    followUps.value = [];
    persistDraft();
    parsing.value = false;
    return;
  }
  parsing.value = true;
  try {
    const result = await parseBrief(text);
    if (my !== parseSeq || form.query.trim() !== text) return;
    hints.value = result.hints || [];
    followUps.value = result.followUps || [];
    persistDraft();
    const brief = result.brief;
    if (!draft.manualFields.includes('activity') && brief.activity && brief.activity !== '不限') form.activity = brief.activity;
    if (!draft.manualFields.includes('hours') && brief.hours !== null && brief.hours !== undefined) form.hours = brief.hours;
    if (!draft.manualFields.includes('fitness') && brief.fitness) form.fitness = brief.fitness;
    if (!draft.manualFields.includes('date') && brief.date) form.date = brief.date;
    if (!draft.manualFields.includes('party') && brief.party) form.party = brief.party;
    if (!draft.manualFields.includes('budget') && brief.budget !== null && brief.budget !== undefined) form.budget = brief.budget;
  } catch (err) {
    if (my === parseSeq) {
      // 解析失败保留旧标签与手动条件，不清空输入
      const message = err instanceof Error ? err.message : '自然语言识别失败';
      if (!hints.value.length) hints.value = [message];
    }
  } finally {
    if (my === parseSeq) parsing.value = false;
  }
}

watch(() => form.query, () => {
  touch();
  markStale();
  if (parseTimer) clearTimeout(parseTimer);
  if (!form.query.trim()) {
    parseSeq++;
    parsing.value = false;
    hints.value = [];
    followUps.value = [];
    persistDraft();
    return;
  }
  parseTimer = setTimeout(() => { void parseQueryNow(); }, 400);
});

function buildBriefPayload(): Record<string, unknown> {
  return {
    query: form.query.trim(),
    activity: form.activity || '不限',
    hours: form.hours,
    fitness: form.fitness,
    date: form.date,
    party: form.party,
    budget: form.budget,
    riskTolerance: form.riskTolerance,
    ownedGear: [...form.ownedGear],
    emergencyContact: form.emergencyContact,
  };
}

function applyPlan(result: PlanResponse): void {
  const normalized: PlanResponse = {
    ...result,
    version: result.version || version.value,
    ai: result.ai || { mode: 'rule-agent', enabled: false, note: '来自 Agent 规则工具编排。' },
  };
  resetPlanResult(normalized);
  planResult.savedTripIds = planResult.savedTripIds || [];
  generateError.value = '';
  detailTab.value = 'gear';
  void nextTick(() => scrollToResults());
}

function scrollToResults(): void {
  // #ifdef H5
  try {
    document.getElementById('plan-results')?.scrollIntoView({ behavior: motionOff() ? 'auto' : 'smooth', block: 'start' });
    return;
  } catch { /* 降级 pageScrollTo */ }
  // #endif
  uni.pageScrollTo({ selector: '#plan-results', duration: 200 } as never);
}

async function generate(): Promise<void> {
  if (generating || loading.value) return;
  const query = form.query.trim();
  if (!query && !form.activity && form.hours === null && !form.fitness && !form.party) {
    formError.value = '请至少填写一句描述或选择运动类型/时长/体能/同行条件';
    return;
  }
  formError.value = '';
  if (parseTimer) clearTimeout(parseTimer);
  generating = true;
  loading.value = true;
  generateError.value = '';
  try {
    const result = await createPlan(buildBriefPayload());
    applyPlan(result);
  } catch (err) {
    generateError.value = err instanceof Error ? err.message : '生成方案失败，请稍后重试';
  } finally {
    loading.value = false;
    generating = false;
  }
}

function resetAll(): void {
  if (parseTimer) clearTimeout(parseTimer);
  parseSeq++;
  Object.assign(form, {
    query: '', parsedHints: [], activity: '', hours: null, fitness: '', date: '',
    party: '', budget: null, riskTolerance: '均衡', ownedGear: [], emergencyContact: '', placeHints: [],
  });
  draft.manualFields = [];
  draft.hints = [];
  draft.followUps = [];
  draft.prefillNotice = '';
  draft.touched = false;
  hints.value = [];
  followUps.value = [];
  planResult.plan = null;
  planResult.stale = false;
  planResult.checked = {};
  generateError.value = '';
  formError.value = '';
  parsing.value = false;
}

function onAgentPlan(plan: PlanResponse): void {
  applyPlan(plan);
}

function gearItems(level: string): GearItem[] {
  return selectedOption.value?.gear.items.filter((item) => item.necessity === level) || [];
}
function isChecked(id: string): boolean {
  const option = selectedOption.value;
  if (!option) return false;
  return Boolean(planResult.checked[`${option.roleKey}:${id}`]);
}
function toggleCheck(id: string): void {
  const option = selectedOption.value;
  if (!option) return;
  const key = `${option.roleKey}:${id}`;
  planResult.checked[key] = !planResult.checked[key];
}
function resetChecks(): void {
  const option = selectedOption.value;
  if (!option) return;
  option.checklist.forEach((item: ChecklistItem) => { delete planResult.checked[`${option.roleKey}:${item.id}`]; });
}

async function copyCard(): Promise<void> {
  const option = selectedOption.value;
  if (!option) return;
  const now = Date.now();
  if (copying.value || now - lastCopyAt < 500) return;
  lastCopyAt = now;
  const card = option.emergencyCard;
  // 复制文本包含：紧急联系人 / 集合返程 / 最近救援 / 撤离线 / 边界声明
  const text = [
    `【山野智途应急卡】${card.routeName}（${card.region}）`,
    `行程：${card.planSummary}`,
    `紧急联系人：${card.contact || '未填写'}`,
    `集合与返程：${card.meetingPoint}`,
    `最近救援：${card.nearestRescue.name} / ${card.nearestRescue.phone}`,
    `撤离线：${card.exits.join('；')}`,
    `边界声明：${card.boundary}`,
  ].join('\n');
  copying.value = true;
  uni.setClipboardData({
    data: text,
    success: () => showToast('应急卡已复制', 'success'),
    fail: () => showToast('复制失败，请长按手动选择', 'error'),
    complete: () => { copying.value = false; },
  });
}

async function saveTrip(): Promise<void> {
  const option = selectedOption.value;
  if (!option) return;
  if (savedCurrent.value) { navigateSafe('/pages/trips/trips'); return; }
  if (saving.value) return;
  saving.value = true;
  try {
    const date = form.date || '';
    const md = /^\d{4}-\d{2}-\d{2}$/.test(date) ? date.slice(5) : '日期待定';
    await createTrip({
      title: `${option.route.name} · ${md}`,
      routeId: option.route.id,
      routeName: option.route.name,
      date,
      role: option.role,
      plan: {
        distanceKm: option.route.distanceKm,
        ascentM: option.route.ascentM,
        durationHours: option.route.durationHours,
        difficulty: option.route.difficulty,
      },
      gearUsed: [...form.ownedGear],
      status: 'planned',
    });
    if (!planResult.savedTripIds.includes(savedKey.value)) planResult.savedTripIds.push(savedKey.value);
    markDirty('trips');
    showToast('已保存到行程与复盘', 'success');
  } catch (err) {
    showToast(err instanceof Error ? err.message : '保存行程失败', 'error');
  } finally {
    saving.value = false;
  }
}

/** 兼容 H5/小程序 query 解码差异与旧版二次编码链接：最多安全解码两次 */
function decodeQueryValue(raw: unknown): string {
  let value = String(raw || '');
  for (let i = 0; i < 2 && /%[0-9a-fA-F]{2}/.test(value); i++) {
    try {
      const decoded = decodeURIComponent(value);
      if (decoded === value) break;
      value = decoded;
    } catch {
      break;
    }
  }
  return value;
}

/** 上次已应用的路线预填签名：同一路线重复显示不覆盖用户已改内容，不同路线显式跳转则重新带入 */
let lastPrefillKey = '';

/** 应用路线详情/首页带入的预填参数（query 已按 URL 编码规则解码一次） */
function applyRoutePrefill(query: Record<string, unknown> | undefined): void {
  const rawName = query?.routeName;
  if (!rawName) {
    // 首页一句话输入直达规划：q 作为纯文本需求带入（不做路线预填，不触发解析前覆盖）
    const rawText = query?.q;
    if (!rawText) return;
    const text = decodeQueryValue(rawText);
    const textKey = 'q:' + text;
    if (!text || textKey === lastPrefillKey) return;
    lastPrefillKey = textKey;
    form.query = text;
    draft.prefillNotice = '已带入首页一句话需求，可继续补充条件';
    draft.touched = true;
    formError.value = '';
    if (parseTimer) clearTimeout(parseTimer);
    void parseQueryNow();
    return;
  }
  const name = decodeQueryValue(rawName);
  const region = decodeQueryValue(query?.region);
  const activity = decodeQueryValue(query?.activity);
  const key = `${name}|${activity}|${region}`;
  // 同一路线再次显示（例如从其它页返回）保留用户在规划页的编辑，不重复覆盖
  if (key === lastPrefillKey) return;
  lastPrefillKey = key;
  form.query = `${region ? region + ' ' : ''}${name}，${form.fitness || '进阶'}，${form.party || '朋友'}同行`;
  if (activity && activities.includes(activity)) form.activity = activity;
  draft.prefillNotice = `已从路线带入：${name}`;
  draft.touched = true;
  formError.value = '';
  // query 变化会由 watch 触发 400ms 解析；立即解析避免等待
  if (parseTimer) clearTimeout(parseTimer);
  void parseQueryNow();
}

// #ifdef H5
/** H5 从当前 hash 读取 query（页面实例被复用、onLoad 不再触发时由 onShow 兜底同步预填） */
function readHashQuery(): Record<string, string> {
  const result: Record<string, string> = {};
  const hash = window.location.hash || '';
  const queryIndex = hash.indexOf('?');
  if (queryIndex < 0) return result;
  hash.slice(queryIndex + 1).split('&').forEach((pair) => {
    if (!pair) return;
    const eq = pair.indexOf('=');
    const rawKey = eq >= 0 ? pair.slice(0, eq) : pair;
    const rawValue = eq >= 0 ? pair.slice(eq + 1) : '';
    try {
      result[decodeURIComponent(rawKey)] = rawValue;
    } catch {
      result[rawKey] = rawValue;
    }
  });
  return result;
}
// #endif

// 只有主动提交才生成。解析期间若用户修改条件或手动生成，放弃自动提交。
async function submitHomeQuery(text: string) {
  resetAll();
  form.query = text;
  await nextTick();
  if (parseTimer) clearTimeout(parseTimer);
  const request = parseQueryNow();
  const seq = parseSeq;
  await request;
  if (seq === parseSeq && form.query === text && !draft.manualFields.length && !planResult.plan && !generateError.value) {
    await generate();
  }
}

onLoad(async (query) => {
  const submitted = takePlanningQuery();
  if (submitted) void submitHomeQuery(submitted);
  else applyRoutePrefill(query);
  try {
    const meta = await getMeta();
    version.value = meta.version;
  } catch { /* 保留默认版本 */ }
  if (!planResult.savedTripIds) planResult.savedTripIds = [];
});

// #ifdef H5
onShow(() => {
  // 同源 hash 跳转进入规划页时，若页面实例被复用不会再次 onLoad，这里按当前 hash 补一次预填
  applyRoutePrefill(readHashQuery());
});
// #endif

onUnmounted(() => {
  parseSeq++;
  if (parseTimer) clearTimeout(parseTimer);
});
</script>

<style scoped>
.plan-layout { display: grid; grid-template-columns: 380px minmax(0, 1fr); gap: 24px; align-items: start; }
.plan-left { display: flex; flex-direction: column; gap: 12px; position: sticky; top: 88px; min-width: 0; }
.plan-right { min-width: 0; }
.plan-left > :deep(.app-card + .app-card) { margin-top: 0; }
.field { display: flex; flex-direction: column; gap: 5px; margin-top: 10px; min-width: 0; }
.field-label { font-size: var(--he-fs-12); color: var(--he-color-muted); line-height: 1.5; }
.he-input, .he-textarea { box-sizing: border-box; max-width: 100%; }
.chip-row { display: flex; flex-wrap: wrap; gap: 6px; }
.parse-state { display: flex; justify-content: space-between; align-items: center; gap: 8px; min-height: 16px; }
.followups { display: flex; flex-direction: column; gap: 5px; margin-top: 4px; }
.followup-row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-top: 5px; }
.more-toggle { min-height: 40px; display: flex; align-items: center; margin-top: 6px; color: var(--he-color-info); }
.more-fields { display: flex; flex-direction: column; gap: 2px; }
.manual-summary { margin-top: 8px; }
.form-actions { display: flex; flex-direction: column; gap: 8px; margin-top: 12px; align-items: center; }
.field-error { font-size: var(--he-fs-12); color: var(--he-color-danger); margin-top: 6px; }
.result-flow { display: flex; flex-direction: column; gap: 16px; min-width: 0; }
.summary-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; flex-wrap: wrap; }
.summary-main { display: flex; flex-direction: column; gap: 3px; min-width: 0; }
.summary-eyebrow { font-size: var(--he-fs-11); letter-spacing: var(--he-tracking-eyebrow); text-transform: uppercase; color: var(--he-color-muted); }
.summary-title { font-size: var(--he-fs-18); font-weight: 700; line-height: var(--he-leading-title); color: var(--he-color-text); }
.summary-badges { display: flex; flex-wrap: wrap; gap: 6px; justify-content: flex-end; }
.summary-text { display: block; font-size: var(--he-fs-13); line-height: var(--he-leading-zh); color: var(--he-color-body-soft); margin-top: 8px; }
.ai-summary { margin-top: 8px; }
.ai-note { display: block; margin-top: 6px; }
.preliminary { margin-top: 10px; display: flex; flex-direction: column; gap: 2px; }
.options-section { display: flex; flex-direction: column; }
.options-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; align-items: stretch; }
.option-card { min-width: 0; cursor: pointer; }
.option-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 6px; }
.option-score-box { display: flex; flex-direction: column; align-items: flex-end; }
.option-score { font-family: var(--he-font-mono); font-variant-numeric: tabular-nums; font-size: var(--he-fs-32); font-weight: 800; line-height: var(--he-leading-num); color: var(--he-color-text); }
.option-score.tone-accent { color: var(--he-color-accent); }
.option-score.tone-caution { color: var(--he-color-caution); }
.option-score.tone-info { color: var(--he-color-info); }
.option-name { display: block; font-size: var(--he-fs-16); font-weight: 700; line-height: var(--he-leading-title); color: var(--he-color-text); margin-top: 6px; }
.breakdown { display: flex; flex-direction: column; gap: 4px; margin-top: 8px; }
.bar-row { display: flex; align-items: center; gap: 6px; }
.bar-label { width: 26px; font-size: var(--he-fs-11); color: var(--he-color-muted); flex: none; }
.bar-track { flex: 1; height: 6px; border-radius: 999px; background: rgba(255, 255, 255, 0.08); overflow: hidden; }
.bar-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #7fd13f, #b8f36b); }
.bar-fill.fill-challenge { background: linear-gradient(90deg, #d9852c, #ff9a62); }
.bar-fill.fill-bailout { background: linear-gradient(90deg, #3b8fd4, #65c7ff); }
.bar-val { width: 44px; text-align: right; font-family: var(--he-font-mono); font-size: var(--he-fs-11); color: var(--he-color-muted); flex: none; }
.option-reasons { display: flex; flex-direction: column; gap: 2px; margin-top: 8px; }
.reason-line { font-size: var(--he-fs-12); line-height: 1.55; color: var(--he-color-body-soft); }
.caution-line { display: block; font-size: var(--he-fs-12); line-height: 1.55; color: var(--he-color-warning); margin-top: 6px; }
.uncertain-line { display: block; font-size: var(--he-fs-11); line-height: 1.5; color: var(--he-color-warning); margin-top: 4px; }
.option-source { display: block; font-size: var(--he-fs-11); line-height: 1.5; color: var(--he-color-muted); margin-top: 8px; }
.detail-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
.detail-summary { display: block; font-size: var(--he-fs-13); line-height: var(--he-leading-zh); color: var(--he-color-body-soft); }
.detail-tabs { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 12px; border-bottom: 1px solid var(--he-color-border); padding-bottom: 8px; }
.detail-tab { min-height: 36px; padding: 6px 12px; display: flex; align-items: center; border-radius: 10px; font-size: var(--he-fs-13); color: var(--he-color-muted); border: 1px solid transparent; }
.detail-tab.on { color: var(--he-color-accent); border-color: rgba(var(--he-color-accent-rgb), 0.36); background: rgba(var(--he-color-accent-rgb), 0.08); font-weight: 700; }
.tab-body { display: flex; flex-direction: column; gap: 8px; margin-top: 10px; min-width: 0; }
.gear-group { display: flex; flex-direction: column; gap: 4px; }
.gear-group-title { font-size: var(--he-fs-12); font-weight: 700; color: var(--he-color-muted); }
.gear-line { padding: 8px 10px; border-radius: 12px; border: 1px solid rgba(255, 255, 255, 0.05); background: rgba(255, 255, 255, 0.02); display: flex; flex-direction: column; gap: 3px; }
.gear-line.owned { border-color: rgba(var(--he-color-accent-rgb), 0.22); }
.gear-line-main { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.gear-line-name { font-size: var(--he-fs-13); font-weight: 600; color: var(--he-color-text); }
.check-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
.check-progress { display: flex; align-items: center; gap: 8px; }
.check-row { display: flex; align-items: flex-start; gap: 10px; padding: 9px 10px; border-radius: 12px; border: 1px solid rgba(255, 255, 255, 0.06); background: rgba(255, 255, 255, 0.02); min-height: 44px; box-sizing: border-box; }
.check-row.done { border-color: rgba(var(--he-color-accent-rgb), 0.25); background: rgba(var(--he-color-accent-rgb), 0.05); }
.check-box { width: 20px; height: 20px; flex: none; border-radius: 6px; border: 1px solid var(--he-color-border); display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 800; color: var(--he-color-on-accent); }
.check-box.on { background: var(--he-color-accent); border-color: var(--he-color-accent); }
.check-main { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.check-label { font-size: var(--he-fs-13); color: var(--he-color-text); }
.emergency-card { display: flex; flex-direction: column; gap: 3px; border: 1px solid rgba(var(--he-color-warning-rgb), 0.42); background: linear-gradient(160deg, rgba(var(--he-color-warning-rgb), 0.08), rgba(var(--he-color-warning-rgb), 0.02)); border-radius: 16px; padding: 14px; }
.emergency-title { font-size: var(--he-fs-16); font-weight: 700; color: var(--he-color-text); margin-bottom: 4px; }
.emergency-boundary { font-size: var(--he-fs-11); line-height: 1.55; color: var(--he-color-warning); margin-top: 6px; }
.row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.weather-list { display: flex; flex-direction: column; gap: 6px; }
.weather-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; min-height: 44px; padding: 6px 10px; border-radius: 12px; border: 1px solid rgba(255, 255, 255, 0.06); background: rgba(255, 255, 255, 0.02); font-size: var(--he-fs-12); }
.weather-row.target { border-color: rgba(var(--he-color-accent-rgb), 0.45); background: rgba(var(--he-color-accent-rgb), 0.05); }
.weather-date { font-family: var(--he-font-mono); color: var(--he-color-muted); width: 44px; flex: none; }
.weather-desc { min-width: 60px; color: var(--he-color-text); font-weight: 600; }
.weather-temp, .weather-rain, .weather-wind { font-family: var(--he-font-mono); color: var(--he-color-body-soft); }
.boundary-line { display: block; font-size: var(--he-fs-12); line-height: 1.6; color: var(--he-color-muted); }
.plan-mobile-bar { display: none; }
.plan-layout.drafting { display: block; }
.drafting .plan-left { position: static; }
@media (min-width: 960px) {
  .drafting .plan-left { display: grid; grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); gap: 24px; align-items: start; }
}
@media (max-width: 959px) {
  .form-actions.initial :deep(.vb-primary) { display: none !important; }
}

@media (max-width: 1199px) and (min-width: 960px) {
  .plan-layout { grid-template-columns: 340px minmax(0, 1fr); gap: 16px; }
  .options-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 959px) {
  .plan-layout { grid-template-columns: minmax(0, 1fr); gap: 16px; }
  .plan-left { position: static; }
  .options-grid { grid-template-columns: minmax(0, 1fr); }
  .plan-mobile-bar { display: flex; align-items: center; gap: 8px; position: fixed; left: 0; right: 0; bottom: 0; z-index: 50; padding: 8px 12px calc(8px + env(safe-area-inset-bottom)); background: rgba(5, 12, 18, 0.94); border-top: 1px solid var(--he-color-border); backdrop-filter: blur(16px); }
  #plan-results { padding-bottom: 78px; }
}
.pending-line { height:4px; border-radius:4px; overflow:hidden; margin:12px 0; background:#DEDFCF; }
.pending-line::before { content:""; display:block; background:#27764C; width:35%; height:100%; animation:trail-pending 1.2s ease-in-out infinite; }
@media(min-width:640px) {
  .drafting .plan-conditions { display:grid; grid-template-columns:1fr 1fr; gap:4px 20px; }
  .drafting .plan-conditions .field { min-width:0; margin:8px 0; }
}
.drafting .plan-left > :deep(.app-card:last-child) { border-top:4px solid #77AA4A !important; }
.option-card.selected { outline:2px solid #287746; outline-offset:2px; }
.detail-card { animation:trail-in .28s var(--pop-enter); }
#plan-results { scroll-margin-top:16px; }
.more-toggle { color:#155C3C; }
.followup-row { flex-wrap:wrap; }
</style>
