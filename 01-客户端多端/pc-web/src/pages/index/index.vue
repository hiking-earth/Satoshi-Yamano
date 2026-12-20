<!-- 3D 地球首页（pages/index/index.vue）
  职责：山野智途的视觉核心与默认入口——沿用徒步地球的深空地球风格，渲染可拖拽/缩放的 3D 地球与路线锚点；
  点击地球锚点或路线标签切换路线，展示摘要并可进入规划或路线详情；下方提供多端功能快捷入口。 -->
<template>
  <view class="app-page index-shell">
    <view class="star-layer"></view>
    <view class="page-body">
      <AppNav active="index" :version="version" />

      <view class="index-globe">
        <view class="globe-tag">
          <view class="dot"></view>
          <text>3D 地球 · 拖拽旋转 · 双指/滚轮缩放 · 点击锚点选路线</text>
        </view>
        <ExploreGlobe :routes="globeRoutes" :selected-id="selectedId" @select="onSelect" />
      </view>

      <view class="home-panel glass-panel">
        <scroll-view class="index-route-scroll" scroll-x :show-scrollbar="false">
          <view
            v-for="item in routes"
            :key="item.id"
            class="index-route-pill"
            :class="{ on: item.id === selectedId }"
            @click="selectedId = item.id"
          >
            <text>{{ item.name }}</text>
          </view>
        </scroll-view>

        <view v-if="selectedRoute">
          <view class="row">
            <text class="he-chip accent">{{ selectedRoute.type }}</text>
            <text class="he-chip">{{ selectedRoute.region }}</text>
            <text class="he-chip" :class="riskClass(selectedRoute.riskLevel)">风险 {{ selectedRoute.riskLevel }}</text>
            <text class="he-chip info">难度 {{ selectedRoute.difficulty }}</text>
          </view>
          <view class="route-hero-name">{{ selectedRoute.name }}</view>
          <view class="route-hero-summary">{{ selectedRoute.summary }}</view>

          <view class="metric-grid" style="margin-top: 10px">
            <view class="metric"><view class="label">里程</view><view class="value">{{ selectedRoute.distanceKm }}<text class="unit">km</text></view></view>
            <view class="metric"><view class="label">累计爬升</view><view class="value">{{ selectedRoute.ascentM }}<text class="unit">m</text></view></view>
            <view class="metric"><view class="label">预计耗时</view><view class="value">{{ selectedRoute.durationHours }}<text class="unit">h</text></view></view>
            <view class="metric"><view class="label">最佳季节</view><view class="value" style="font-size: 15px">{{ selectedRoute.bestSeasons.join(' / ') }}</view></view>
          </view>

          <view class="row" style="margin-top: 12px">
            <button class="he-btn" @click="goPlan">
              <UniIcons type="paperplane" size="15" color="#061006" />
              <text>用此路线生成方案</text>
            </button>
            <button class="he-btn ghost" @click="goDetail">查看路线详情</button>
          </view>
          <view class="tiny muted" style="margin-top: 8px">
            数据来源：{{ selectedRoute.source.label }} · 核验 {{ selectedRoute.source.checkedAt }} · 更新 {{ selectedRoute.updatedAt }} · 置信度 {{ selectedRoute.confidence }}
          </view>
        </view>
        <view v-else class="empty-box">{{ loading ? '正在加载路线档案…' : error || '暂无路线数据' }}</view>

        <view class="quick-grid">
          <view v-for="entry in quickEntries" :key="entry.url" class="quick-item" @click="navTo(entry.url)">
            <UniIcons :type="entry.icon" size="16" color="#b8f36b" />
            <text>{{ entry.label }}</text>
          </view>
        </view>

        <view class="notice" style="margin-top: 10px">
          <text>边界声明：山野智途是出行规划与安全辅助工具，不是导航、专业向导或救援机构；智能足垫不是医疗器械。路线开放状态、天气与风险信息请出发前向属地管理方、景区和气象部门复核。</text>
        </view>
      </view>
      <view style="height: 24px"></view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import { onShow } from '@dcloudio/uni-app';
import AppNav from '@/components/AppNav.vue';
import ExploreGlobe from '@/components/globe/ExploreGlobe.vue';
import { getMeta, listRoutes } from '@/api';
import type { Route } from '@/types';

const version = ref('v0.0.2');
const routes = ref<Route[]>([]);
const selectedId = ref('');
const loading = ref(true);
const error = ref('');

const quickEntries = [
  { label: '路线规划', icon: 'paperplane', url: '/pages/plan/plan' },
  { label: '路线库', icon: 'map-pin', url: '/pages/routes/routes' },
  { label: '装备账本', icon: 'gear', url: '/pages/gear/gear' },
  { label: '足垫数据', icon: 'heart', url: '/pages/insole/insole' },
  { label: '行程复盘', icon: 'flag', url: '/pages/trips/trips' },
  { label: '账号与多端', icon: 'person', url: '/pages/account/account' },
];

// 旧版 ExploreGlobe 使用 [经度, 纬度] 顺序，这里把后端 {lat, lon} 转换后传入。
const globeRoutes = computed(() => routes.value.map((route) => ({
  id: route.id,
  center: [route.center.lon, route.center.lat] as [number, number],
  risk: route.riskLevel,
})));

const selectedRoute = computed(() => routes.value.find((route) => route.id === selectedId.value) || null);

function riskClass(level: string) {
  return level === '高' ? 'danger' : level === '中' ? 'warn' : 'accent';
}

function onSelect(id: string) {
  if (id) selectedId.value = id;
}

function goPlan() {
  const route = selectedRoute.value;
  if (!route) return;
  const query = `routeName=${encodeURIComponent(route.name)}&activity=${encodeURIComponent(route.type)}&region=${encodeURIComponent(route.region)}`;
  uni.navigateTo({ url: `/pages/plan/plan?${query}` });
}

function goDetail() {
  if (!selectedRoute.value) return;
  uni.navigateTo({ url: `/pages/route/detail?id=${selectedRoute.value.id}` });
}

function navTo(url: string) {
  uni.navigateTo({ url });
}

async function load() {
  try {
    const [meta, data] = await Promise.all([getMeta(), listRoutes()]);
    version.value = meta.version;
    routes.value = data.routes;
    if (!selectedId.value && data.routes.length) selectedId.value = data.routes[0].id;
  } catch (err) {
    error.value = err instanceof Error ? err.message : '首页加载失败';
  } finally {
    loading.value = false;
  }
}

onMounted(load);
onShow(() => { if (!routes.value.length) void load(); });
</script>
