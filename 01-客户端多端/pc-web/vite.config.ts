/**
 * Vite + uni-app 构建配置（vite.config.ts）
 * 职责：启用 @dcloudio/vite-plugin-uni 实现一套 Vue3 + TS 代码构建 H5、App、微信小程序；
 * H5 开发服务器把 /api 代理到本地 FastAPI（http://127.0.0.1:8000），生产走同源 Caddy 反代。
 * 资源自托管修正：构建期移除 wot-design-uni 远程 @font-face（仅保留随包 wd-icons.ttf），
 * 并去掉 uni-app 自定义导航未使用的 cdn.dcloud.net.cn 阴影图引用，使 CSP 保持最小权限。
 */
import { defineConfig } from 'vite';
import uni from '@dcloudio/vite-plugin-uni';
import path from 'node:path';

/** 去掉外链资源引用，保留同源本地资产（构建与开发都生效） */
function selfHostAssetFix() {
  const remoteWotFont = /@font-face\s*\{[^}]*at\.alicdn\.com[^}]*\}/g;
  const externalShadow = /background-image:\s*url\((['"]?)https:\/\/cdn\.dcloud\.net\.cn\/img\/shadow-(?:grey|blue)\.png\1\)/g;
  const clean = (text: string) => text.replace(remoteWotFont, '').replace(externalShadow, 'background-image: none');
  return {
    name: 'syz-self-host-asset-fix',
    enforce: 'pre' as const,
    transform(code: string, id: string) {
      const isWotIcon = id.includes('wot-design-uni') && id.includes('wd-icon') && id.endsWith('.scss');
      const isPageHead = id.includes('pageHead.css');
      if (!isWotIcon && !isPageHead) return null;
      const next = clean(code);
      return next === code ? null : { code: next, map: null };
    },
    generateBundle(_options: unknown, bundle: Record<string, any>) {
      for (const output of Object.values(bundle)) {
        if (output && output.type === 'asset' && typeof output.source === 'string' && output.fileName.endsWith('.css')) {
          output.source = clean(output.source);
        }
      }
    },
  };
}

export default defineConfig({
  // 开发期 Vite 依赖预构建需要删除并重建缓存目录；在 SMB 网络共享盘上删除 node_modules/.vite 临时目录可能失败，
  // 因此允许用 VITE_CACHE_DIR 将缓存指向本机磁盘，未设置时保持 Vite 默认行为（不影响构建产物）。
  cacheDir: process.env.VITE_CACHE_DIR || undefined,
  plugins: [selfHostAssetFix(), uni()],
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
    // 本机 SMB 共享盘原生 fs.watch 会间歇报 ECONNRESET 导致 dev server 退出：本地开发改用轮询（仅本机环境适配，不影响构建）
    watch: { usePolling: true, interval: 900 },
  },
});
