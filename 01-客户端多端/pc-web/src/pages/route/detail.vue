<!-- 路线详情页（pages/route/detail.vue）
  职责：展示单条路线的指标、海拔剖面柱状图、风险点、补给/撤离线、装备需求、救援信息与数据来源/不确定项；
  可带路线条件跳转规划页。 -->
<template>
  <view class="app-page">
    <view class="star-layer"></view>
    <view class="page-body">
      <AppNav active="routes" :version="version" />

      <view v-if="error" class="notice danger">{{ error }}</view>
      <view v-else-if="!route" class="empty-box">正在加载路线详情…</view>

      <view v-else class="stack">
        <view class="hero">
          <view class="row">
            <text class="he-chip accent">{{ route.type }}</text>
            <text class="he-chip">{{ route.region }}</text>
            <text class="he-chip" :class="riskClass(route.riskLevel)">风险 {{ route.riskLevel }}</text>
          </view>
          <view class="hero-title" style="margin-top: 8px">{{ route.name }}</view>
          <view class="hero-desc">{{ route.summary }}</view>
        </view>

        <view class="he-card">
          <view class="section-title">路线指标</view>
          <view class="metric-grid">
            <view class="metric"><view class="label">里程</view><view class="value">{{ route.distanceKm }}<text class="unit">km</text></view></view>
            <view class="metric"><view class="label">累计爬升</view><view class="value">{{ route.ascentM }}<text class="unit">m</text></view></view>
            <view class="metric"><view class="label">预计耗时</view><view class="value">{{ route.durationHours }}<text class="unit">h</text></view></view>
            <view class="metric"><view class="label">风险等级</view><view class="value" style="font-size: 16px">{{ route.riskLevel }} · {{ route.difficulty }}</view></view>
            <view class="metric"><view class="label">负重方式</view><view class="value" style="font-size: 16px">{{ route.packStyle }}</view></view>
            <view class="metric"><view class="label">信号覆盖</view><view class="value" style="font-size: 16px">{{ route.signal }}</view></view>
            <view class="metric"><view class="label">最佳季节</view><view class="value" style="font-size: 15px">{{ route.bestSeasons.join(' / ') }}</view></view>
            <view class="metric"><view class="label">置信度</view><view class="value" style="font-size: 16px">{{ route.confidence }}</view></view>
          </view>

          <view v-if="elevBars.length" style="margin-top: 12px">
            <view class="small muted">海拔剖面（{{ elevMin }}–{{ elevMax }} m）</view>
            <view class="elev-bars">
              <view v-for="(bar, index) in elevBars" :key="index" class="elev-bar" :style="{ height: bar + '%' }"></view>
            </view>
            <view class="elev-axis"><text>0 km</text><text>{{ route.distanceKm }} km</text></view>
          </view>
        </view>

        <view class="he-card">
          <view class="section-title">风险与准入</view>
          <view class="notice warn">{{ route.riskPoints.join('；') }}</view>
          <view class="kv-row"><text class="kv-key">准入核验</text><text class="kv-val">{{ route.permit }}</text></view>
          <view class="kv-row"><text class="kv-key">补给点</text><text class="kv-val">{{ route.supplies.join('；') }}</text></view>
          <view class="kv-row"><text class="kv-key">撤离线</text><text class="kv-val">{{ route.exits.join('；') }}</text></view>
          <view class="kv-row"><text class="kv-key">最近救援</text><text class="kv-val">{{ route.rescue.name }} · {{ route.rescue.phone }}</text></view>
          <view class="kv-row"><text class="kv-key">装备需求</text><text class="kv-val">{{ route.gearNeeds.join('、') }}</text></view>
        </view>

        <view class="he-card">
          <view class="section-title">数据来源与边界</view>
          <view class="notice info">
            来源：{{ route.source.label }}{{ route.source.url ? `（${route.source.url}）` : '' }} · 核验日期 {{ route.source.checkedAt }} · 更新 {{ route.updatedAt }}
            <view v-if="route.uncertainty.length" style="margin-top: 4px">不确定项：{{ route.uncertainty.join('；') }}</view>
          </view>
          <view class="row" style="margin-top: 10px">
            <button class="he-btn" @click="goPlan">用此路线生成规划</button>
            <button class="he-btn ghost" @click="goBack">返回</button>
          </view>
        </view>
      </view>
      <view style="height: 24px"></view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { onLoad } from '@dcloudio/uni-app';
import AppNav from '@/components/AppNav.vue';
import { getMeta, getRoute } from '@/api';
import type { Route } from '@/types';

const version = ref('v0.0.2');
const route = ref<Route | null>(null);
const error = ref('');

const elevBars = computed(() => {
  const profile = route.value?.elevationProfile || [];
  if (!profile.length) return [];
  const elevs = profile.map((point) => point.elev);
  const min = Math.min(...elevs);
  const max = Math.max(...elevs);
  const span = max - min || 1;
  return profile.map((point) => Math.max(12, Math.round(((point.elev - min) / span) * 88 + 12)));
});
const elevMin = computed(() => Math.min(...(route.value?.elevationProfile || [{ elev: 0 }]).map((p) => p.elev)));
const elevMax = computed(() => Math.max(...(route.value?.elevationProfile || [{ elev: 0 }]).map((p) => p.elev)));

function riskClass(level: string) {
  return level === '高' ? 'danger' : level === '中' ? 'warn' : 'accent';
}

function goPlan() {
  const current = route.value;
  if (!current) return;
  uni.navigateTo({ url: `/pages/plan/plan?routeName=${encodeURIComponent(current.name)}&activity=${encodeURIComponent(current.type)}&region=${encodeURIComponent(current.region)}` });
}

function goBack() {
  uni.navigateBack({ fail: () => uni.reLaunch({ url: '/pages/routes/routes' }) });
}

onLoad(async (query) => {
  const id = String(query?.id || '');
  if (!id) { error.value = '缺少路线编号'; return; }
  try {
    const [meta, data] = await Promise.all([getMeta(), getRoute(id)]);
    version.value = meta.version;
    route.value = data.route;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '路线详情加载失败';
  }
});
</script>
