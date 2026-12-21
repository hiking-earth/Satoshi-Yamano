<!-- 未知路由兜底页（pages/not-found/index.vue）
  职责：H5 未知 hash 经 services/route-guard.ts 以 replace 进入本页；保留公共导航 PageShell/AppNav，
  展示原始输入路径（query 中的 from），提供「返回首页」「进入路线库」两个入口；
  不吞接口错误、不替代「路线不存在或已下线」的路线详情空态，也不阻挡浏览器后退。 -->
<template>
  <PageShell active="" :version="version">
    <PageHeader
      icon="info"
      eyebrow="404 / NOT FOUND"
      title="页面不存在"
      desc="这个地址没有对应的页面，可能是链接输入有误、旧链接已失效或页面已迁移。你可以返回首页，或进入路线库继续浏览示例路线。"
    >
      <template #actions>
        <AppButton variant="primary" size="md" icon="home" @click="goHome">返回首页</AppButton>
        <AppButton variant="ghost" size="md" icon="map-pin" @click="goRoutes">进入路线库</AppButton>
      </template>
    </PageHeader>

    <AppCard class="not-found-card">
      <SectionTitle icon="help" title="找不到这个地址" size="sm" />
      <KeyValueRow label="请求路径" :value="fromPath || '—'" mono />
      <KeyValueRow label="处理方式" value="已保留浏览器历史记录；可点击上方按钮或使用浏览器后退返回上一页。" />
      <view class="not-found-actions">
        <AppButton variant="primary" size="lg" icon="home" @click="goHome">返回首页</AppButton>
        <AppButton variant="ghost" size="lg" icon="map-pin" @click="goRoutes">进入路线库</AppButton>
      </view>
      <AppNotice tone="info" text="提示：站内页面地址均为 #/pages/… 形式；若你是从旧版本链接或第三方收藏进入，请从首页重新选择功能。" />
    </AppCard>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { onLoad } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import PageHeader from '@/components/ui/PageHeader.vue';
import SectionTitle from '@/components/ui/SectionTitle.vue';
import AppCard from '@/components/ui/AppCard.vue';
import AppButton from '@/components/ui/AppButton.vue';
import AppNotice from '@/components/ui/AppNotice.vue';
import KeyValueRow from '@/components/ui/KeyValueRow.vue';
import { relaunchGuard } from '@/services/nav';

const version = ref('v0.0.3');
const fromPath = ref('');

/** 安全解码 from 参数（兼容编码一次或两次的旧链接） */
function decodeFrom(raw: unknown): string {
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

onLoad((query) => {
  fromPath.value = decodeFrom(query?.from || '');
});

function goHome(): void {
  relaunchGuard('/pages/index/index');
}

function goRoutes(): void {
  relaunchGuard('/pages/routes/routes');
}
</script>

<style scoped>
.not-found-card {
  max-width: 760px;
  margin: 0 auto;
}
.not-found-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin: 14px 0;
}
</style>
