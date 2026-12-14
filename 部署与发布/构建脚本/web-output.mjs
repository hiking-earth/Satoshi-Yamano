import { existsSync, mkdirSync, mkdtempSync, renameSync, rmSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
export const vinextOutput = path.join(root, '产品代码/前端/dist');
export const webOutput = path.join(root, '本地私有', '网站构建', 'dist');
export const activeWebOutput = process.env.HIKING_KEEP_ROOT_DIST === '1'
  ? path.join(root, 'dist')
  : webOutput;

export function storeWebBuild() {
  const outputParent = path.dirname(activeWebOutput);
  mkdirSync(outputParent, { recursive: true });
  const backup = existsSync(activeWebOutput) ? mkdtempSync(path.join(outputParent, '.previous-')) : null;
  const previous = backup && path.join(backup, 'dist');
  if (previous) renameSync(activeWebOutput, previous);

  try {
    renameSync(vinextOutput, activeWebOutput);
  } catch (error) {
    if (previous) renameSync(previous, activeWebOutput);
    throw error;
  } finally {
    if (backup && !existsSync(previous)) rmSync(backup, { recursive: true });
  }

  if (backup) rmSync(backup, { recursive: true });
  console.log(`Website build saved in ${path.relative(root, activeWebOutput)}`);
}
