<!-- 应用根组件（App.vue）
     职责：加载全局样式（山野汽水令牌 + 多主题换肤层），启动时初始化主题与本地账号会话；不承载具体页面 UI。 -->
<script setup lang="ts">
import { onLaunch } from '@dcloudio/uni-app';
import { restoreSession } from '@/store/session';
import { initTheme } from '@/store/theme';
import { initHScroll } from '@/services/hscroll';

onLaunch(() => {
  // 启动时先恢复登录令牌与用户信息（令牌失效会在下次请求返回 401 后清除）
  restoreSession();
  // 初始化主题：读取本地 syzt_theme，H5 写入 html[data-theme]；已登录时会拉取账号偏好合并
  initTheme();
  // H5：横向 chips 滚动渐隐提示（仅在还有内容的方向显示，v0.9 P1-10）
  initHScroll();
});
</script>

<style>
@import './styles/index.css';
@import './styles/themes.css';
</style>
