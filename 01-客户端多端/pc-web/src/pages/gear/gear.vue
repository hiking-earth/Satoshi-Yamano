<!-- 装备账本页面（pages/gear/gear.vue）
  职责：登记与管理个人装备档案（鞋靴/鞋垫/匹配袜等），展示次均成本、每公里成本与健康/更换提示；
  数据按登录账号或匿名端隔离，登录后跨端同步。 -->
<template>
  <view class="app-page">
    <view class="star-layer"></view>
    <view class="page-body">
      <AppNav active="gear" :version="version" />

      <view class="hero">
        <view class="hero-title">装备账本 · 从“买什么”管到“用多久、何时换”</view>
        <view class="hero-desc">记录购入价格、使用次数、累计里程与洗涤次数，自动计算次均成本与每公里成本，并给出检查/更换提示；配合规划页装备清单使用，避免重复购买与过度携带。</view>
      </view>

      <view class="metric-grid three">
        <view class="metric"><view class="label">已登记装备</view><view class="value">{{ summary.count }}<text class="unit">件</text></view></view>
        <view class="metric"><view class="label">累计投入</view><view class="value">¥{{ summary.totalCost }}</view></view>
        <view class="metric"><view class="label">需要关注 / 更换</view><view class="value" :style="{ color: summary.attention ? '#ffd166' : '#b8f36b' }">{{ summary.attention }}<text class="unit">件</text></view></view>
      </view>

      <view class="he-card">
        <view class="section-title">登记一件装备</view>
        <view class="metric-grid two">
          <view class="field" style="margin-top: 0"><text class="field-label">名称 *</text><input v-model="form.name" class="he-input" maxlength="80" placeholder="如：某品牌徒步鞋" /></view>
          <view class="field" style="margin-top: 0">
            <text class="field-label">类别</text>
            <view class="chip-row">
              <view v-for="c in categories" :key="c" class="option-chip" :class="{ on: form.category === c }" @click="form.category = c"><text>{{ c }}</text></view>
            </view>
          </view>
          <view class="field" style="margin-top: 0"><text class="field-label">品牌 / 型号</text><input v-model="form.brand" class="he-input" maxlength="60" placeholder="可选" /></view>
          <view class="field" style="margin-top: 0"><text class="field-label">尺码</text><input v-model="form.size" class="he-input" maxlength="30" placeholder="如 42 / M" /></view>
          <view class="field" style="margin-top: 0"><text class="field-label">购入日期</text><input v-model="form.purchaseDate" class="he-input" maxlength="10" placeholder="YYYY-MM-DD" /></view>
          <view class="field" style="margin-top: 0"><text class="field-label">购入价格（元）</text><input v-model="form.purchasePrice" class="he-input" type="digit" placeholder="0" /></view>
          <view class="field" style="margin-top: 0"><text class="field-label">使用次数</text><input v-model="form.uses" class="he-input" type="digit" placeholder="0" /></view>
          <view class="field" style="margin-top: 0"><text class="field-label">累计里程（km，鞋靴适用）</text><input v-model="form.distanceKm" class="he-input" type="digit" placeholder="0" /></view>
          <view class="field" style="margin-top: 0"><text class="field-label">洗涤次数（匹配袜适用）</text><input v-model="form.washCount" class="he-input" type="digit" placeholder="0" /></view>
          <view class="field" style="margin-top: 0"><text class="field-label">备注</text><input v-model="form.notes" class="he-input" maxlength="300" placeholder="使用场景与状态" /></view>
        </view>
        <view class="row" style="margin-top: 10px">
          <button class="he-btn" :disabled="busy" @click="submit">{{ busy ? '保存中…' : '登记装备' }}</button>
          <text v-if="error" class="error-text">{{ error }}</text>
          <text v-if="message" class="ok-text">{{ message }}</text>
        </view>
      </view>

      <view class="he-card">
        <view class="section-title">我的装备</view>
        <view v-if="!items.length" class="empty-box">还没有装备记录。登记鞋靴、鞋垫或匹配袜后，这里会显示成本与更换提示。</view>
        <view v-else class="stack">
          <view v-for="item in items" :key="item.id" class="list-card">
            <view class="row-between">
              <view class="row">
                <text class="he-chip accent">{{ item.category }}</text>
                <text style="font-weight: 700; font-size: 14px">{{ item.name }}</text>
                <text class="he-chip" :class="healthClass(item.health.level)">{{ item.health.level }}</text>
              </view>
              <button class="he-btn danger small" @click="remove(item.id)">删除</button>
            </view>
            <view class="tiny muted" style="margin-top: 4px">
              {{ [item.brand, item.size ? '尺码 ' + item.size : '', item.purchaseDate ? '购入 ' + item.purchaseDate : ''].filter(Boolean).join(' · ') || '未填写品牌与尺码' }}
            </view>
            <view class="metric-grid three" style="margin-top: 8px">
              <view class="metric"><view class="label">次均成本</view><view class="value" style="font-size: 15px">{{ item.metrics.costPerUse === null ? '—' : '¥' + item.metrics.costPerUse }}</view></view>
              <view class="metric"><view class="label">每公里成本</view><view class="value" style="font-size: 15px">{{ item.metrics.costPerKm === null ? '—' : '¥' + item.metrics.costPerKm }}</view></view>
              <view class="metric"><view class="label">使用 / 里程 / 洗涤</view><view class="value" style="font-size: 13px">{{ item.uses }} 次 · {{ item.distanceKm }} km · {{ item.washCount }} 洗</view></view>
            </view>
            <view class="small" style="margin-top: 6px; color: #d7e2d8">{{ item.health.text }}</view>
            <view v-if="item.notes" class="tiny muted">备注：{{ item.notes }}</view>
          </view>
        </view>
      </view>
      <view style="height: 24px"></view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import AppNav from '@/components/AppNav.vue';
import { createGear, deleteGear, getMeta, listGear } from '@/api';
import type { GearRecord } from '@/types';

const version = ref('v0.0.2');
const categories = ['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他'];
const EMPTY = { name: '', category: '鞋靴', brand: '', size: '', purchaseDate: '', purchasePrice: '', uses: '', distanceKm: '', washCount: '', notes: '' };
const form = reactive({ ...EMPTY });
const items = ref<GearRecord[]>([]);
const summary = reactive({ count: 0, totalCost: 0, attention: 0 });
const busy = ref(false);
const error = ref('');
const message = ref('');

function healthClass(level: string) {
  return level === '建议更换' ? 'danger' : level === '关注' ? 'warn' : 'accent';
}

async function load() {
  try {
    const result = await listGear();
    items.value = result.items;
    Object.assign(summary, result.summary);
  } catch (err) {
    error.value = err instanceof Error ? err.message : '装备账本加载失败';
  }
}

async function submit() {
  error.value = '';
  message.value = '';
  if (!form.name.trim()) { error.value = '请填写装备名称'; return; }
  busy.value = true;
  try {
    await createGear({
      ...form,
      purchasePrice: Number(form.purchasePrice) || 0,
      uses: Number(form.uses) || 0,
      distanceKm: Number(form.distanceKm) || 0,
      washCount: Number(form.washCount) || 0,
    });
    Object.assign(form, EMPTY);
    message.value = '已登记到装备账本。';
    await load();
  } catch (err) {
    error.value = err instanceof Error ? err.message : '保存失败';
  } finally {
    busy.value = false;
  }
}

function remove(id: string) {
  uni.showModal({
    title: '删除装备记录',
    content: '确定删除这条装备记录吗？删除后无法恢复。',
    success: async (res) => {
      if (!res.confirm) return;
      try {
        await deleteGear(id);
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
</script>
