import { spawn } from 'node:child_process';
import path from 'node:path';
import { loadEnv } from 'vite';

const root = path.resolve(import.meta.dirname, '../..');
const frontend = path.join(root, '产品代码/前端');
const cli = path.join(root, 'node_modules/vinext/dist/cli.js');
const [command, ...args] = process.argv.slice(2);
const mode = command === 'dev' ? 'development' : 'production';
const env = { ...loadEnv(mode, root, ''), ...process.env };
env.WRANGLER_LOG_PATH = path.join(root, '.wrangler/wrangler.log');

const child = spawn(process.execPath, [cli, command, ...args], {
  cwd: frontend,
  env,
  stdio: 'inherit',
});
const interrupt = () => child.kill('SIGINT');
const terminate = () => child.kill('SIGTERM');
process.once('SIGINT', interrupt);
process.once('SIGTERM', terminate);
try {
  process.exitCode = await new Promise((resolve, reject) => {
    child.once('error', reject);
    child.once('close', (code) => resolve(code ?? 1));
  });
} finally {
  process.off('SIGINT', interrupt);
  process.off('SIGTERM', terminate);
}
