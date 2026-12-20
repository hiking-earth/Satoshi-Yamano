<!-- 应用根组件（App.vue）
     职责：加载全局深色户外主题样式（沿用徒步地球色板与星空/玻璃面板风格），启动时恢复本地账号会话；不承载具体页面 UI。 -->
<script setup lang="ts">
import { onLaunch } from '@dcloudio/uni-app';
import { restoreSession } from '@/store/session';

onLaunch(() => {
  // 启动时从本地缓存恢复登录令牌与用户信息（令牌失效会在下次请求返回 401 后清除）。
  restoreSession();
});
</script>

<style>
@import './styles/index.css';
</style>
