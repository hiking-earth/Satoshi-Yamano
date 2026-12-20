/**
 * Vite + uni-app 构建配置（vite.config.ts）
 * 职责：启用 @dcloudio/vite-plugin-uni 实现一套 Vue3 + TS 代码构建 H5、App、微信小程序；
 * H5 开发服务器把 /api 代理到本地 FastAPI（http://127.0.0.1:8000），生产走同源 Caddy 反代。
 */
import { defineConfig } from 'vite';
import uni from '@dcloudio/vite-plugin-uni';
import path from 'node:path';

export default defineConfig({
  plugins: [uni()],
  base: process.env.VITE_PUBLIC_BASE || '/',
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src'),
    },
  },
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: process.env.API_ORIGIN || 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
    fs: {
      allow: [path.resolve(__dirname, '..')],
    },
  },
});
