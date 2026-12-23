<!-- 行程旧入口重定向（pages/trips/trips.vue）
  职责：v0.4 起「行程」并入路线页（路线库 / 我的路线 / 行程），旧路径立即 redirectTo 到 /pages/routes/routes?tab=trips，
  避免历史链接或小程序旧页面栈死链；不承载业务逻辑。 -->
<template>
  <view class="trip-redirect">
    <text class="trip-redirect-text">正在前往「路线 → 行程」…</text>
  </view>
</template>

<script setup lang="ts">
import { onLoad } from '@dcloudio/uni-app';

onLoad(() => {
  // H5 使用 hash 路由；其他端 redirectTo 带 query 同样到达路线页行程分段
  uni.redirectTo({
    url: '/pages/routes/routes?tab=trips',
    fail: () => {
      uni.reLaunch({ url: '/pages/routes/routes?tab=trips' });
    },
  });
});
</script>

<style scoped>
.trip-redirect { min-height: 60vh; display: flex; align-items: center; justify-content: center; padding: 24px; }
.trip-redirect-text { font-size: 14px; font-weight: 700; color: var(--he-color-muted); }
</style>
