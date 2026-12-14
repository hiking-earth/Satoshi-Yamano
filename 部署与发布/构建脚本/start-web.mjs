import { parseArgs } from 'node:util';
import { fileURLToPath } from 'node:url';
import { loadEnv } from 'vite';

const { values } = parseArgs({ options: {
  port: { type: 'string', short: 'p' },
  hostname: { type: 'string', short: 'H' },
  help: { type: 'boolean', short: 'h' },
} });

if (values.help) {
  console.log('Usage: npm start -- [--port <port>] [--hostname <host>]');
} else {
  const root = fileURLToPath(new URL('../../', import.meta.url));
  process.env.WRANGLER_LOG_PATH = '.wrangler/wrangler.log';
  for (const [key, value] of Object.entries(loadEnv('production', root, ''))) {
    process.env[key] ??= value;
  }
  const { activeWebOutput } = await import('./web-output.mjs');
  const { startProdServer } = await import('vinext/server/prod-server');
  await startProdServer({
    port: Number(values.port ?? process.env.PORT ?? 3000),
    host: values.hostname ?? '0.0.0.0',
    outDir: activeWebOutput,
  });
}
