<!-- 地球首页（pages/index/index.vue · v0.4「地球即入口」）
  职责：上半/左侧 MapStage（3D 可旋转扁平地球 ↔ 连续放大为 2D 主题化示意街道图，点锚点触发落地镜头与落点卡），
  下半/右侧 AgentPanel（山野搭子 · AI 路线助手：文字/语音输入、拍照识别装备、路线/装备/方案推荐卡与地图联动）。
  说明：已移除地球下方静态路线名胶囊、示例与推荐路线卡；初始只在地球上打点，不显示任何静态路线名文字。
  接口：GET /api/meta、GET /api/routes、POST /api/agent/chat（AgentPanel 内部）、GET /api/agent/messages。 -->
<template>
  <PageShell fluid active="index" :version="version">
    <view class="earth-layout" :class="{ mobile: isMobile }">
      <view class="earth-stage-col">
        <view class="earth-stage">
          <MapStage ref="stageRef" :markers="markers" :selected-id="selectedId" @select="onSelect" />
        </view>
      </view>
      <view class="earth-agent-col">
        <AgentPanel :agent-info="agentInfo" @locate="onLocate" @results="onResults" />
      </view>
    </view>
  </PageShell>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
import PageShell from '@/components/ui/PageShell.vue';
import MapStage from '@/components/map/MapStage.vue';
import AgentPanel from '@/components/agent/AgentPanel.vue';
import { getMeta, listRoutes } from '@/api';
import type { StreetMarker } from '@/components/map/street-canvas';
import type { AgentRecommendationRoute, AgentRecommendations, AgentMapFocus, Meta, Route } from '@/types';

const version = ref('v0.0.3');
const routes = ref<Route[]>([]);
const recommended = ref<AgentRecommendationRoute[]>([]);
const selectedId = ref('');
const focusId = ref('');
const agentInfo = ref<Record<string, unknown>>({});
const stageRef = ref<{ focusRoute?: (t: { routeId: string; name: string; score?: number; lat: number; lon: number }) => void; setCenter?: (lon: number, lat: number) => void; getState?: () => { mode: string } } | null>(null);

const isMobile = ref(uni.getWindowInfo().windowWidth <= 900);
function syncLayout(): void { isMobile.value = uni.getWindowInfo().windowWidth <= 900; }

/** 地图锚点：Agent 推荐（置顶，带评分） + 路线库其余路线（去重） */
const markers = computed<StreetMarker[]>(() => {
  const list: StreetMarker[] = [];
  const seen = new Set<string>();
  for (const item of recommended.value) {
    if (item.inLibrary && item.lat !== null && item.lon !== null) {
      list.push({ id: item.routeId, name: item.name, lat: item.lat as number, lon: item.lon as number, score: item.score, selected: item.routeId === selectedId.value });
      seen.add(item.routeId);
    }
  }
  for (const route of routes.value) {
    if (seen.has(route.id)) continue;
    list.push({ id: route.id, name: route.name, lat: route.center.lat, lon: route.center.lon, selected: route.id === selectedId.value });
  }
  return list;
});

function onSelect(id: string): void {
  if (id) selectedId.value = id;
}

/** 路线卡「在地球上查看」：触发 MapStage 落地镜头 flyTo */
function onLocate(route: AgentRecommendationRoute): void {
  if (route.lat === null || route.lon === null) return;
  selectedId.value = route.routeId;
  stageRef.value?.focusRoute?.({ routeId: route.routeId, name: route.name, score: route.score, lat: route.lat, lon: route.lon });
}

/** Agent 返回结构化路线推荐：更新打点、选中第一条并把地球/地图视野移到该点 */
function onResults(payload: { routes: AgentRecommendationRoute[]; mapFocus?: AgentMapFocus | null }): void {
  recommended.value = payload.routes || [];
  const first = recommended.value.find((item) => item.inLibrary && item.lat !== null && item.lon !== null);
  if (first && first.lat !== null && first.lon !== null) {
    selectedId.value = first.routeId;
    nextTick(() => { stageRef.value?.setCenter?.(first.lon as number, first.lat as number); });
  }
}

let loadedOnce = false;
async function load(): Promise<void> {
  try {
    const [meta, data] = await Promise.all([getMeta(), listRoutes()]);
    version.value = meta.version;
    routes.value = data.routes || [];
    agentInfo.value = (meta.agent as Record<string, unknown>) || {};
    loadedOnce = true;
    if (focusId.value) {
      const target = routes.value.find((route) => route.id === focusId.value);
      if (target) {
        selectedId.value = target.id;
        focusId.value = '';
        nextTick(() => { stageRef.value?.focusRoute?.({ routeId: target.id, name: target.name, lat: target.center.lat, lon: target.center.lon }); });
      }
    }
  } catch {
    // 首页地图数据失败时仍保留 Agent 对话可用；下次 onShow 重试
  }
}

onLoad((options: Record<string, string> | undefined) => {
  if (options?.focusRouteId) focusId.value = options.focusRouteId;
});
onMounted(() => {
  syncLayout();
  uni.onWindowResize(syncLayout);
  void load();
});
onShow(() => {
  if (loadedOnce && !routes.value.length) void load();
});
onUnmounted(() => uni.offWindowResize(syncLayout));
void (null as unknown as AgentRecommendations);
</script>

<style scoped>
.earth-layout {
  display: grid; grid-template-columns: minmax(0, 1fr) 420px; gap: 16px;
  max-width: 1480px; margin: 0 auto; padding: 0 24px 24px; height: calc(100vh - 92px); min-height: 560px; box-sizing: border-box;
}
.earth-stage-col { min-width: 0; min-height: 0; }
.earth-stage { width: 100%; height: 100%; }
.earth-agent-col { min-height: 0; min-width: 0; height: 100%; }
.earth-layout.mobile {
  /* 移动端：顶部品牌栏 + 底部悬浮导航之间固定一屏。
     高度用 100dvh 扣除外壳顶部安全区/底部安全区与导航预留（80px = 悬浮导航 64 + 下边距 10 + 间隙 6），
     避免 iOS Safari 地址栏折叠时 100vh 偏大导致底栏悬空或内容被工具栏截断。 */
  display: flex; flex-direction: column; gap: 10px;
  height: calc(100dvh - 58px - var(--syz-safe-top) - var(--syz-safe-bottom));
  min-height: 480px;
  padding: 4px 10px 80px; box-sizing: border-box; overflow: hidden;
}
.earth-layout.mobile .earth-stage { height: clamp(180px, 28dvh, 240px); min-height: 0; flex: none; }
.earth-layout.mobile .earth-agent-col { flex: 1; min-height: 0; height: auto; }
@media (max-width: 1100px) and (min-width: 901px) {
  .earth-layout { grid-template-columns: minmax(0, 1fr) 360px; padding: 0 14px 14px; gap: 12px; }
}
</style>
