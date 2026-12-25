<template>
  <view v-if="samples.length" class="series" :class="{mountain}" role="img" :aria-label="caption">
    <view class="bars">
      <view v-for="(n,i) in heights" :key="i" :style="{height:n+'%'}" class="bar" />
    </view>
    <text class="caption">{{ caption }}</text>
  </view>
  <view v-else class="empty">{{ mountain ? '山野示意 · 暂无高程采样' : '暂无可用步频序列' }}</view>
</template>
<script setup lang="ts">
import {computed} from 'vue'
import type {ElevationPoint,InsoleMetrics} from '@/types'
const props=defineProps<{mountain?:boolean; profile?:ElevationPoint[]; cadence?:InsoleMetrics['cadenceSeries']}>()
const samples=computed(()=>{
  const a=props.mountain ? (props.profile||[]).map(p=>[p?.km,p?.elev]) :
    (props.cadence||[]).map(p=>[p?.elapsedSec,p?.stepsPerMinute])
  return a.length>=2 && a.every(([x,y],i)=>Number.isFinite(x)&&Number.isFinite(y)&&x>=0&&
    (props.mountain||y>=0)&&(!i||x>a[i-1][0])) ? a : []
})
const range=computed(()=>samples.value.map(p=>p[1]))
const low=computed(()=>Math.min(...range.value))
const high=computed(()=>Math.max(...range.value))
const caption=computed(()=>props.mountain?'路线档案 · 山形示意':
  '模拟 · '+samples.value[0][0]+'–'+samples.value[samples.value.length-1][0]+' 秒 · '+low.value+'–'+high.value+' 步/分')
const heights=computed(()=>{
  const a=samples.value
  if(!a.length)return []
  let j=1
  return Array.from({length:220},(_,i)=>{
    const x=a[0][0]+(a[a.length-1][0]-a[0][0])*i/219
    while(j<a.length-1&&a[j][0]<x)j++
    const [x0,y0]=a[j-1], [x1,y1]=a[j]
    const y=y0+(y1-y0)*(x-x0)/(x1-x0)
    return high.value===low.value?50:20+64*(y-low.value)/(high.value-low.value)
  })
})
</script>
<style scoped>
.series,.empty{position:relative;height:184px;background:repeating-linear-gradient(#96856e30 0 1px,transparent 1px 36px);overflow:hidden}
.mountain{height:100%;background:radial-gradient(circle at 75% 25%,#ffefc7 0 6%,transparent 6.3%),linear-gradient(#c9d6ce,#fbdfae 65%,#9fb5a4)}
.bars{position:absolute;inset:0 0 26px;display:flex;align-items:flex-end}
.bar{flex:1;background:linear-gradient(#96b683,#b1c79122);border-top:3px solid #305332}
.mountain .bars{bottom:0}
.mountain .bar{background:linear-gradient(#688470,#183827);border:0}
.caption{position:absolute;bottom:4px;left:8px;font-size:13px;color:#29452b}
.mountain .caption{color:white;bottom:12px}
</style>
