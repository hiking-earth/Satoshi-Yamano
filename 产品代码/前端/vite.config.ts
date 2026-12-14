import vinext from "vinext";
import path from "node:path";
import { defineConfig } from "vite";
import hostingConfig from "../../.openai/hosting.json";
import nextConfig from "./配置/next.config";
import { sites } from "../../部署与发布/构建插件/sites-vite-plugin";

const frontendRoot = import.meta.dirname;
const repositoryRoot = path.resolve(frontendRoot, "../..");

const SITE_CREATOR_PLACEHOLDER_DATABASE_ID =
  "00000000-0000-4000-8000-000000000000";

const { d1, r2 } = hostingConfig;

// macOS Seatbelt blocks FSEvents, so Codex previews need polling for HMR.
const isCodexSeatbeltSandbox = process.env.CODEX_SANDBOX === "seatbelt";

const localBindingConfig = {
  main: path.resolve(frontendRoot, "../后端/worker/index.ts"),
  compatibility_flags: ["nodejs_compat"],
  d1_databases: d1
    ? [
        {
          binding: d1,
          database_name: "site-creator-d1",
          database_id: SITE_CREATOR_PLACEHOLDER_DATABASE_ID,
        },
      ]
    : [],
  r2_buckets: r2
    ? [
        {
          binding: r2,
          bucket_name: "site-creator-r2",
        },
      ]
    : [],
};

export default defineConfig(async () => {
  // Keep Wrangler and Miniflare state project-local. These are non-secret tool
  // settings; application environment belongs in ignored `.env*` files.
  process.env.WRANGLER_WRITE_LOGS ??= "false";
  process.env.WRANGLER_LOG_PATH ??= path.resolve(repositoryRoot, ".wrangler/logs");
  process.env.MINIFLARE_REGISTRY_PATH ??= path.resolve(repositoryRoot, ".wrangler/registry");

  // Wrangler snapshots its log path while the Cloudflare plugin is imported.
  const { cloudflare } = await import("@cloudflare/vite-plugin");

  return {
    // MapLibre creates its own Web Worker. Keeping it out of Vite's dependency
    // optimizer avoids stale absolute worker paths when the project is moved.
    envDir: repositoryRoot,
    css: { postcss: path.resolve(frontendRoot, "配置") },
    resolve: { alias: [
      { find: /^@\/data(?=\/|$)/, replacement: path.resolve(frontendRoot, "../数据与知识/网站数据") },
      { find: /^@\/components(?=\/|$)/, replacement: path.resolve(frontendRoot, "components") },
      { find: /^@\/app(?=\/|$)/, replacement: path.resolve(frontendRoot, "app") },
    ] },
    optimizeDeps: {
      exclude: ["maplibre-gl"],
    },
    // Keep the local review address stable and independent from Sites hosting.
    // `strictPort` prevents Vite from silently moving to another port.
    server: {
      // Allow phones on the same trusted LAN to open the local review build.
      // This does not publish the site to the internet.
      host: "0.0.0.0",
      port: 8080,
      strictPort: true,
      fs: { allow: [
        frontendRoot,
        path.resolve(frontendRoot, "../后端"),
        path.resolve(frontendRoot, "../数据与知识"),
        path.resolve(repositoryRoot, "node_modules"),
      ] },
      ...(isCodexSeatbeltSandbox
        ? { watch: { useFsEvents: false, usePolling: true } }
        : {}),
    },
    plugins: [
      vinext({ nextConfig }),
      sites(repositoryRoot),
      cloudflare({
        viteEnvironment: { name: "rsc", childEnvironments: ["ssr"] },
        config: localBindingConfig,
      }),
    ],
  };
});
