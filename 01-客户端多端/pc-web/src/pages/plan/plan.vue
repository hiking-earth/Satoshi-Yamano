<!-- 规划页（pages/plan/plan.vue · v0.4 精简手动规划）
  职责：页头「规划」+ 首屏一张表单卡（运动类型胶囊 / 时长分段 / 日期 / 体能 / 同行 / 预算 / 风险偏好；
  折叠「更多选项」：已有装备多选、紧急联系人）→ 生成三套方案 → 同页结果：三套方案横卡（稳妥/挑战/保底），
  选中展开五维评分条 + 理由 + 风险提示；下方折叠面板收纳装备清单 / 检查单 / 应急卡 / 天气窗口 / 边界声明；
  操作「保存到我的路线」（POST /api/me/routes source=manual）与「查看路线详情」。
  说明：条件与评分全部由后端 /api/plan 规则引擎计算；LLM 只做摘要不改判必需项与安全提示。 -->
<template>
  <PageShell active="plan" :version="version">
    <PageHeader icon="paperplane" eyebrow="PLANNER" title="规划" desc="按你的条件，手动算三套方案；评分与安全提示由规则引擎计算。" />

    <view v-if="!result" class="plan-form-wrap">
      <AppCard class="plan-form-card">
        <view class="pf-section">
          <text class="field-label">运动类型</text>
          <view class="chip-row">
            <AppChip v-for="a in activities" :key="a" :label="a" :selected="form.activity === a" @change="form.activity = a" />
          </view>
        </view>
        <view class="pf-section">
          <text class="field-label">可支配时长</text>
          <view class="pf-seg">
            <view v-for="d in durations" :key="d.key" class="pf-seg-item" :class="{ on: form.durationKey === d.key }" role="button" tabindex="0" @click="form.durationKey = d.key" @keydown.enter.prevent="form.durationKey = d.key">
              <text class="pf-seg-title">{{ d.label }}</text><text class="pf-seg-sub">{{ d.hours }}h</text>
            </view>
          </view>
        </view>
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
          <text class="field-label">体能自评</text>
          <view class="chip-row">
            <AppChip v-for="f in fitOptions" :key="f" :label="f" :selected="form.fitness === f" @change="form.fitness = f" />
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
        <view class="pf-submit">
          <AppButton variant="primary" size="lg" icon="paperplane" :loading="loading" loading-text="生成中…" :disabled="loading" @click="generate">生成三套方案</AppButton>
        </view>
      </AppCard>
    </view>

    <view v-else class="plan-result">
      <view class="pr-head">
        <view>
          <text class="pr-title">为你生成 {{ result.options.length }} 套方案</text>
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
          <text class="pr-detail-meta">{{ activeOption.route.region }} · {{ activeOption.route.type }} · 难度 {{ activeOption.route.difficulty }} · 风险{{ activeOption.route.riskLevel }} · 来源 {{ activeOption.source.label }} · 更新 {{ activeOption.updatedAt }}</text>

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
              </view>
            </view>
            <text v-if="activeOption.gear.notes.length" class="tiny muted">{{ activeOption.gear.notes.join('；') }}</text>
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
          <AppButton variant="primary" size="lg" icon="star" :loading="saving" :disabled="saving || saved" @click="saveToMine">{{ saved ? '已保存到我的路线' : '保存到我的路线' }}</AppButton>
          <AppButton variant="ghost" size="lg" icon="map-pin" @click="openDetail">查看路线详情</AppButton>
        </view>
        <text class="pr-foot">以上为行前参考；路线开放、预约与天气请向官方复核。平台不是导航、专业向导或救援机构。</text>
      </template>
    </view>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppTag from '@/components/ui/AppTag.vue';
import AppEmpty from '@/components/ui/AppEmpty.vue';
import { showToast } from '@/components/ui/feedback';
import { createMyRoute, createPlan, getMeta } from '@/api';
import { navigateSafe, takePlanningQuery, withQuery } from '@/services/nav';
import type { PlanOption, PlanResponse } from '@/types';

const version = ref('v0.0.3');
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
let pendingQuery = '';

const activeOption = computed<PlanOption | null>(() => {
  const options = result.value?.options || [];
  return options.find((item) => item.roleKey === activeRole.value) || options[0] || null;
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

onLoad((options: Record<string, string> | undefined) => {
  if (options?.routeName) hintRoute.value = options.routeName;
  if (options?.activity && activities.includes(options.activity)) form.activity = options.activity;
});
onShow(() => {
  // 首页/路线页「带入规划」通过 startPlanning 或路由 query 传递，不写入地址栏
  const text = takePlanningQuery();
  if (text) pendingQuery = text;
  if (pendingQuery) {
    hintRoute.value = pendingQuery;
    pendingQuery = '';
  }
});
onMountedSafe();
function onMountedSafe(): void {
  void getMeta().then((meta) => { version.value = meta.version; }).catch(() => undefined);
}
</script>

<style scoped>
.plan-form-wrap { max-width: 760px; margin: 0 auto; }
.plan-form-card { display: flex; flex-direction: column; gap: 14px; }
.pf-section { display: flex; flex-direction: column; gap: 6px; }
.pf-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.pf-picker { display: flex; align-items: center; min-height: 42px; }
.pf-seg { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; background: var(--he-color-surface); border: 2px solid var(--he-color-border); border-radius: 16px; padding: 4px; }
.pf-seg-item { min-height: 46px; border-radius: 12px; border: 2px solid transparent; display: flex; flex-direction: column; align-items: center; justify-content: center; cursor: pointer; color: var(--he-color-muted); }
.pf-seg-item.on { background: var(--he-color-accent); color: var(--he-color-on-accent, #14261C); border-color: var(--he-color-border); box-shadow: 1.5px 1.5px 0 var(--pop-ink); }
.pf-seg-title { font-size: 14px; font-weight: 800; }
.pf-seg-sub { font-size: 11px; font-weight: 700; opacity: 0.8; }
.pf-more-toggle { min-height: 40px; display: flex; align-items: center; font-size: 13px; font-weight: 800; color: var(--he-color-info); cursor: pointer; }
.pf-more { display: flex; flex-direction: column; gap: 8px; padding: 10px; border-radius: 16px; border: 1.5px dashed var(--he-line); background: var(--he-color-surface); }
.pf-hint { font-size: 12px; color: var(--he-color-muted); font-weight: 700; }
.pf-submit { display: flex; justify-content: flex-end; }

.plan-result { display: flex; flex-direction: column; gap: 14px; }
.pr-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.pr-title { font-size: 18px; font-weight: 800; color: var(--he-color-text); display: block; }
.pr-sub { font-size: 12.5px; color: var(--he-color-muted); line-height: 1.6; display: block; margin-top: 2px; max-width: 62ch; }
.pr-options { width: 100%; }
.pr-options-row { display: flex; gap: 10px; padding-bottom: 4px; }
.pr-option {
  flex: 0 0 250px; display: flex; flex-direction: column; gap: 3px; padding: 12px; border-radius: 20px;
  background: var(--he-color-panel); border: 2px solid var(--he-color-border); box-shadow: 3px 3px 0 var(--pop-ink); cursor: pointer; box-sizing: border-box;
}
.pr-option.on { background: var(--he-color-accent); color: var(--he-color-on-accent, #14261C); }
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
.grade-row { display: flex; }
.gear-main { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.pr-actions { display: flex; gap: 10px; flex-wrap: wrap; }
.pr-foot { font-size: 12px; color: var(--he-color-muted); line-height: 1.6; }
.day-row { display: grid; grid-template-columns: 92px 1fr; gap: 4px 10px; padding: 8px 10px; border-radius: 12px; background: var(--he-color-surface); font-size: 12px; }
.day-row.target { outline: 2px solid var(--he-color-caution); }
.day-weather { font-weight: 700; color: var(--he-color-text); }
.day-risk { grid-column: 1 / -1; color: var(--he-color-caution); font-weight: 700; }
@media (max-width: 560px) {
  .pf-grid { grid-template-columns: 1fr; }
  .pf-submit :deep(.app-btn-wrap) { width: 100%; }
}
</style>
