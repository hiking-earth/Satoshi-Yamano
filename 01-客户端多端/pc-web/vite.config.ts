/**
 * Vite 构建配置（vite.config.ts）
 * 职责：构建山野智途 Web 前端；开发环境将 /api 代理到本地后端（默认 http://127.0.0.1:3000），
 * 生产构建输出到 dist/，由后端静态托管或容器复制。
 */
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: process.env.API_ORIGIN || 'http://127.0.0.1:3000',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
    chunkSizeWarningLimit: 800,
  },
});
