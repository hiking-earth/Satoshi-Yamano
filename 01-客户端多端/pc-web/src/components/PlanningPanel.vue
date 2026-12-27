<!-- AI 首页的双模式规划面板。沿用原表单和聊天会话，地图由首页统一调度。 -->
<template>
  <view class="planner">
    <view class="plan-mode-row">
      <view class="plan-mode-seg" role="tablist" aria-label="规划模式">
        <view
          v-for="m in modeItems" :key="m.key" class="plan-mode-item" :class="{ on: mode === m.key }"
          role="tab" tabindex="0" :aria-selected="mode === m.key ? 'true' : 'false'"
          @click="switchMode(m.key)" @keydown.enter.prevent="switchMode(m.key)"
        >{{ m.label }}</view>
      </view>
      <button v-if="mode==='ai'" class="new-chat" :disabled="chat?.busy" @click="chat?.newChat()">新对话</button>
      <button class="help" aria-label="使用帮助" @click="help=!help">?</button>
    </view>
    <view v-if="help" class="help-note">输入目的地、时长和体能，也可用语音或拍照识别装备。AI 推荐自动收录，手动方案可单独保存。出发前请向官方复核天气、开放与预约。</view>
    <view v-show="mode==='ai'" class="chat-body">
      <AgentPanel :expanded="expanded" ref="chat" :agent-info="agentInfo" @edit="emit('expand')" @results="recommend" @unavailable="clearMap" @locate="locate" @plan="present" />
    </view>
    <view v-show="mode==='manual'" class="manual-body">
      <scroll-view :scroll-into-view="scrollTo" scroll-y class="manual-scroll" :key="result ? 'result' : 'form'">
      <view v-if="!result" class="plan-form-wrap">
        <AppCard class="plan-form-card">
          <text class="brief">{{ form.activity }} · {{ durations.find(d=>d.key===form.durationKey)?.label }} {{ currentHours() }}h · {{ form.fitness }}</text>
          <view class="pf-section">
            <picker class="activity-picker" :range="activities" :value="activities.indexOf(form.activity)" @change="pickActivity">
              <view class="activity-choice">运动类型　{{ form.activity }} ▾</view>
            </picker>
            <text class="field-label activity-full">运动类型</text>
            <view class="chip-row activity-full">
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
          <view class="pf-section">
            <text class="field-label">体能自评</text>
            <view class="chip-row">
              <AppChip v-for="f in fitOptions" :key="f" :label="f" :selected="form.fitness === f" @change="form.fitness = f" />
            </view>
          </view>
          <view class="pf-more-toggle" role="button" tabindex="0" :aria-expanded="moreOpen ? 'true' : 'false'" @click="moreOpen = !moreOpen" @keydown.enter.prevent="moreOpen = !moreOpen">
            <text>{{ moreOpen ? '收起更多选项' : '更多选项（日期 / 预算 / 同行等）' }}</text>
          </view>
          <view v-if="moreOpen" class="pf-more">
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


            <text class="field-label">已有装备（可多选）</text>
            <view class="chip-row">
              <AppChip v-for="g in ownedOptions" :key="g" :label="g" :selected="form.ownedGear.includes(g)" @change="toggleOwned(g)" />
            </view>
            <text class="field-label">紧急联系人（可选）</text>
            <input v-model="form.emergencyContact" class="he-input" maxlength="100" placeholder="请填写紧急联系人的姓名和电话" aria-label="紧急联系人" />
          </view>

          <text v-if="hintRoute" class="pf-hint">已从「{{ hintRoute }}」带入，可调整条件后生成方案。</text>
          <text v-if="error" class="field-error">{{ error }}</text>
        </AppCard>
      </view>

      <view v-else class="plan-result">
        <view class="pr-head">
          <view>
            <text class="pr-title">{{ resultTitle }}</text>
            <text class="pr-sub" v-if="result.note">{{ result.note }}</text>
          </view>
          <AppButton variant="ghost" size="sm" icon="undo" @click="backToForm">修改条件</AppButton>
        </view>

        <AppEmpty v-if="!result.options.length" title="暂无可用方案" desc="当前条件过严或信息不足，请调整时长、体能或预算后重试。" cta-text="修改条件" @cta="backToForm" />

        <view v-else class="pr-options">
          <view class="pr-options-row">
            <view
              v-for="opt in result.options" :key="opt.roleKey" :id="'candidate-'+opt.roleKey" class="pr-option" :class="{ on: activeRole === opt.roleKey }"
              role="button" tabindex="0" :aria-pressed="activeRole === opt.roleKey" @click="preview(opt)" @keydown.enter.prevent="preview(opt)"
            >
              <text class="pr-role">{{ activeRole===opt.roleKey ? '✓ ' : '' }}{{ opt.role }}</text>
              <view class="candidate"><text class="pr-name">{{ opt.route.name }}</text>
                <text class="pr-meta">{{ opt.route.distanceKm }} km · {{ opt.route.durationHours }} h</text>
              </view>
            </view>
          </view>
        </view>

        <template v-if="activeOption">
          <AppCard class="pr-detail">
            <view class="pr-detail-head">
              <text class="pr-detail-title">风险{{ activeOption.route.riskLevel }} · 推荐依据</text>

            </view>
            <text class="pr-detail-meta">{{ activeOption.route.region }} · {{ activeOption.route.type }} · 难度 {{ activeOption.route.difficulty }} · 来源 {{ activeOption.source.label }} · 更新 {{ activeOption.updatedAt }}</text>

            <text class="pr-block-title">五维评分 · 条件匹配分 {{ activeOption.score }}</text>
            <view class="pr-bars">
              <view v-for="bar in breakdownBars" :key="bar.key" class="bar-row">
                <text class="bar-label">{{ bar.label }}</text>
                <view class="bar-track"><view class="bar-fill" :style="{ width: bar.percent + '%' }" /></view>
                <text class="bar-val">{{ bar.text }}</text>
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
              <text class="pr-fold-title">天气窗口（{{ weather?.available ? '可用' : '不可用/降级' }}）</text>
              <text class="pr-fold-icon">{{ fold.weather ? '−' : '+' }}</text>
            </view>
            <view v-if="fold.weather" class="pr-fold-body">
              <template v-if="weather?.available">
                <text class="pr-line">来源 {{ weather.source }} · 获取时间 {{ weather.fetchedAt || '—' }}</text>
                <view v-for="day in weather.window || []" :key="day.date" class="day-row" :class="{ target: day.date === weather.targetDate }">
                  <text class="day-date">{{ day.date }}</text>
                  <text class="day-weather">{{ day.weather }} {{ day.tempMinC }}~{{ day.tempMaxC }}℃</text>
                  <text class="day-risk">{{ day.risks.join('；') || '常规关注' }}</text>
                </view>
                <text v-if="weather.warnings?.length" class="pr-line warn">{{ weather.warnings.join('；') }}</text>
                <text class="pr-line tiny muted">{{ weather.note || '天气为模型预报，出发前请复核当地气象部门最新预警。' }}</text>
              </template>
              <text v-else class="pr-line">天气暂不可用（{{ weather?.reason || '未获取' }}），请以当地气象部门为准；不以猜测替代。</text>
            </view>

            <view class="pr-fold" role="button" tabindex="0" :aria-expanded="fold.boundary ? 'true' : 'false'" @click="fold.boundary = !fold.boundary" @keydown.enter.prevent="fold.boundary = !fold.boundary">
              <text class="pr-fold-title">边界声明</text>
              <text class="pr-fold-icon">{{ fold.boundary ? '−' : '+' }}</text>
            </view>
            <view v-if="fold.boundary" class="pr-fold-body">
              <text v-for="(line, i) in result.boundaries || []" :key="'bd' + i" class="pr-line tiny muted">· {{ line }}</text>
            </view>
          </AppCard>

          <text class="save-target">保存对象 · {{ activeOption.route.name }}</text>
          <view class="pr-actions">
            <AppButton variant="primary" size="lg" icon="star" :loading="saving" :disabled="saving || saved" @click="saveToMine">{{ saved ? '已保存到我的路线' : '保存方案' }}</AppButton>
            <AppButton variant="ghost" size="lg" icon="map-pin" @click="openDetail">查看路线详情</AppButton>
            <AppButton variant="ghost" size="lg" icon="gear" @click="goRecommendGear">查看推荐装备</AppButton>
          </view>
          <text class="pr-foot">以上为行前参考；路线开放、预约与天气请向官方复核。平台不是导航、专业向导或救援机构。</text>
        </template>
      </view>
      </scroll-view>
      <view v-if="!result" class="form-footer">
            <AppButton block variant="primary" size="lg" icon="paperplane" :loading="loading" loading-text="生成中…" :disabled="loading" @click="generate">生成方案</AppButton>
      </view>
    </view>
  </view>
</template>
<script setup lang="ts">
import { scoreBars } from '@/services/plan-score'
import { nextTick, computed, onMounted, reactive, ref } from 'vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppChip from '@/components/ui/AppChip.vue';
import AppButton from '@/components/ui/AppButton.vue';

import AppEmpty from '@/components/ui/AppEmpty.vue';
import AgentPanel from '@/components/agent/AgentPanel.vue';
import { showToast } from '@/components/ui/feedback';
import {
  createGear, createGearRecommendation, createMyRoute, createPlan, getMeta, updateGearRecommendationStatus,
} from '@/api';
import { navigateSafe, withQuery } from '@/services/nav';
import type { Route, AgentRecommendationRoute, GearItem, PlanOption, PlanResponse } from '@/types';
type PlanMode = 'ai' | 'manual';
const modeItems: Array<{ key: PlanMode; label: string }> = [
  { key: 'ai', label: 'AI 推荐' },
  { key: 'manual', label: '手动规划' },
];
const mode = ref<PlanMode>('ai');
const agentInfo = ref<Record<string, unknown>>({});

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
  return `共 ${count} 套方案`;
});
const breakdownBars = computed(() => scoreBars(activeOption.value?.breakdown))
defineProps<{ expanded:boolean }>()
const scrollTo=ref('')
let generation=0
function cancelGeneration(){
  chat.value?.cancelMapUpdate()
  generation++
  loading.value=false
}
const emit=defineEmits<{
  (event:'routes',items:AgentRecommendationRoute[],id:string,routes?:Route[]):void
  (event:'expand'):void
}>()
const chat=ref<InstanceType<typeof AgentPanel>>()
const help=ref(false)
const weather=computed(()=>result.value?.weather?.targetRouteId===activeOption.value?.route.id ? result.value?.weather : undefined)
const savedIds=reactive(new Set<string>())
const saved=computed(()=>savedIds.has(activeOption.value?.route.id || ''))
function switchMode(next:PlanMode){
  if(mode.value!==next) cancelGeneration()
  if(next==='manual'){
    if(activeOption.value) preview(activeOption.value)
    else emit('expand')
  }
  mode.value=next
  help.value=false
}
function prefill(params:Record<string,string>){
  switchMode(params.mode==='manual'?'manual':'ai')
  if(activities.includes(params.activity)) form.activity=params.activity
  hintRoute.value=params.routeName || params.query || ''
  if(mode.value==='manual') backToForm()
  else if(hintRoute.value){
    const title='「'+hintRoute.value+'」'
    const prompt=params.askCatalog
      ? '请查阅'+title+'的资料，说明哪些信息还需核实。'
      : '帮我规划'+title+(params.activity?'（'+params.activity+'）':'')+'的路线和装备'
    chat.value?.prefill(prompt,params.routeId,title,params.region)
  }
}
function locate(route:AgentRecommendationRoute){
  emit('routes',[route],route.routeId)
}
function clearMap(){ if(mode.value==='ai')emit('routes',[],'') }
function recommend(data:{routes:AgentRecommendationRoute[];mapFocus?:{routeId?:string}|null}){
  const choices=data.routes.filter(r=>r.routeId && r.inLibrary)
  const target=choices.find(r=>r.routeId===data.mapFocus?.routeId) || choices[0]
  if(target && mode.value==='ai') emit('routes',choices,target.routeId)
}
function syncOption(id:string){
  const option=result.value?.options.find(o=>o.route.id===id)
  if(!option) return
  activeRole.value=option.roleKey
  scrollTo.value=''
  nextTick(()=>{scrollTo.value='candidate-'+option.roleKey})
}
function preview(option:PlanOption){
  const choices=(result.value?.options || []).map(({route,score})=>({
    routeId:route.id,name:route.name,score,lat:route.center?.lat,lon:route.center?.lon,
    reason:route.summary,inLibrary:true,activity:route.type
  }))
  emit('routes',choices,option.route.id,result.value?.options.map(o=>o.route))
}
function present(plan:PlanResponse,id?:string){
  if(!plan.options.length){error.value=plan.note || '没有匹配的路线，请调整条件';return}
  result.value=plan
  mode.value='manual'
  savedIds.clear()
  preview(plan.options.find(o=>o.route.id===id) || plan.options[0])
}
// 指定路线仍走原规划接口，只有返回的候选确实包含该路线时才提交新方案。
async function planRoute(route:Route){
  const token=++generation
  const plan=await createPlan({...buildBrief(),activity:route.type,query:route.name,routeId:route.id})
  if(token!==generation) return
  if(!plan.options.some(o=>o.route.id===route.id)) throw Error('当前条件未匹配该路线，请调整条件后再试')
  form.activity=route.type
  hintRoute.value=route.name
  present(plan,route.id)
}
defineExpose({prefill,syncOption,planRoute,cancelGeneration})
onMounted(async()=>{
  try { agentInfo.value=(await getMeta()).agent || {} } catch { /* 离线时仍允许编辑 */ }
})
function gearItemKey(item: GearItem): string {
  return `${activeOption.value?.route.id || 'opt'}::${item.id}`;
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
function onDatePick(e: { detail: { value: string } }): void {
  form.date = e.detail.value || '';
}
function toggleOwned(value: string): void {
  const index = form.ownedGear.indexOf(value);
  if (index >= 0) form.ownedGear.splice(index, 1);
  else form.ownedGear.push(value);
}
function pickActivity(event:{detail:{value:string|number}}){
  form.activity=activities[Number(event.detail.value)] || form.activity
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
  const token=++generation
  loading.value = true;
  try {
    const data = await createPlan(buildBrief());
    if(token===generation) present(data)
  } catch (err) {
    if(token===generation) error.value = err instanceof Error ? err.message : '生成方案失败，请稍后重试';
  } finally {
    if(token===generation) loading.value = false;
  }
}
function backToForm(): void {
  result.value = null;
  emit('routes',[],'')
  emit('expand')
}
async function saveToMine(): Promise<void> {
  const option = activeOption.value;
  if (!option || saving.value || saved.value) return;
  const snapshot=result.value
  saving.value = true;
  try {
    await createMyRoute({
      source: 'manual', libraryRouteId: option.route.id, title: `${option.route.name}（${option.role}）`,
      activity: option.route.type, summary: option.reasons[0] || option.route.summary,
      distanceKm: option.route.distanceKm, ascentM: option.route.ascentM, durationHours: option.route.durationHours,
      difficulty: option.route.difficulty, score: option.score,
      lat: option.route.center.lat, lon: option.route.center.lon,
      plan: { routeId: option.route.id, role: option.role, roleKey: option.roleKey, breakdown: option.breakdown, brief: result.value?.brief, reasons: option.reasons },
    });
    if(result.value===snapshot) savedIds.add(option.route.id)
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

</script>
<style scoped>
/* v0.9：标题、模式行、表单与 AI 面板统一 1080px 居中容器，左边缘一致 */

/* 仅桌面去掉 56px 页面底部留白，使 AI 面板高度恰好贴合视口；移动保留 140px 让出底栏 */
@media (min-width: 901px) { :deep(.page-body) { padding-bottom: 12px !important; } }
.plan-mode-row { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 14px; }
.plan-mode-seg { display: inline-grid; grid-template-columns: 1fr 1fr; gap: 6px; background: var(--he-color-surface); border: 2px solid var(--he-color-border); border-radius: 18px; padding: 4px; box-shadow: 2px 2px 0 var(--pop-ink); min-width: 260px; }
.plan-mode-item { min-height: 44px; padding: 0 18px; display: flex; align-items: center; justify-content: center; border-radius: 13px; border: 2px solid transparent; font-size: 14px; font-weight: 700; color: var(--he-color-muted); cursor: pointer; }
.plan-mode-item.on { background: var(--he-color-accent); color: var(--he-color-on-accent); border-color: var(--he-color-border); box-shadow: 1.5px 1.5px 0 var(--pop-ink); }
.plan-mode-hint { font-size: 12px; font-weight: 500; color: var(--he-color-muted); line-height: 1.5; }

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
.save-target{font-size:14px;font-weight:700;line-height:1.5;overflow-wrap:anywhere}
.pr-actions { display: flex; gap: 10px; flex-wrap: wrap; }
.pr-foot { display:block;padding-bottom:12px;font-size: 12px; color: var(--he-color-muted); line-height: 1.6; }
.day-row { display: grid; grid-template-columns: 92px 1fr; gap: 4px 10px; padding: 8px 10px; border-radius: 12px; background: var(--he-color-surface); font-size: 12px; }
.day-row.target { outline: 2px solid var(--he-color-caution); }
.day-weather { font-weight: 700; color: var(--he-color-text); }
.day-risk { grid-column: 1 / -1; color: var(--he-color-caution); font-weight: 700; }
@media (max-width: 900px) {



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

.planner{height:100%;box-sizing:border-box;display:flex;flex-direction:column;min-width:0;min-height:0;overflow:hidden;background:var(--he-color-panel);border:2px solid var(--he-color-border);border-radius:25px;box-shadow:3px 5px 0 var(--he-color-border)}
.planner .plan-mode-row{margin:0;flex:none;flex-wrap:nowrap;gap:6px;padding:10px;border-bottom:1px solid var(--he-line)}
.planner .plan-mode-seg{flex:1;min-width:0;width:auto;gap:2px;padding:3px;box-shadow:none}
.planner .plan-mode-item{font-size:14px;white-space:nowrap;padding:0 4px;min-height:40px;display:flex;align-items:center;justify-content:center}
.planner button{margin:0;padding:0 8px;line-height:44px;font-size:13px;font-weight:700;background:transparent;color:var(--he-color-text)}
.planner button:after{border:0}
.planner .help{width:44px;font-size:18px}
.help-note{padding:10px 16px;font-size:13px;line-height:1.6;max-height:92px;overflow:auto}
.chat-body,.manual-body,.manual-scroll{flex:1;min-height:0;height:0;min-width:0}
.manual-body{display:flex;flex-direction:column}
.manual-scroll{box-sizing:border-box}
.form-footer{display:flex;justify-content:center;flex:none;padding:9px;border-top:1px solid var(--he-line)}
.form-footer :deep(.app-btn-wrap),.form-footer :deep(.wd-button){width:100%}
.planner .plan-form-card{border:0!important;box-shadow:none!important;padding:16px!important}
.plan-result{padding:14px}
.planner .pf-grid{grid-template-columns:1fr}
.planner .pr-head{flex-wrap:wrap}
.planner .pr-options-row{display:grid;grid-template-columns:minmax(0,1fr);gap:8px}
.planner .pr-option{flex-direction:row;align-items:center;gap:10px;padding:8px 12px;border:1px solid var(--he-line);border-radius:12px;box-shadow:none}
.planner .pr-option.on{border-color:var(--he-color-border)}
.planner .pr-role{white-space:nowrap;width:88px;flex:none;text-align:center;padding:3px;border:0;background:transparent;color:inherit}
.candidate{display:flex;flex-direction:column;min-width:0}
.planner .pr-detail{box-shadow:none!important;border:1px solid var(--he-line)!important;border-radius:14px!important}
.planner .bar-row{gap:10px;margin:0;line-height:1.5;font-size:13px}
.planner .bar-label,.planner .bar-val{width:58px;white-space:nowrap}
.planner .bar-track{border-width:1px!important;height:9px}
.planner .bar-fill{min-width:0}
.brief{font-size:14px;font-weight:700;line-height:1.5}
.activity-picker{display:none}
@media(max-width:900px){
 .planner .plan-form-card{padding:10px 14px!important;gap:8px}
 .planner .activity-full{display:none}
 .activity-picker{display:block}
 .activity-choice{line-height:44px;padding:0 12px;font-size:14px;font-weight:700;border-radius:12px;background:var(--he-color-surface);border:1px solid var(--he-line)}
 .planner .pr-option{padding:6px 8px;gap:6px}
 .planner .pr-role{font-size:12px;width:90px;padding:0}
 .planner .plan-mode-row{padding:6px}
 .planner .pr-detail{padding:10px!important}
 .planner .pr-bars{gap:4px}
}

.planner .plan-mode-item{min-height:44px}
.planner .pr-option:focus-visible{outline:3px solid var(--he-color-caution)}
@media(max-width:360px){
  .planner .plan-mode-row{gap:2px;padding:6px}
  .planner .plan-mode-item{font-size:12px}
  .planner .plan-result{padding:8px}
}
</style>
