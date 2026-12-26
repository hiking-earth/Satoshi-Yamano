<!-- 兼容历史规划链接，替换当前页面以保留返回栈。 -->
<template><view>正在打开总览…</view></template>
<script setup lang="ts">
import { onLoad } from '@dcloudio/uni-app'
import { withQuery } from '@/services/nav'
onLoad(options => uni.redirectTo({url:withQuery('/pages/index/index',{mode:'ai',...options})}))
</script>
