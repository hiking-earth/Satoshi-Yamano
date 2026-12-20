<!-- 足垫数据页面（pages/insole/insole.vue）
  职责：演示智能足垫特征帧协议（insole-feature-frame-v1）与指标解算：步数、步频、左右平衡指数 BI、
  足底四区压力、触地时间、落地冲击与后程步频变化提示；全程显著声明非医疗器械、当前为模拟数据。 -->
<template>
  <view class="app-page">
    <view class="star-layer"></view>
    <view class="page-body">
      <AppNav active="insole" :version="version" />

      <view class="hero">
        <view class="hero-title">智能足垫 · 足部感知数据页（MVP 演示）</view>
        <view class="hero-desc">
          按“鞋垫采集与缓存 — BLE 传输 — 端侧解算”的分体式思路，当前先打通特征帧协议与指标解算，后续接入真实硬件即可复用同一数据管线。
        </view>
        <view class="notice warn" style="margin-top: 10px">
          边界声明：智能足垫是运动辅助与安全提示硬件，不是医疗器械，不用于疾病的诊断、治疗、监护或预防；当前数据为确定性模拟的特征帧，用于产品演示与算法回归，不代表真实硬件实测。
        </view>
        <view class="row" style="margin-top: 10px">
          <button class="he-btn" :disabled="busy" @click="simulate('walk', 600)">{{ busy ? '解算中…' : '模拟一次 10 分钟徒步' }}</button>
          <button class="he-btn ghost" :disabled="busy" @click="simulate('run', 900)">模拟一次 15 分钟越野跑</button>
          <button class="he-btn ghost" :disabled="busy" @click="simulate('walk', 1200)">模拟 20 分钟长距离徒步</button>
        </view>
        <view v-if="error" class="error-text" style="margin-top: 6px">{{ error }}</view>
      </view>

      <view v-if="current" class="he-card">
        <view class="row-between">
          <view class="section-title" style="margin-bottom: 0">本次记录：{{ current.name }}</view>
          <text class="he-chip accent">{{ current.activity === 'run' ? '越野跑' : '徒步' }} · 特征帧 {{ current.metrics.frames }} 帧 · {{ current.metrics.durationSec }} 秒</text>
        </view>

        <view class="metric-grid three" style="margin-top: 10px">
          <view class="metric"><view class="label">步数</view><view class="value">{{ current.metrics.steps }}<text class="unit">步</text></view></view>
          <view class="metric"><view class="label">平均步频</view><view class="value">{{ current.metrics.avgCadence }}<text class="unit">步/分</text></view></view>
          <view class="metric"><view class="label">左右平衡指数 BI</view><view class="value" :style="{ color: Math.abs(current.metrics.balanceIndex) >= 0.1 ? '#ffd166' : '#b8f36b' }">{{ current.metrics.balanceIndex }}</view></view>
          <view class="metric"><view class="label">平均触地时间</view><view class="value">{{ current.metrics.avgContactMs }}<text class="unit">ms</text></view></view>
          <view class="metric"><view class="label">峰值落地冲击</view><view class="value">{{ current.metrics.peakImpactG }}<text class="unit">g</text></view></view>
          <view class="metric"><view class="label">后半程步频变化</view><view class="value" :style="{ color: current.metrics.cadenceChangePct <= -5 ? '#ffd166' : '#b8f36b' }">{{ current.metrics.cadenceChangePct }}<text class="unit">%</text></view></view>
        </view>

        <view class="metric-grid two" style="margin-top: 12px">
          <view>
            <view class="section-title" style="font-size: 13px">左右负荷占比</view>
            <view class="balance-bar">
              <view class="balance-left" :style="{ width: current.metrics.loadShare.left + '%' }"></view>
              <view class="balance-right" :style="{ width: current.metrics.loadShare.right + '%' }"></view>
            </view>
            <view class="row small">
              <text style="color: #b8f36b">左 {{ current.metrics.loadShare.left }}%</text>
              <text style="color: #65c7ff">右 {{ current.metrics.loadShare.right }}%</text>
            </view>
            <view class="tiny muted" style="margin-top: 4px">BI = (L − R) / (L + R)，接近 0 表示左右相对均衡；仅呈现趋势与提示，不设“正常值”诊断结论。</view>
          </view>
          <view>
            <view class="section-title" style="font-size: 13px">足底压力分区（相对值）</view>
            <view class="stack">
              <view v-for="zone in current.metrics.pressureByZone" :key="zone.zone">
                <view class="row-between tiny muted"><text>{{ zone.label }}</text><text>左 {{ zone.leftAvg }} · 右 {{ zone.rightAvg }}</text></view>
                <view class="zone-bar">
                  <view class="l" :style="{ width: zonePercent(zone.leftAvg) + '%' }"></view>
                  <view class="r" :style="{ width: zonePercent(zone.rightAvg) + '%' }"></view>
                </view>
              </view>
            </view>
          </view>
        </view>

        <view class="notice info" style="margin-top: 10px">
          <view style="font-weight: 700; margin-bottom: 4px">趋势提示（提示性措辞，不作诊断）</view>
          <view v-for="hint in current.metrics.hints" :key="hint" class="bullet-item">· {{ hint }}</view>
        </view>
        <view class="tiny muted" style="margin-top: 6px">置信度：{{ current.metrics.confidence }} · 协议：{{ current.metrics.protocol }} · {{ current.metrics.disclaimer }}</view>
      </view>

      <view class="he-card">
        <view class="section-title">历史记录</view>
        <view v-if="!sessions.length" class="empty-box">暂无足垫记录。点击上方按钮生成一次模拟记录，后续版本将接入真实鞋垫 BLE 特征帧。</view>
        <view v-else class="stack">
          <view
            v-for="session in sessions"
            :key="session.id"
            class="day-row"
            :class="{ target: current && current.id === session.id }"
            @click="current = session"
          >
            <text>{{ (session.createdAt || '').slice(0, 10) }}</text>
            <text>{{ session.name }} · 步数 {{ session.metrics.steps }} · 步频 {{ session.metrics.avgCadence }} · BI {{ session.metrics.balanceIndex }}</text>
            <text class="tiny muted">{{ session.source === 'simulated' ? '模拟' : '帧数据' }}</text>
          </view>
        </view>
      </view>
      <view style="height: 24px"></view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import AppNav from '@/components/AppNav.vue';
import { getMeta, listInsole, simulateInsole } from '@/api';
import type { InsoleSession } from '@/types';

const version = ref('v0.0.3');
const sessions = ref<InsoleSession[]>([]);
const current = ref<InsoleSession | null>(null);
const busy = ref(false);
const error = ref('');

/** 压力分区条形相对比例：以本次所有分区的最大值归一化，方便比较左右与前后掌。 */
const maxZone = computed(() => {
  const metrics = current.value?.metrics;
  if (!metrics) return 1;
  const values = metrics.pressureByZone.flatMap((zone) => [zone.leftAvg, zone.rightAvg]);
  return Math.max(1, ...values);
});

function zonePercent(value: number) {
  return Math.max(2, Math.round((value / maxZone.value) * 100));
}

async function load() {
  try {
    const result = await listInsole();
    sessions.value = result.items;
    if (result.items.length && !current.value) current.value = result.items[0];
  } catch (err) {
    error.value = err instanceof Error ? err.message : '足垫记录加载失败';
  }
}

async function simulate(activity: 'walk' | 'run', durationSec: number) {
  busy.value = true;
  error.value = '';
  try {
    const result = await simulateInsole(activity, durationSec);
    current.value = result.session;
    sessions.value = [result.session, ...sessions.value];
  } catch (err) {
    error.value = err instanceof Error ? err.message : '模拟失败';
  } finally {
    busy.value = false;
  }
}

onMounted(async () => {
  try {
    const meta = await getMeta();
    version.value = meta.version;
  } catch { /* 保留默认版本 */ }
  await load();
});
</script>
