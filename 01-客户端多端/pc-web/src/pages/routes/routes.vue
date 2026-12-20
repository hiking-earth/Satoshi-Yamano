<!-- 路线库页面（pages/routes/routes.vue）
  职责：按七类户外运动筛选路线，展示难度/风险/季节/来源摘要，点击进入路线详情；
  多端统一（H5 / App / 微信小程序）。 -->
<template>
  <view class="app-page">
    <view class="star-layer"></view>
    <view class="page-body">
      <AppNav active="routes" :version="version" />
      <view class="hero">
        <view class="hero-title">路线库 · 七类户外运动示例档案</view>
        <view class="hero-desc">每条路线包含难度、风险等级、补给与撤离线、来源与不确定项。示例数据仅用于 MVP 演示，真实出行前请以属地管理方与气象部门公告为准。</view>
        <view class="chip-row" style="margin-top: 10px">
          <view v-for="type in types" :key="type" class="option-chip" :class="{ on: filter === type }" @click="filter = type">
            <text>{{ type }}</text>
          </view>
        </view>
      </view>

      <view v-if="error" class="notice danger">{{ error }}</view>

      <view class="stack">
        <view
          v-for="route in filtered"
          :key="route.id"
          class="list-card"
          @click="openDetail(route.id)"
        >
          <view class="row">
            <text class="he-chip accent">{{ route.type }}</text>
            <text class="he-chip">{{ route.region }}</text>
            <text class="he-chip" :class="riskClass(route.riskLevel)">风险 {{ route.riskLevel }}</text>
            <text class="he-chip info">{{ route.difficulty }}</text>
          </view>
          <view class="option-name">{{ route.name }}</view>
          <view class="small muted">{{ route.summary }}</view>
          <view class="row" style="margin-top: 6px">
            <text class="tiny muted">{{ route.distanceKm }} km · 爬升 {{ route.ascentM }} m · 约 {{ route.durationHours }} h · 最佳季节 {{ route.bestSeasons.join('/') }}</text>
            <text class="link-text">查看详情 ›</text>
          </view>
        </view>
        <view v-if="!filtered.length && !error" class="empty-box">{{ loading ? '加载中…' : '该类型暂无路线数据' }}</view>
      </view>
      <view style="height: 24px"></view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import AppNav from '@/components/AppNav.vue';
import { getMeta, listRoutes } from '@/api';
import type { Route } from '@/types';

const version = ref('v0.0.3');
const routes = ref<Route[]>([]);
const filter = ref('全部');
const loading = ref(true);
const error = ref('');
const types = ['全部', '徒步登山', '越野跑', '骑行', '滑雪', '自驾', '攀岩', '水上'];

const filtered = computed(() => routes.value.filter((route) => filter.value === '全部' || route.type === filter.value));

function riskClass(level: string) {
  return level === '高' ? 'danger' : level === '中' ? 'warn' : 'accent';
}

function openDetail(id: string) {
  uni.navigateTo({ url: `/pages/route/detail?id=${id}` });
}

onMounted(async () => {
  try {
    const [meta, data] = await Promise.all([getMeta(), listRoutes()]);
    version.value = meta.version;
    routes.value = data.routes;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '路线库加载失败';
  } finally {
    loading.value = false;
  }
});
</script>
