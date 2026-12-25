<template>
  <view class="sketch">
    <!-- #ifdef H5 -->
    <div class="paper" @click="place">
      <svg viewBox="0 0 600 460" preserveAspectRatio="none" width="100%" height="100%">
        <g :transform="'translate(300 230) scale('+zoom+') translate(-300 -230)'">
          <g v-if="terrain" fill="none" stroke="#304425">
            <path v-for="(line,i) in contours" :key="i" :d="line" :stroke-width="i%6 ? .7 : 2" opacity=".52"/>
          </g>
          <polyline :points="track" fill="none" stroke="white" stroke-width="8" stroke-linejoin="round"/>
          <polyline :points="track" fill="none" stroke="#cf8017" stroke-width="4" stroke-linejoin="round"/>
          <circle v-for="(pt,i) in points" :key="i" :cx="pt[0]" :cy="pt[1]" :r="i===0||i===points.length-1 ? 9 : 5" :fill="i===0?'#315733':i===points.length-1?'#ab4524':'#c58832'" stroke="white" stroke-width="3"/>
        </g>
      </svg>
      <span class="north">N ▲　{{ zoom }}×</span>
      <div class="tools" @click.stop>
        <button @click="terrain=!terrain">图层</button>
        <button @click="zoom=Math.min(3,zoom+.5)">＋</button>
        <button @click="zoom=Math.max(1,zoom-.5)">－</button>
      </div>
    </div>
    <view class="row">
      <button @click="drawing=!drawing">{{ drawing?'结束绘制':'绘制示意草图' }}</button>
      <button @click="drawing=true">添加点位</button>
      <button @click="points=[]">清除</button>
    </view>
    <view>{{ drawing?'点击图面添加点位 · ':'' }}{{ points.length }} 个点 · 绿起橙终</view>
    <!-- #endif -->
    <view>示意草图 · 无地理比例，不参与方案计算与保存，不用于导航</view>
    <view class="atlas-sub">海拔剖面</view>
    <view>暂无轨迹高程数据</view>
  </view>
</template>
<script setup lang="ts">
import {computed,ref} from 'vue'
const points=ref<number[][]>([])
const drawing=ref(false)
const zoom=ref(1)
const terrain=ref(true)
const track=computed(()=>points.value.map(p=>p.join(',')).join(' '))
const contours=Array.from({length:115},(_,i)=>Array.from({length:101},(_,j)=>{
  const x=j*6,y=i*6-110
  return (j?'L':'M')+x+' '+Math.round(y+47*Math.sin(x/79+y/118)+23*Math.cos(x/37-y/91)+6*Math.sin(x/11+y/27))
}).join(' '))
function place(e:MouseEvent){
  if(!drawing.value)return
  const b=(e.currentTarget as HTMLElement).getBoundingClientRect()
  points.value.push([300+((e.clientX-b.left)/b.width-.5)*600/zoom.value,230+((e.clientY-b.top)/b.height-.5)*460/zoom.value])
}
</script>
<style scoped>
.sketch{min-width:0;font-size:14px;line-height:1.9;color:#485039}
.paper{position:relative;aspect-ratio:1.3;overflow:hidden;border-radius:10px;background:radial-gradient(ellipse at 30% 55%,#456039,#90a16b 55%,#e0d6af);cursor:crosshair}
.north,.tools{position:absolute;top:10px;left:10px}
.north{background:#fff8e4;padding:2px 10px}
.tools{left:auto;right:8px}
.row{display:flex;gap:6px;margin:12px 0}
.sketch button{background:#fff9ed;color:#28432a;font-size:14px;line-height:44px;min-width:44px;padding:0 10px;margin:2px 0}
.row button:first-child{background:#305332;color:white}
</style>
