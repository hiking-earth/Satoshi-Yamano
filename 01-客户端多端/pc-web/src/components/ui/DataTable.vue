<!-- 轻量语义表格（components/ui/DataTable.vue）
  职责：计划 vs 实际等对比表（视觉规范 §5.8，N47）：行高 ≥44、表头 11px 次要、
  数字列右对齐等宽；<768 窄屏自动卡片化（每行变一张键值卡）。
  跨端不用 <table> 标签（小程序无此语义），view 网格实现 + role 标注。
  差值等语义着色通过 cell 作用域插槽由页面控制（优于计划=绿/不足=黄/显著偏差=橙，不照搬股票红绿）。 -->
<template>
  <view class="data-table" role="table">
    <!-- 宽屏：表头 + 行 -->
    <template v-if="!narrow">
      <view class="dt-row dt-head" role="row">
        <view
          v-for="col in columns"
          :key="col.key"
          class="dt-cell dt-th"
          :class="{ right: col.align === 'right' }"
          :style="cellStyle(col)"
          role="columnheader"
        >{{ col.label }}</view>
      </view>
      <view v-for="(row, ri) in rows" :key="ri" class="dt-row" :class="{ compact }" role="row">
        <view
          v-for="col in columns"
          :key="col.key"
          class="dt-cell"
          :class="{ right: col.align === 'right', mono: col.mono || col.align === 'right' }"
          :style="cellStyle(col)"
          role="cell"
        >
          <slot name="cell" :row="row" :column="col" :value="row[col.key]">
            <text>{{ row[col.key] ?? '—' }}</text>
          </slot>
        </view>
      </view>
    </template>
    <!-- 窄屏卡片化：每行一张卡，指标名 + 各列键值 -->
    <template v-else>
      <view v-for="(row, ri) in rows" :key="ri" class="dt-card" role="row">
        <text v-if="columns.length" class="dt-card-title">{{ row[columns[0].key] ?? '—' }}</text>
        <view v-for="col in columns.slice(1)" :key="col.key" class="dt-card-kv" role="cell">
          <text class="dt-card-key">{{ col.label }}</text>
          <view class="dt-card-val" :class="{ mono: col.mono || col.align === 'right' }">
            <slot name="cell" :row="row" :column="col" :value="row[col.key]">
              <text>{{ row[col.key] ?? '—' }}</text>
            </slot>
          </view>
        </view>
      </view>
    </template>
  </view>
</template>

<script lang="ts">
export interface DataTableColumn {
  key: string;
  label: string;
  align?: 'left' | 'right';
  mono?: boolean;
  /** 固定宽度（CSS 值）；缺省均分 */
  width?: string;
}
</script>

<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';

const props = withDefaults(defineProps<{
  columns: DataTableColumn[];
  rows: Record<string, string | number | null | undefined>[];
  compact?: boolean;
}>(), {
  compact: false,
});

/* 窄屏判定：<768 卡片化；监听窗口尺寸（H5/App/小程序均支持 onWindowResize） */
const narrow = ref(false);
function measure(): void {
  try {
    narrow.value = (uni.getWindowInfo().windowWidth || 1280) < 768;
  } catch {
    narrow.value = false;
  }
}
const onResize = () => measure();
onMounted(() => {
  measure();
  uni.onWindowResize(onResize);
});
onUnmounted(() => {
  uni.offWindowResize(onResize);
});

function cellStyle(col: DataTableColumn): string {
  return col.width ? `flex:none;width:${col.width};` : 'flex:1 1 0;';
}
</script>

<style scoped>
.data-table {
  width: 100%;
}
.dt-row {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: var(--he-touch-min);
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  padding: 4px 0;
}
.dt-row.compact {
  min-height: 36px;
}
.dt-row:last-child {
  border-bottom: none;
}
.dt-head {
  min-height: 32px;
}
.dt-cell {
  font-size: var(--he-fs-13);
  color: var(--he-color-text);
  min-width: 0;
  word-break: break-all;
}
.dt-cell.right {
  text-align: right;
  justify-content: flex-end;
}
.dt-cell.mono {
  font-family: var(--he-font-mono);
}
.dt-th {
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
  font-weight: 500;
}
.dt-card {
  border: 1px solid var(--he-color-border);
  border-radius: var(--he-card-radius);
  padding: 12px 14px;
  margin-bottom: 12px;
  background: rgba(255, 255, 255, 0.02);
}
.dt-card-title {
  display: block;
  font-size: var(--he-fs-13);
  font-weight: 700;
  color: var(--he-color-text);
  margin-bottom: 8px;
}
.dt-card-kv {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  min-height: 28px;
}
.dt-card-key {
  font-size: var(--he-fs-11);
  color: var(--he-color-muted);
  flex: none;
}
.dt-card-val {
  font-size: var(--he-fs-13);
  color: var(--he-color-text);
  text-align: right;
}
.dt-card-val.mono {
  font-family: var(--he-font-mono);
}
</style>