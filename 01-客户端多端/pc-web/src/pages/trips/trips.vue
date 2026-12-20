<!-- 行程与报告页面（pages/trips/trips.vue）
  职责：管理由规划页保存的行程；补充实际里程/爬升/耗时、足部舒适度与问题反馈，生成计划 vs 实际复盘报告；
  支持删除行程。报告仅作个人复盘参考，不构成安全承诺或医疗建议。 -->
<template>
  <view class="app-page">
    <view class="star-layer"></view>
    <view class="page-body">
      <AppNav active="trips" :version="version" />

      <view class="hero">
        <view class="hero-title">行程与出行复盘</view>
        <view class="hero-desc">出发前在规划页“保存为行程”，回来后补充实际里程、爬升、耗时与足部/装备感受，系统自动对比计划与实际并给出下次改进建议。</view>
      </view>

      <view v-if="error" class="notice danger">{{ error }}</view>

      <view v-if="!trips.length" class="empty-box">
        还没有保存的行程。请先到「规划」页生成方案并点击「保存为行程」。
      </view>

      <view v-else class="stack">
        <view class="stack">
          <view
            v-for="trip in trips"
            :key="trip.id"
            class="list-card"
            :class="{ selected: current && current.id === trip.id }"
            @click="selectTrip(trip)"
          >
            <view class="row">
              <text class="he-chip" :class="trip.status === 'completed' ? 'accent' : 'warn'">{{ trip.status === 'completed' ? '已完成' : '计划中' }}</text>
              <text v-if="trip.role" class="he-chip">{{ trip.role }}</text>
              <text class="tiny muted">{{ trip.date || '日期待定' }}</text>
            </view>
            <view class="option-name">{{ trip.title }}</view>
            <view class="tiny muted">计划：{{ trip.plan.distanceKm }} km · 爬升 {{ trip.plan.ascentM }} m · 约 {{ trip.plan.durationHours }} h · {{ trip.plan.difficulty }}</view>
          </view>
        </view>

        <view v-if="current" class="he-card">
          <view class="row-between">
            <view class="section-title" style="margin-bottom: 0">{{ current.title }}</view>
            <button class="he-btn danger small" @click="remove(current.id)">删除</button>
          </view>
          <view class="kv-row"><text class="kv-key">路线</text><text class="kv-val">{{ current.routeName || '—' }}</text></view>
          <view class="kv-row"><text class="kv-key">计划</text><text class="kv-val">{{ current.plan.distanceKm }} km / 爬升 {{ current.plan.ascentM }} m / 约 {{ current.plan.durationHours }} h / {{ current.plan.difficulty }}</text></view>
          <view class="kv-row"><text class="kv-key">出发日期</text><text class="kv-val">{{ current.date || '待定' }}</text></view>

          <view class="section-title" style="margin-top: 12px">补充实际数据</view>
          <view class="metric-grid three">
            <view class="field" style="margin-top: 0"><text class="field-label">实际里程（km）</text><input v-model="edit.actualDistanceKm" class="he-input" type="digit" /></view>
            <view class="field" style="margin-top: 0"><text class="field-label">实际爬升（m）</text><input v-model="edit.actualAscentM" class="he-input" type="digit" /></view>
            <view class="field" style="margin-top: 0"><text class="field-label">实际耗时（h）</text><input v-model="edit.actualDurationHours" class="he-input" type="digit" /></view>
          </view>
          <view class="metric-grid two" style="margin-top: 8px">
            <view class="field" style="margin-top: 0">
              <text class="field-label">足部 / 装备舒适度（1–5）</text>
              <view class="chip-row">
                <view v-for="n in [1, 2, 3, 4, 5]" :key="n" class="option-chip" :class="{ on: edit.comfort === n }" @click="edit.comfort = n"><text>{{ n }} 分</text></view>
              </view>
            </view>
            <view class="field" style="margin-top: 0">
              <text class="field-label">本次问题或备注</text>
              <input v-model="edit.issue" class="he-input" maxlength="200" placeholder="如：补给不足、鞋底打滑" />
            </view>
          </view>
          <view class="row" style="margin-top: 10px">
            <button class="he-btn" :disabled="busy" @click="save('completed')">{{ busy ? '保存中…' : '完成行程并生成复盘' }}</button>
            <button class="he-btn ghost" :disabled="busy" @click="save('planned')">仅保存计划</button>
            <text v-if="message" class="ok-text">{{ message }}</text>
          </view>

          <view v-if="current.report" class="notice info" style="margin-top: 12px">
            <view style="font-weight: 700; margin-bottom: 4px">出行复盘报告</view>
            <view v-for="line in current.report.lines" :key="line" class="bullet-item">· {{ line }}</view>
            <view style="margin-top: 6px; color: #dcf7bd; font-weight: 600">下次改进建议：</view>
            <view v-for="item in current.report.suggestions" :key="item" class="bullet-item">· {{ item }}</view>
            <view class="tiny muted" style="margin-top: 4px">{{ current.report.boundary }}</view>
          </view>
        </view>
      </view>
      <view style="height: 24px"></view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import AppNav from '@/components/AppNav.vue';
import { deleteTrip, getMeta, listTrips, updateTrip } from '@/api';
import type { Trip } from '@/types';

const version = ref('v0.0.2');
const trips = ref<Trip[]>([]);
const current = ref<Trip | null>(null);
const error = ref('');
const message = ref('');
const busy = ref(false);
const edit = reactive({ actualDistanceKm: '', actualAscentM: '', actualDurationHours: '', comfort: 4, issue: '' });

function selectTrip(trip: Trip | null) {
  current.value = trip;
  message.value = '';
  if (!trip) return;
  edit.actualDistanceKm = String(trip.actual?.distanceKm || trip.plan?.distanceKm || '');
  edit.actualAscentM = String(trip.actual?.ascentM || trip.plan?.ascentM || '');
  edit.actualDurationHours = String(trip.actual?.durationHours || trip.plan?.durationHours || '');
  edit.comfort = Number(trip.feedback?.comfort) || 4;
  edit.issue = trip.feedback?.issue || '';
}

async function load(keepId?: string) {
  try {
    const result = await listTrips();
    trips.value = result.items;
    const target = result.items.find((item) => item.id === keepId) || result.items[0] || null;
    selectTrip(target);
  } catch (err) {
    error.value = err instanceof Error ? err.message : '行程加载失败';
  }
}

async function save(status: 'planned' | 'completed') {
  const trip = current.value;
  if (!trip) return;
  busy.value = true;
  error.value = '';
  message.value = '';
  try {
    const result = await updateTrip(trip.id, {
      status,
      actual: {
        distanceKm: Number(edit.actualDistanceKm) || 0,
        ascentM: Number(edit.actualAscentM) || 0,
        durationHours: Number(edit.actualDurationHours) || 0,
      },
      feedback: { comfort: Number(edit.comfort) || 3, issue: edit.issue.trim() },
    });
    message.value = status === 'completed' ? '已保存实际数据并生成复盘报告。' : '已保存行程。';
    await load(result.trip.id);
    message.value = status === 'completed' ? '已保存实际数据并生成复盘报告。' : '已保存行程。';
  } catch (err) {
    error.value = err instanceof Error ? err.message : '保存失败';
  } finally {
    busy.value = false;
  }
}

function remove(id: string) {
  uni.showModal({
    title: '删除行程',
    content: '确定删除这条行程记录吗？',
    success: async (res) => {
      if (!res.confirm) return;
      try {
        await deleteTrip(id);
        await load();
      } catch (err) {
        error.value = err instanceof Error ? err.message : '删除失败';
      }
    },
  });
}

onMounted(async () => {
  try {
    const meta = await getMeta();
    version.value = meta.version;
  } catch { /* 保留默认版本 */ }
  await load();
});
onShow(() => { void load(current.value?.id); });
</script>
