<!-- 规划工作台（pages/plan/plan.vue）
  职责：完成“追问式需求建模 → 三套可解释路线方案 → 装备清单/检查单/应急卡/天气窗口 → 保存行程”主流程；
  集成 Agent 对话（可把 Agent 规划结果直接载入对比）；所有结论展示依据、不确定项与数据来源。 -->
<template>
  <view class="app-page">
    <view class="star-layer"></view>
    <view class="page-body">
      <AppNav active="plan" :version="version" />

      <view class="hero">
        <view class="hero-title">把体能、时间、天气与同行者，变成可解释的路线与装备方案</view>
        <view class="hero-desc">
          先用一句话或几个条件描述这次出行，系统会给出「稳妥 / 挑战 / 保底撤退」三套路线、对应装备缺口、出发检查单与应急卡，并标明每条结论的依据与不确定项。
        </view>
        <view class="chip-row" style="margin-top: 10px">
          <text class="he-chip accent">规则引擎可解释</text>
          <text class="he-chip">三套方案对比</text>
          <text class="he-chip">装备缺口与预算</text>
          <text class="he-chip warn">行前参考 · 非导航/非医疗</text>
        </view>
      </view>

      <view class="he-card">
        <view class="section-title">第一步 · 问清楚这次出行</view>
        <view class="field">
          <text class="field-label">用一句话描述（可选，自动识别条件）</text>
          <textarea
            v-model="form.query"
            class="he-textarea"
            maxlength="300"
            placeholder="例如：周末想去嵩山徒步，我是新手，和朋友一起，预算 500"
          />
          <view class="row" style="margin-top: 6px">
            <button class="he-btn ghost small" :disabled="parsing || !form.query.trim()" @click="parseQuery">{{ parsing ? '识别中…' : '识别条件' }}</button>
            <text v-for="hint in hints" :key="hint" class="he-chip info">{{ hint }}</text>
          </view>
        </view>

        <view class="field">
          <text class="field-label">运动类型</text>
          <view class="chip-row">
            <view v-for="item in activities" :key="item" class="option-chip" :class="{ on: form.activity === item }" @click="form.activity = item">
              <text>{{ item }}</text>
            </view>
          </view>
        </view>

        <view class="metric-grid two" style="margin-top: 10px">
          <view class="field" style="margin-top: 0">
            <text class="field-label">可支配时长（小时）</text>
            <input v-model="form.hours" class="he-input" type="digit" placeholder="如 8" />
          </view>
          <view class="field" style="margin-top: 0">
            <text class="field-label">出发日期（YYYY-MM-DD，用于季节与天气）</text>
            <input v-model="form.date" class="he-input" maxlength="10" placeholder="如 2026-12-31" />
          </view>
        </view>

        <view class="field">
          <text class="field-label">体能自评</text>
          <view class="chip-row">
            <view v-for="item in fitnessList" :key="item" class="option-chip" :class="{ on: form.fitness === item }" @click="form.fitness = item">
              <text>{{ item }}</text>
            </view>
          </view>
        </view>

        <view class="field">
          <text class="field-label">同行情况</text>
          <view class="chip-row">
            <view v-for="item in partyList" :key="item" class="option-chip" :class="{ on: form.party === item }" @click="form.party = item">
              <text>{{ item }}</text>
            </view>
          </view>
        </view>

        <view class="field">
          <text class="field-label">风险偏好</text>
          <view class="chip-row">
            <view v-for="item in riskList" :key="item" class="option-chip" :class="{ on: form.riskTolerance === item }" @click="form.riskTolerance = item">
              <text>{{ item }}</text>
            </view>
          </view>
        </view>

        <view class="metric-grid two" style="margin-top: 10px">
          <view class="field" style="margin-top: 0">
            <text class="field-label">装备预算（元，可选）</text>
            <input v-model="form.budget" class="he-input" type="digit" placeholder="用于评估装备缺口预算" />
          </view>
          <view class="field" style="margin-top: 0">
            <text class="field-label">紧急联系人（可选，仅随应急卡展示）</text>
            <input v-model="form.emergencyContact" class="he-input" maxlength="100" placeholder="姓名与电话" />
          </view>
        </view>

        <view class="field">
          <text class="field-label">已有装备（点亮后可复用，减少重复购买）</text>
          <view class="chip-row">
            <view v-for="item in ownedOptions" :key="item.tag" class="option-chip" :class="{ on: form.ownedGear.includes(item.tag) }" @click="toggleOwned(item.tag)">
              <text>{{ item.label }}</text>
            </view>
          </view>
        </view>

        <view class="row" style="margin-top: 12px">
          <button class="he-btn" :disabled="loading" @click="generate">{{ loading ? '正在匹配路线与装备…' : '生成可解释方案' }}</button>
          <button class="he-btn ghost" @click="resetForm">重置</button>
          <text v-if="error" class="error-text">{{ error }}</text>
        </view>
      </view>

      <AgentBox :brief="agentBrief" @plan="applyAgentPlan" />

      <view v-if="plan">
        <view class="he-card">
          <view class="row-between">
            <view class="section-title" style="margin-bottom: 0">{{ plan.summary.headline }}</view>
            <text class="he-chip accent">{{ plan.version || version }} · AI 模式：{{ plan.ai?.enabled ? (plan.ai.mode || 'LLM') : '规则引擎' }}</text>
          </view>
          <view class="small" style="margin-top: 8px; color: #d7e2d8">{{ plan.summary.text }}</view>
          <view v-if="plan.ai?.summary" class="notice info" style="margin-top: 8px">AI 摘要（不替代规则校验）：{{ plan.ai.summary }}</view>
          <view v-if="!plan.ai?.enabled && plan.ai?.note" class="tiny muted" style="margin-top: 4px">{{ plan.ai.note }}</view>
          <view class="chip-row" style="margin-top: 8px">
            <text v-for="cond in plan.conditions" :key="cond.key" class="he-chip">{{ cond.label }}：{{ cond.value }}</text>
          </view>

          <view v-if="plan.preliminary" class="notice warn" style="margin-top: 10px">
            <text>当前为初步方案：部分条件未填写，置信度会降低。补充以下信息可提升方案可信度：</text>
            <view v-for="q in plan.followUps" :key="q.field" style="margin-top: 6px">
              <text class="small">{{ q.question }}</text>
              <view v-if="q.options.length" class="chip-row" style="margin-top: 4px">
                <view v-for="opt in q.options" :key="opt" class="option-chip" @click="applyFollowUp(q.field, opt)"><text>{{ opt }}</text></view>
              </view>
            </view>
          </view>
          <view v-if="plan.note" class="notice" style="margin-top: 8px">{{ plan.note }}</view>
        </view>

        <view class="he-card">
          <view class="section-title">第二步 · 对比 {{ plan.options.length }} 套方案</view>
          <view class="option-grid">
            <view
              v-for="(item, index) in plan.options"
              :key="item.roleKey + item.route.id"
              class="option-card"
              :class="{ selected: index === selected }"
              @click="selected = index"
            >
              <view class="row-between">
                <text class="role-badge" :class="'role-' + item.roleKey">{{ item.role }}</text>
                <view style="text-align: right">
                  <view class="option-score">{{ item.score }}</view>
                  <view class="tiny muted">匹配分 / 100</view>
                </view>
              </view>
              <view class="option-name">{{ item.route.name }}</view>
              <view class="tiny muted">{{ item.route.region }} · {{ item.route.type }} · {{ item.route.difficulty }} · 风险{{ item.route.riskLevel }}</view>
              <view class="chip-row" style="margin-top: 6px">
                <text class="he-chip">{{ item.route.distanceKm }} km</text>
                <text class="he-chip">爬升 {{ item.route.ascentM }} m</text>
                <text class="he-chip">约 {{ item.route.durationHours }} h</text>
              </view>
              <view v-for="row in breakdownRows" :key="row.key" class="bar-row">
                <text class="bar-label">{{ row.label }}</text>
                <view class="bar-track"><view class="bar-fill" :style="{ width: Math.round((item.breakdown[row.key] / row.max) * 100) + '%' }"></view></view>
                <text class="bar-val">{{ item.breakdown[row.key] }}/{{ row.max }}</text>
              </view>
              <view v-if="item.cautions.length" class="bullet-list" style="margin-top: 6px">
                <text v-for="c in item.cautions.slice(0, 2)" :key="c" class="bullet-item warn">· {{ c }}</text>
              </view>
              <view class="tiny muted" style="margin-top: 6px">来源：{{ item.source.label }} · {{ item.updatedAt }} · 置信度 {{ item.confidence }}</view>
            </view>
          </view>
        </view>

        <view v-if="selectedOption" class="he-card">
          <view class="row-between">
            <view class="section-title" style="margin-bottom: 0">第三步 · 方案详情：{{ selectedOption.route.name }}</view>
            <text class="he-chip accent">{{ selectedOption.role }}</text>
          </view>
          <view class="small" style="margin-top: 6px; color: #d7e2d8">{{ selectedOption.route.summary }}</view>

          <view class="metric-grid" style="margin-top: 10px">
            <view class="metric"><view class="label">里程</view><view class="value">{{ selectedOption.route.distanceKm }}<text class="unit">km</text></view></view>
            <view class="metric"><view class="label">累计爬升</view><view class="value">{{ selectedOption.route.ascentM }}<text class="unit">m</text></view></view>
            <view class="metric"><view class="label">预计耗时</view><view class="value">{{ selectedOption.route.durationHours }}<text class="unit">h</text></view></view>
            <view class="metric"><view class="label">最佳季节</view><view class="value" style="font-size: 15px">{{ selectedOption.route.bestSeasons.join('/') }}</view></view>
          </view>

          <view v-if="elevBars.length" style="margin-top: 10px">
            <view class="small muted">海拔剖面（示意）</view>
            <view class="elev-bars">
              <view v-for="(bar, index) in elevBars" :key="index" class="elev-bar" :style="{ height: bar + '%' }"></view>
            </view>
            <view class="elev-axis"><text>0 km</text><text>{{ selectedOption.route.distanceKm }} km</text></view>
          </view>

          <view class="kv-row" style="margin-top: 8px"><text class="kv-key">准入核验</text><text class="kv-val">{{ selectedOption.route.permit }}</text></view>
          <view class="kv-row"><text class="kv-key">补给点</text><text class="kv-val">{{ selectedOption.route.supplies.join('；') }}</text></view>
          <view class="kv-row"><text class="kv-key">撤离线</text><text class="kv-val">{{ selectedOption.route.exits.join('；') }}</text></view>
          <view class="notice warn" style="margin-top: 8px">风险点：{{ selectedOption.route.riskPoints.join('；') }}</view>

          <view class="metric-grid two" style="margin-top: 10px">
            <view>
              <view class="section-title" style="font-size: 13px">为什么推荐它</view>
              <view class="bullet-list">
                <text v-for="r in selectedOption.reasons" :key="r" class="bullet-item">· {{ r }}</text>
              </view>
            </view>
            <view>
              <view class="section-title" style="font-size: 13px">注意与不确定项</view>
              <view class="bullet-list">
                <text v-for="c in selectedOption.cautions" :key="c" class="bullet-item warn">· {{ c }}</text>
                <text v-for="u in selectedOption.uncertainties" :key="u" class="bullet-item warn">· 不确定：{{ u }}</text>
              </view>
            </view>
          </view>
          <view class="tiny muted" style="margin-top: 6px">
            数据来源：{{ selectedOption.source.label }} · 核验日期 {{ selectedOption.source.checkedAt }} · 更新 {{ selectedOption.updatedAt }} · 置信度 {{ selectedOption.confidence }}
          </view>
        </view>

        <view v-if="plan.weather" class="he-card">
          <view class="section-title">天气窗口与阈值提示</view>
          <view v-if="!plan.weather.available" class="notice warn">
            天气暂不可用（{{ plan.weather.reason }}）：{{ plan.weather.uncertainty }}
            <view class="tiny" style="margin-top: 4px">来源：{{ plan.weather.source }} · 获取时间 {{ plan.weather.fetchedAt }}</view>
          </view>
          <view v-else>
            <view class="small muted">目的地：{{ plan.weather.targetRouteName }} · 来源 {{ plan.weather.source }} · 获取时间 {{ plan.weather.fetchedAt }}</view>
            <view v-if="plan.weather.target" class="day-row target" style="margin-top: 8px">
              <text>{{ plan.weather.target.date }}</text>
              <text>{{ plan.weather.target.weather }} · {{ plan.weather.target.tempMinC }}~{{ plan.weather.target.tempMaxC }}℃ · 降水 {{ plan.weather.target.precipitationMm }}mm · 风 {{ plan.weather.target.windMaxKmh }}km/h</text>
            </view>
            <view class="stack" style="margin-top: 8px">
              <view v-for="day in plan.weather.window || []" :key="day.date" class="day-row" :class="{ target: plan.weather.targetDate === day.date }">
                <text>{{ day.date }}</text>
                <text>{{ day.weather }} · {{ day.tempMinC }}~{{ day.tempMaxC }}℃ · 降水 {{ day.precipitationMm }}mm</text>
              </view>
            </view>
            <view v-if="plan.weather.warnings && plan.weather.warnings.length" class="notice warn" style="margin-top: 8px">
              <text v-for="w in plan.weather.warnings" :key="w">· {{ w }}{{ '\n' }}</text>
            </view>
            <view class="tiny muted" style="margin-top: 6px">{{ plan.weather.note }}</view>
          </view>
        </view>

        <view v-if="selectedOption" class="he-card">
          <view class="row-between">
            <view class="section-title" style="margin-bottom: 0">装备清单与缺口</view>
            <view class="chip-row">
              <text class="he-chip">共 {{ selectedOption.gear.summary.total }} 项</text>
              <text class="he-chip accent">已有 {{ selectedOption.gear.summary.owned }} 项</text>
              <text class="he-chip" :class="selectedOption.gear.summary.missingRequired > 0 ? 'warn' : 'accent'">必备缺口 {{ selectedOption.gear.summary.missingRequired }} 项</text>
              <text class="he-chip info">缺口预估 {{ selectedOption.gear.summary.estimatedCost.low }}–{{ selectedOption.gear.summary.estimatedCost.high }} 元</text>
            </view>
          </view>
          <view v-for="level in ['必备', '建议', '可选']" :key="level">
            <view v-if="gearByLevel(level).length" style="margin-top: 10px">
              <text class="he-chip" :class="level === '必备' ? 'warn' : level === '建议' ? 'info' : ''">{{ level }}</text>
              <view v-for="item in gearByLevel(level)" :key="item.id" class="gear-row">
                <view class="gear-check" :class="{ owned: item.owned }"><text>{{ item.owned ? '✓' : '' }}</text></view>
                <view style="flex: 1">
                  <view class="row">
                    <text class="gear-name">{{ item.name }}</text>
                    <text class="he-chip">{{ item.category }}</text>
                    <text v-if="item.owned" class="he-chip accent">已有</text>
                    <text v-else class="he-chip warn">缺口 · 优先级 {{ item.priority }}</text>
                    <text v-if="item.canRent" class="he-chip info">可租赁</text>
                    <text class="tiny muted">参考价 {{ item.priceRange[0] }}–{{ item.priceRange[1] }} 元</text>
                  </view>
                  <view class="gear-sub">{{ item.why }}</view>
                  <view class="gear-sub">替代方案：{{ item.alt }}</view>
                </view>
              </view>
            </view>
          </view>
          <view class="notice" style="margin-top: 8px">
            <text v-for="n in selectedOption.gear.notes" :key="n">· {{ n }}{{ '\n' }}</text>
          </view>
        </view>

        <view v-if="selectedOption" class="he-card">
          <view class="row-between">
            <view class="section-title" style="margin-bottom: 0">出发前检查单</view>
            <text class="he-chip">{{ checkedCount }}/{{ selectedOption.checklist.length }} 已完成</text>
          </view>
          <view class="stack" style="margin-top: 8px">
            <view
              v-for="item in selectedOption.checklist"
              :key="item.id"
              class="check-item"
              :class="{ done: checked[checkKey(item.id)] }"
              @click="toggleCheck(item.id)"
            >
              <view class="gear-check" :class="{ owned: checked[checkKey(item.id)] }"><text>{{ checked[checkKey(item.id)] ? '✓' : '' }}</text></view>
              <view style="flex: 1">
                <text class="small" style="font-weight: 600">{{ item.label }}</text>
                <view class="gear-sub">{{ item.detail }}</view>
              </view>
            </view>
          </view>
        </view>

        <view v-if="selectedOption" class="he-card">
          <view class="row-between">
            <view class="section-title" style="margin-bottom: 0">应急卡片</view>
            <button class="he-btn ghost small" @click="copyCard">{{ copied ? '已复制' : '复制应急卡' }}</button>
          </view>
          <view class="emergency" style="margin-top: 8px">
            <view class="row"><text class="he-chip warn">当次出行应急卡</text></view>
            <view class="kv-row"><text class="kv-key">路线</text><text class="kv-val">{{ selectedOption.emergencyCard.routeName }}（{{ selectedOption.emergencyCard.region }}）</text></view>
            <view class="kv-row"><text class="kv-key">行程概要</text><text class="kv-val">{{ selectedOption.emergencyCard.planSummary }}</text></view>
            <view class="kv-row"><text class="kv-key">紧急联系人</text><text class="kv-val">{{ selectedOption.emergencyCard.contact }}</text></view>
            <view class="kv-row"><text class="kv-key">集合与返程</text><text class="kv-val">{{ selectedOption.emergencyCard.meetingPoint }}</text></view>
            <view class="kv-row"><text class="kv-key">最近救援</text><text class="kv-val">{{ selectedOption.emergencyCard.nearestRescue.name }} · {{ selectedOption.emergencyCard.nearestRescue.phone }}</text></view>
            <view class="kv-row"><text class="kv-key">撤离线</text><text class="kv-val">{{ selectedOption.emergencyCard.exits.join('；') }}</text></view>
            <view class="tiny" style="margin-top: 6px; color: #ffe8ae">{{ selectedOption.emergencyCard.boundary }}</view>
          </view>
          <view class="row" style="margin-top: 10px">
            <button class="he-btn" :disabled="saving" @click="saveTrip">{{ saving ? '保存中…' : '保存为行程' }}</button>
            <text v-if="saveMessage" class="ok-text">{{ saveMessage }}</text>
          </view>
        </view>

        <view class="he-card">
          <view class="section-title">行前边界与数据声明</view>
          <view class="bullet-list">
            <text v-for="b in plan.boundaries" :key="b" class="bullet-item">· {{ b }}</text>
          </view>
          <view class="tiny muted" style="margin-top: 6px">方案生成时间：{{ plan.generatedAt }}</view>
        </view>
      </view>
      <view style="height: 24px"></view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue';
import { onLoad } from '@dcloudio/uni-app';
import AppNav from '@/components/AppNav.vue';
import AgentBox from '@/components/AgentBox.vue';
import { createPlan, createTrip, getMeta, parseBrief } from '@/api';
import type { PlanOption, PlanResponse } from '@/types';

interface FormState {
  query: string; activity: string; hours: string; fitness: string; date: string;
  party: string; budget: string; riskTolerance: string; ownedGear: string[]; emergencyContact: string;
}

const version = ref('v0.0.3');
const form = reactive<FormState>({
  query: '', activity: '徒步登山', hours: '8', fitness: '进阶', date: '',
  party: '朋友', budget: '', riskTolerance: '均衡', ownedGear: [], emergencyContact: '',
});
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

const plan = ref<PlanResponse | null>(null);
const selected = ref(0);
const loading = ref(false);
const parsing = ref(false);
const saving = ref(false);
const error = ref('');
const hints = ref<string[]>([]);
const checked = reactive<Record<string, boolean>>({});
const saveMessage = ref('');
const copied = ref(false);

const selectedOption = computed<PlanOption | null>(() => plan.value?.options?.[selected.value] || null);
const checkedCount = computed(() => {
  const option = selectedOption.value;
  if (!option) return 0;
  return option.checklist.filter((item) => checked[`${selected.value}:${item.id}`]).length;
});
const elevBars = computed(() => {
  const profile = selectedOption.value?.route.elevationProfile || [];
  if (!profile.length) return [];
  const elevs = profile.map((p) => p.elev);
  const min = Math.min(...elevs);
  const span = Math.max(...elevs) - min || 1;
  return profile.map((p) => Math.max(12, Math.round(((p.elev - min) / span) * 88 + 12)));
});
const agentBrief = computed<Record<string, unknown>>(() => ({
  query: form.query, activity: form.activity, hours: form.hours ? Number(form.hours) : null,
  fitness: form.fitness, date: form.date, party: form.party, riskTolerance: form.riskTolerance,
  ownedGear: form.ownedGear, emergencyContact: form.emergencyContact,
}));

function toggleOwned(tag: string) {
  const index = form.ownedGear.indexOf(tag);
  if (index >= 0) form.ownedGear.splice(index, 1);
  else form.ownedGear.push(tag);
}

function gearByLevel(level: string) {
  return selectedOption.value?.gear.items.filter((item) => item.necessity === level) || [];
}

function checkKey(id: string) {
  return `${selected.value}:${id}`;
}

function toggleCheck(id: string) {
  const key = checkKey(id);
  checked[key] = !checked[key];
}

function applyFollowUp(field: string, value: string) {
  if (field === 'hours' || field === 'activity' || field === 'fitness' || field === 'party' || field === 'date') {
    (form as unknown as Record<string, string>)[field] = value;
  }
}

function resetForm() {
  Object.assign(form, {
    query: '', activity: '徒步登山', hours: '8', fitness: '进阶', date: '',
    party: '朋友', budget: '', riskTolerance: '均衡', ownedGear: [], emergencyContact: '',
  });
  plan.value = null;
  hints.value = [];
  error.value = '';
  saveMessage.value = '';
}

async function parseQuery() {
  if (!form.query.trim()) return;
  parsing.value = true;
  error.value = '';
  try {
    const result = await parseBrief(form.query);
    const brief = result.brief;
    if (brief.activity && brief.activity !== '不限') form.activity = brief.activity;
    if (brief.hours) form.hours = String(brief.hours);
    if (brief.fitness) form.fitness = brief.fitness;
    if (brief.party) form.party = brief.party;
    if (brief.date) form.date = brief.date;
    if (brief.budget) form.budget = String(brief.budget);
    hints.value = result.hints || [];
  } catch (err) {
    error.value = err instanceof Error ? err.message : '自然语言识别失败';
  } finally {
    parsing.value = false;
  }
}

function applyPlan(result: PlanResponse) {
  plan.value = {
    ...result,
    version: result.version || version.value,
    ai: result.ai || { mode: 'rule-agent', enabled: false, note: '来自 Agent 规则工具编排（可在表单微调后重新生成）。' },
  };
  selected.value = 0;
  saveMessage.value = '';
  Object.keys(checked).forEach((key) => { delete checked[key]; });
}

async function generate() {
  loading.value = true;
  error.value = '';
  saveMessage.value = '';
  try {
    const result = await createPlan({
      query: form.query,
      activity: form.activity,
      hours: form.hours ? Number(form.hours) : null,
      fitness: form.fitness,
      date: form.date,
      party: form.party,
      budget: form.budget ? Number(form.budget) : null,
      riskTolerance: form.riskTolerance,
      ownedGear: form.ownedGear,
      emergencyContact: form.emergencyContact,
    });
    applyPlan(result);
  } catch (err) {
    error.value = err instanceof Error ? err.message : '生成方案失败，请稍后重试';
  } finally {
    loading.value = false;
  }
}

function applyAgentPlan(result: PlanResponse) {
  applyPlan(result);
  uni.showToast({ title: '已载入 Agent 方案', icon: 'none' });
}

async function copyCard() {
  const option = selectedOption.value;
  if (!option) return;
  const card = option.emergencyCard;
  const content = [
    `【山野智途应急卡】${card.routeName}（${card.region}）`,
    `行程：${card.planSummary}`,
    `紧急联系人：${card.contact}`,
    `集合与返程：${card.meetingPoint}`,
    `最近救援：${card.nearestRescue.name} / ${card.nearestRescue.phone}`,
    `撤离线：${card.exits.join('；')}`,
    `提示：${card.boundary}`,
  ].join('\n');
  uni.setClipboardData({
    data: content,
    success: () => { copied.value = true; uni.showToast({ title: '已复制应急卡', icon: 'none' }); },
  });
}

async function saveTrip() {
  const option = selectedOption.value;
  if (!option) return;
  saving.value = true;
  error.value = '';
  try {
    await createTrip({
      title: `${option.route.name}（${form.date || '日期待定'}）`,
      routeId: option.route.id,
      routeName: option.route.name,
      date: form.date || '',
      role: option.role,
      plan: {
        distanceKm: option.route.distanceKm,
        ascentM: option.route.ascentM,
        durationHours: option.route.durationHours,
        difficulty: option.route.difficulty,
      },
      gearUsed: form.ownedGear,
      status: 'planned',
    });
    saveMessage.value = '已保存到「行程与报告」，回来后补充实际数据即可生成复盘。';
    uni.showToast({ title: '行程已保存', icon: 'none' });
  } catch (err) {
    error.value = err instanceof Error ? err.message : '保存行程失败';
  } finally {
    saving.value = false;
  }
}

onLoad(async (query) => {
  try {
    const meta = await getMeta();
    version.value = meta.version;
  } catch { /* 版本读取失败时保留默认版本 */ }
  if (query) {
    const name = String(query.routeName || '');
    const region = String(query.region || '');
    if (name) form.query = `${region ? region + ' ' : ''}${name}，${form.fitness}，${form.party}同行`;
    if (query.activity && activities.includes(String(query.activity))) form.activity = String(query.activity);
  }
});
</script>
