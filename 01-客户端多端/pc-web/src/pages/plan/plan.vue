<!-- 兼容旧规划链接，保留参数和原有返回栈。 -->
<template><view>正在打开 AI 首页…</view></template>
<script setup lang="ts">
import { onLoad } from '@dcloudio/uni-app'
import { withQuery } from '@/services/nav'
onLoad(params=>{
  const options:Record<string,string>={mode:'ai'}
  // 兼容 H5 历史查询串，重定向后由首页统一处理预填。
  // #ifdef H5
  const query=window.location.hash.split('?')[1] || ''
  new URLSearchParams(query).forEach((value,key)=>{options[key]=value})
  // #endif
  // #ifndef H5
  for(const [key,value] of Object.entries(params || {})){
    try{options[key]=decodeURIComponent(String(value))}catch{options[key]=String(value)}
  }
  // #endif
  uni.redirectTo({url:withQuery('/pages/index/index',options)})
})
</script>
