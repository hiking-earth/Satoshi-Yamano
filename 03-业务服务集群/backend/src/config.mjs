/**
 * 配置模块（config.mjs）
 * 职责：集中解析版本号、监听端口、运行时数据目录与前端静态产物目录，
 * 供服务端与测试按环境变量注入，避免在业务代码里散落硬编码路径。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));

/** 仓库根目录：03-业务服务集群/backend/src → 上溯三级。 */
export const ROOT = path.resolve(here, '../../..');

/** 统一版本号来源：仓库根 VERSION 文件（当前为 v0.0.1，测试版）。 */
export function readVersion() {
  const fromEnv = process.env.APP_VERSION?.trim();
  if (fromEnv) return fromEnv;
  try {
    return fs.readFileSync(path.join(ROOT, 'VERSION'), 'utf8').trim() || 'v0.0.0';
  } catch {
    return 'v0.0.0';
  }
}

export const VERSION = readVersion();
/** 版本号第二/三位均为 0，表示当前为测试版（详见 00-产品与架构设计/versioning-v0.1.md）。 */
export const VERSION_STAGE = 'test';
export const APP_NAME = '山野智途';

export const PORT = Number(process.env.PORT || 3000);
export const DATA_DIR = path.resolve(process.env.DATA_DIR || path.join(ROOT, '06-存储层', 'runtime'));
export const WEB_DIST = path.resolve(process.env.WEB_DIST || path.join(ROOT, '01-客户端多端', 'pc-web', 'dist'));
