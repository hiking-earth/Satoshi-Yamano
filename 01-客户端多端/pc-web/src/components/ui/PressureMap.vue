<!-- 足底四区平均压力示意，色阶只反映同一条模拟记录内的相对强度。 -->
<template>
  <view v-if="zones.length" class="pressure">
    <view class="feet">
      <view v-for="side in sides" :key="side" class="foot-column">
        <view class="foot" :class="{ mirror:side==='rightAvg' }">
          <view v-for="(zone,i) in zones" :key="zone.zone" class="patch" :class="[zone.zone,{lit:chosen===i}]" :style="{backgroundColor:color(zone[side])}" aria-hidden="true">
            <template v-if="zone.zone==='toes'"><view v-for="toe in 5" :key="toe" class="toe" /></template>
          </view>
        </view>
        <text>{{ side==='leftAvg' ? '左足' : '右足' }}</text>
      </view>
      <view class="foot-key">{{ max.toFixed(0) }}<view class="foot-key-line" :style="{background:spectrum}" />0</view>
    </view>
    <view class="zone-list">
      <view class="line header"><text>区域</text><text>左 kPa</text><text>右 kPa</text></view>
      <view v-for="(z,i) in zones" :key="z.zone" class="line choice" :class="{active:chosen===i}" role="button" tabindex="0" :aria-pressed="chosen===i" @click="chosen=i" @keydown.enter.prevent="chosen=i" @keydown.space.prevent="chosen=i">
        <text>{{ z.label }}</text><AnimatedNumber :value="z.leftAvg.toFixed(1)" /><AnimatedNumber :value="z.rightAvg.toFixed(1)" />
      </view>
      <view class="scale"><text>0</text><view class="spectrum" :style="{background:spectrum}" /><text>{{ max.toFixed(1) }} kPa</text></view>
    </view>
  </view>
  <text v-else>暂无分区数据</text>
  <text class="tiny muted">模拟记录 · 四区均值示意，颜色仅比较本次左右足压力。选择分区可查看对应位置。</text>
</template>
<script setup lang="ts">
import { computed,ref } from 'vue';
import type { InsoleZone } from '@/types';
import AnimatedNumber from './AnimatedNumber.vue';
const props=defineProps<{zones:InsoleZone[]}>();
const sides=['leftAvg','rightAvg'] as const;
const chosen=ref(0);
const max=computed(()=>Math.max(0,...props.zones.flatMap(z=>[z.leftAvg,z.rightAvg])));
function color(value:number) {
  const fraction=max.value ? Math.max(0,value/max.value) : 0;
  return 'hsl('+(215-205*fraction)+', 78%, '+(55)+'%)';
}
const spectrum=computed(()=>'linear-gradient(to top,'+Array.from({length:11},(_,i)=>color(max.value*i/10)).join(',')+')')
</script>
<style scoped>
.pressure,.feet,.scale { display:flex; align-items:center; justify-content:center; gap:16px; }
.pressure { flex-wrap:wrap; margin:12px 0; }
.feet { flex:1 1 210px; background:#F1F3E7; border-radius:20px; padding:20px 0 12px; }
.foot-column { text-align:center; font-size:13px; font-weight:650; }
.foot { position:relative; width:84px; height:200px; transform:rotate(-6deg); margin:0 0 8px; }
.mirror { transform:scaleX(-1) rotate(-6deg); }
.patch { position:absolute; transition:background-color .6s ease,transform .24s; box-shadow:inset 0 0 12px #FFFFFF80; }
.patch.lit { outline:2px solid #14261C; outline-offset:2px; z-index:2; transform:scale(1.03); }
.heel { left:14px; top:137px; width:56px; height:60px; border-radius:46% 54% 52% 48% / 32% 42% 58% 68%; }
.midfoot { left:7px; top:86px; width:41px; height:54px; border-radius:8% 45% 25% 35%; transform:rotate(-9deg); }
.forefoot { left:2px; top:34px; width:80px; height:56px; border-radius:48% 43% 40% 30%; transform:rotate(-12deg); }
.toes { display:flex; bottom:163px; width:84px; height:34px; gap:2px; align-items:center; transform:rotate(-15deg); border-radius:50%; }
.toes.lit { transform:rotate(-15deg); outline:none; }
.toes.lit .toe { box-shadow:0 0 0 1.5px #14261C; }
@media (prefers-reduced-motion:no-preference) {
  .foot .patch { animation:reveal-zone 420ms ease-out backwards; }
  .foot .midfoot { animation-delay:70ms; }
  .foot .forefoot { animation-delay:140ms; }
  .foot .toes { animation-delay:210ms; }
}
@keyframes reveal-zone { from { opacity:0; } to { opacity:1; } }
.toe { flex:1; height:15px; background:inherit; border-radius:50%; box-shadow:0 0 0 2px #F1F3E7; }
.toes::before { content:""; position:absolute; inset:-3px; background:#F1F3E7; }
.toe { position:relative; }
.toe:nth-child(2) { height:18px; }
.toe:nth-child(3),.toe:nth-child(4) { height:22px; }
.toe:last-child { height:29px; flex:1.65; }
.zone-list { flex:1 1 202px; }
.line { display:grid; grid-template-columns:1fr 1fr 1fr; text-align:right; padding:8px; font-size:14px; align-items:center; }
.line text:first-child { text-align:left; }
.header,.scale { font-size:12px; color:#506455; }
.choice { min-height:44px; cursor:pointer; border-radius:12px; }
.choice.active { background:#EAF8CE; font-weight:700; }
.scale { margin:16px 4px; gap:8px; }
.spectrum { flex:1; height:8px; border-radius:8px; background:linear-gradient(90deg,#9FDCF4,#68E89F,#E1E645,#E96339); }
</style>
