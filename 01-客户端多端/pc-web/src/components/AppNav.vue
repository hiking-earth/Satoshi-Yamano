<!-- 顶部品牌与多端导航（components/AppNav.vue）
  职责：展示山野智途品牌标识、统一版本号与多端标签，并提供地球/规划/路线/装备/足垫/行程/我的导航；
  使用 uni-app 官方组件库 uni-ui 的 uni-icons 图标，风格沿用旧版徒步地球顶栏。 -->
<template>
  <view class="app-nav">
    <view class="nav-top">
      <view class="brand-box">
        <view class="brand-mark">
          <UniIcons type="map" size="22" color="#b8f36b" />
        </view>
        <view>
          <view class="brand-name">山野智途</view>
          <view class="brand-sub">AI 路线规划与装备智能匹配平台 · 3D 地球</view>
        </view>
      </view>
      <view class="nav-pills">
        <text class="pill">{{ version || 'v0.0.2' }}</text>
        <text class="pill warn">测试版</text>
        <text class="pill">{{ platformLabel }}</text>
      </view>
    </view>

    <scroll-view class="nav-scroll" scroll-x :show-scrollbar="false">
      <view class="nav-row">
        <view
          v-for="item in tabs"
          :key="item.key"
          class="nav-item"
          :class="{ on: active === item.key }"
          @click="go(item)"
        >
          <UniIcons :type="item.icon" size="15" :color="active === item.key ? '#061006' : '#a7b5aa'" />
          <text>{{ item.label }}</text>
        </view>
      </view>
    </scroll-view>
  </view>
</template>

<script setup lang="ts">
import { computed } from 'vue';
// @ts-ignore uni-ui 单文件组件由 uni-app 编译器解析
import UniIcons from '@dcloudio/uni-ui/lib/uni-icons/uni-icons.vue';
import { detectPlatform, PLATFORM_LABELS } from '@/config/platforms';

interface NavItem { key: string; label: string; icon: string; url: string }

const props = defineProps<{ active: string; version?: string }>();
const platformLabel = computed(() => PLATFORM_LABELS[detectPlatform()] || 'H5 / PC Web');

const tabs: NavItem[] = [
  { key: 'index', label: '地球', icon: 'map', url: '/pages/index/index' },
  { key: 'plan', label: '规划', icon: 'paperplane', url: '/pages/plan/plan' },
  { key: 'routes', label: '路线库', icon: 'map-pin', url: '/pages/routes/routes' },
  { key: 'gear', label: '装备账本', icon: 'gear', url: '/pages/gear/gear' },
  { key: 'insole', label: '足垫数据', icon: 'heart', url: '/pages/insole/insole' },
  { key: 'trips', label: '行程报告', icon: 'flag', url: '/pages/trips/trips' },
  { key: 'account', label: '账号与多端', icon: 'person', url: '/pages/account/account' },
];

/** 顶部一级导航切换（reLaunch 清空页面栈，避免返回重复页）。 */
function go(item: NavItem) {
  if (item.key === props.active) return;
  uni.reLaunch({ url: item.url });
}
</script>
