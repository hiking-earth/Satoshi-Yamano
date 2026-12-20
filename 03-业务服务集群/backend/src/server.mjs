/**
 * HTTP 服务入口（server.mjs）
 * 职责：零依赖 Node HTTP 服务，提供 /api/* 业务接口与前端静态产物托管；
 * 统一安全响应头、JSON 错误格式、请求体大小限制与 SPA 回退。
 * 接口契约见 02-接入与安全层/contracts/openapi-v0.1.yaml 与 00-产品与架构设计/API-CONTRACTS-v0.1.md。
 */
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { APP_NAME, DATA_DIR, PORT, VERSION, VERSION_STAGE, WEB_DIST } from './config.mjs';
import { ACTIVITY_TYPES, SEED_ROUTES } from './seed-routes.mjs';
import { BOUNDARY_NOTES, buildFollowUps, buildPlan, normalizeBrief } from './planner.mjs';
import { GEAR_CATEGORIES, buildTripReport, enrichGear, sanitizeGearInput } from './ledger.mjs';
import { INSOLE_DISCLAIMER, INSOLE_PROTOCOL, computeInsoleMetrics, simulateInsoleSession } from './insole.mjs';
import { fetchWeatherWindow } from './weather.mjs';
import { JsonStore } from './store.mjs';
import { enrichPlanWithAI } from './ai.mjs';

const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png', '.ico': 'image/x-icon',
  '.webmanifest': 'application/manifest+json', '.woff2': 'font/woff2', '.txt': 'text/plain; charset=utf-8',
};

const SECURITY_HEADERS = {
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
  'Content-Security-Policy': "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
};

function sendJson(res, status, body) {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    ...SECURITY_HEADERS,
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(payload),
    'Cache-Control': 'no-store',
  });
  res.end(payload);
}

function sendError(res, status, code, message) {
  sendJson(res, status, { error: { code, message } });
}

async function readJson(req, limit = 4 * 1024 * 1024) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > limit) throw Object.assign(new Error('请求体过大'), { status: 413, code: 'BODY_TOO_LARGE' });
    chunks.push(chunk);
  }
  if (!chunks.length) return {};
  try {
    const value = JSON.parse(Buffer.concat(chunks).toString('utf8'));
    if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('not object');
    return value;
  } catch {
    throw Object.assign(new Error('请求体必须是合法 JSON 对象'), { status: 400, code: 'INVALID_JSON' });
  }
}

/** 将路线档案裁剪为列表摘要，减少列表接口体积。 */
function routeSummary(route) {
  const { elevationProfile, track, ...rest } = route;
  return rest;
}

/** 创建 HTTP 服务（支持测试注入 dataDir / webDist / version）。 */
export function createServer(options = {}) {
  const dataDir = options.dataDir || DATA_DIR;
  const webDist = options.webDist || WEB_DIST;
  const version = options.version || VERSION;
  const store = new JsonStore(dataDir);

  const routes = [
    {
      method: 'GET', pattern: /^\/api\/health$/,
      handler: async () => ({ status: 200, body: { status: 'ok', name: APP_NAME, version, stage: VERSION_STAGE, time: new Date().toISOString() } }),
    },
    {
      method: 'GET', pattern: /^\/api\/meta$/,
      handler: async () => ({
        status: 200,
        body: {
          name: APP_NAME, version, stage: VERSION_STAGE, versionScheme: '主版本.预发布版本.测试版本',
          activities: ACTIVITY_TYPES, gearCategories: GEAR_CATEGORIES,
          insoleProtocol: INSOLE_PROTOCOL, insoleDisclaimer: INSOLE_DISCLAIMER,
          boundaries: BOUNDARY_NOTES, routeCount: SEED_ROUTES.length,
        },
      }),
    },
    {
      method: 'GET', pattern: /^\/api\/routes$/,
      handler: async () => ({ status: 200, body: { version, routes: SEED_ROUTES.map(routeSummary) } }),
    },
    {
      method: 'GET', pattern: /^\/api\/routes\/([\w-]+)$/,
      handler: async ({ params }) => {
        const route = SEED_ROUTES.find((item) => item.id === params[0]);
        if (!route) return { status: 404, body: { error: { code: 'ROUTE_NOT_FOUND', message: '路线不存在' } } };
        return { status: 200, body: { route } };
      },
    },
    {
      method: 'POST', pattern: /^\/api\/brief\/parse$/,
      handler: async ({ req }) => {
        const body = await readJson(req);
        const brief = normalizeBrief({ query: body.text || '' });
        return { status: 200, body: { brief, hints: brief.parsedHints, followUps: buildFollowUps(brief) } };
      },
    },
    {
      method: 'POST', pattern: /^\/api\/plan$/,
      handler: async ({ req }) => {
        const body = await readJson(req);
        let plan = buildPlan(body, SEED_ROUTES);
        const top = plan.options[0];
        if (top) {
          // 天气窗口只对首选方案目的地获取一次，失败时明确返回不可用状态。
          plan.weather = {
            ...(await fetchWeatherWindow({ lat: top.route.center.lat, lon: top.route.center.lon, date: plan.brief.date })),
            targetRouteId: top.route.id,
            targetRouteName: top.route.name,
          };
        }
        plan = await enrichPlanWithAI(plan);
        return { status: 200, body: { version, ...plan } };
      },
    },
    {
      method: 'GET', pattern: /^\/api\/weather$/,
      handler: async ({ query }) => {
        const lat = Number(query.get('lat'));
        const lon = Number(query.get('lon'));
        const date = query.get('date') || '';
        if (!query.get('lat') || !query.get('lon')) return { status: 400, body: { error: { code: 'INVALID_COORDS', message: '需要 lat 与 lon 参数' } } };
        return { status: 200, body: await fetchWeatherWindow({ lat, lon, date }) };
      },
    },
    {
      method: 'GET', pattern: /^\/api\/gear$/,
      handler: async ({ clientId }) => {
        const items = store.list(clientId, 'gear').map(enrichGear);
        const totalCost = items.reduce((sum, item) => sum + (item.metrics?.totalCost || 0), 0);
        const attention = items.filter((item) => item.health.level !== '良好').length;
        return { status: 200, body: { items, summary: { count: items.length, totalCost: Number(totalCost.toFixed(2)), attention } } };
      },
    },
    {
      method: 'POST', pattern: /^\/api\/gear$/,
      handler: async ({ req, clientId }) => {
        const input = sanitizeGearInput(await readJson(req));
        const item = store.create(clientId, 'gear', { brand: '', size: '', purchaseDate: '', notes: '', purchasePrice: 0, uses: 0, distanceKm: 0, washCount: 0, ...input });
        return { status: 201, body: { item: enrichGear(item) } };
      },
    },
    {
      method: 'PATCH', pattern: /^\/api\/gear\/([\w-]+)$/,
      handler: async ({ req, clientId, params }) => {
        const patch = sanitizeGearInput(await readJson(req), { partial: true });
        const updated = store.update(clientId, 'gear', params[0], patch);
        if (!updated) return { status: 404, body: { error: { code: 'GEAR_NOT_FOUND', message: '装备记录不存在' } } };
        return { status: 200, body: { item: enrichGear(updated) } };
      },
    },
    {
      method: 'DELETE', pattern: /^\/api\/gear\/([\w-]+)$/,
      handler: async ({ clientId, params }) => {
        const ok = store.remove(clientId, 'gear', params[0]);
        if (!ok) return { status: 404, body: { error: { code: 'GEAR_NOT_FOUND', message: '装备记录不存在' } } };
        return { status: 200, body: { ok: true } };
      },
    },
    {
      method: 'GET', pattern: /^\/api\/trips$/,
      handler: async ({ clientId }) => ({
        status: 200,
        body: { items: store.list(clientId, 'trips').map((trip) => ({ ...trip, report: buildTripReport(trip) })) },
      }),
    },
    {
      method: 'POST', pattern: /^\/api\/trips$/,
      handler: async ({ req, clientId }) => {
        const body = await readJson(req);
        const title = String(body.title || body.routeName || '').trim().slice(0, 100);
        if (!title) return { status: 400, body: { error: { code: 'INVALID_TRIP', message: '行程标题不能为空' } } };
        const record = {
          title,
          routeId: String(body.routeId || '').slice(0, 80),
          routeName: String(body.routeName || '').slice(0, 100),
          date: String(body.date || '').slice(0, 10),
          status: body.status === 'completed' ? 'completed' : 'planned',
          role: String(body.role || '').slice(0, 20),
          plan: body.plan && typeof body.plan === 'object' ? {
            distanceKm: Number(body.plan.distanceKm) || 0,
            ascentM: Number(body.plan.ascentM) || 0,
            durationHours: Number(body.plan.durationHours) || 0,
            difficulty: String(body.plan.difficulty || '').slice(0, 20),
          } : {},
          actual: { distanceKm: 0, ascentM: 0, durationHours: 0, ...(body.actual || {}) },
          gearUsed: Array.isArray(body.gearUsed) ? body.gearUsed.slice(0, 50).map((x) => String(x).slice(0, 80)) : [],
          feedback: body.feedback && typeof body.feedback === 'object' ? body.feedback : {},
        };
        record.report = buildTripReport(record);
        const trip = store.create(clientId, 'trips', record);
        return { status: 201, body: { trip } };
      },
    },
    {
      method: 'GET', pattern: /^\/api\/trips\/([\w-]+)$/,
      handler: async ({ clientId, params }) => {
        const trip = store.get(clientId, 'trips', params[0]);
        if (!trip) return { status: 404, body: { error: { code: 'TRIP_NOT_FOUND', message: '行程不存在' } } };
        return { status: 200, body: { trip: { ...trip, report: buildTripReport(trip) } } };
      },
    },
    {
      method: 'PATCH', pattern: /^\/api\/trips\/([\w-]+)$/,
      handler: async ({ req, clientId, params }) => {
        const body = await readJson(req);
        const existing = store.get(clientId, 'trips', params[0]);
        if (!existing) return { status: 404, body: { error: { code: 'TRIP_NOT_FOUND', message: '行程不存在' } } };
        const patch = {};
        if (body.title !== undefined) patch.title = String(body.title).trim().slice(0, 100);
        if (body.status !== undefined) patch.status = body.status === 'completed' ? 'completed' : 'planned';
        if (body.actual && typeof body.actual === 'object') {
          patch.actual = {
            ...existing.actual,
            distanceKm: Number.isFinite(Number(body.actual.distanceKm)) ? Number(body.actual.distanceKm) : existing.actual?.distanceKm || 0,
            ascentM: Number.isFinite(Number(body.actual.ascentM)) ? Number(body.actual.ascentM) : existing.actual?.ascentM || 0,
            durationHours: Number.isFinite(Number(body.actual.durationHours)) ? Number(body.actual.durationHours) : existing.actual?.durationHours || 0,
            weatherNote: String(body.actual.weatherNote ?? existing.actual?.weatherNote ?? '').slice(0, 200),
          };
        }
        if (body.feedback && typeof body.feedback === 'object') patch.feedback = { ...existing.feedback, ...body.feedback };
        if (Array.isArray(body.gearUsed)) patch.gearUsed = body.gearUsed.slice(0, 50).map((x) => String(x).slice(0, 80));
        const merged = { ...existing, ...patch };
        patch.report = buildTripReport(merged);
        const trip = store.update(clientId, 'trips', params[0], patch);
        return { status: 200, body: { trip: { ...trip, report: buildTripReport(trip) } } };
      },
    },
    {
      method: 'DELETE', pattern: /^\/api\/trips\/([\w-]+)$/,
      handler: async ({ clientId, params }) => {
        const ok = store.remove(clientId, 'trips', params[0]);
        if (!ok) return { status: 404, body: { error: { code: 'TRIP_NOT_FOUND', message: '行程不存在' } } };
        return { status: 200, body: { ok: true } };
      },
    },
    {
      method: 'GET', pattern: /^\/api\/insole\/sessions$/,
      handler: async ({ clientId }) => ({
        status: 200,
        body: { items: store.list(clientId, 'insole').map(({ frames, ...rest }) => rest) },
      }),
    },
    {
      method: 'POST', pattern: /^\/api\/insole\/sessions$/,
      handler: async ({ req, clientId }) => {
        const body = await readJson(req);
        const frames = body.frames;
        const metrics = computeInsoleMetrics(frames);
        const session = store.create(clientId, 'insole', {
          name: String(body.name || '足垫记录').trim().slice(0, 60),
          activity: body.activity === 'run' ? 'run' : 'walk',
          source: 'frames',
          metrics,
        });
        return { status: 201, body: { session } };
      },
    },
    {
      method: 'POST', pattern: /^\/api\/insole\/simulate$/,
      handler: async ({ req, clientId }) => {
        const body = await readJson(req);
        const activity = body.activity === 'run' ? 'run' : 'walk';
        const durationSec = Math.min(1800, Math.max(30, Number(body.durationSec) || 600));
        const { frames, metrics } = simulateInsoleSession({ durationSec, activity, seed: Number(body.seed) || 20261220 });
        const session = store.create(clientId, 'insole', {
          name: `模拟${activity === 'run' ? '越野跑' : '徒步'} ${Math.round(durationSec / 60)} 分钟`,
          activity,
          source: 'simulated',
          metrics,
          // 演示会话保留帧数摘要而不落盘完整帧，避免 JSON 存储膨胀。
          frameCount: frames.length,
        });
        return { status: 201, body: { session } };
      },
    },
    {
      method: 'GET', pattern: /^\/api\/insole\/sessions\/([\w-]+)$/,
      handler: async ({ clientId, params }) => {
        const session = store.get(clientId, 'insole', params[0]);
        if (!session) return { status: 404, body: { error: { code: 'INSOLE_NOT_FOUND', message: '足垫记录不存在' } } };
        return { status: 200, body: { session } };
      },
    },
  ];

  function serveStatic(req, res, pathname) {
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      sendError(res, 405, 'METHOD_NOT_ALLOWED', '静态资源仅支持 GET/HEAD');
      return;
    }
    let decoded;
    try { decoded = decodeURIComponent(pathname); } catch { sendError(res, 400, 'BAD_PATH', '路径无效'); return; }
    if (decoded.includes('\0') || decoded.split('/').includes('..')) { sendError(res, 400, 'BAD_PATH', '路径无效'); return; }
    const relative = decoded.replace(/^\/+/, '');
    const candidate = path.resolve(webDist, relative);
    const inside = candidate === webDist || candidate.startsWith(webDist + path.sep);
    let filePath = inside ? candidate : null;

    if (!filePath || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
      // SPA 回退：无扩展名的前端路由统一返回 index.html。
      if (!path.extname(decoded) || decoded === '/') filePath = path.join(webDist, 'index.html');
      else filePath = null;
    }
    if (!filePath || !fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
      if (pathname === '/' || !pathname.startsWith('/api/')) {
        const html = '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>山野智途</title><body style="font-family:system-ui;padding:40px;background:#01030a;color:#f4f8f2"><h1>山野智途 API 已启动</h1><p>前端尚未构建：请在仓库根运行 <code>npm run build</code> 后重启服务。</p></body></html>';
        res.writeHead(200, { ...SECURITY_HEADERS, 'Content-Type': 'text/html; charset=utf-8' });
        res.end(html);
        return;
      }
      sendError(res, 404, 'NOT_FOUND', '资源不存在');
      return;
    }

    const data = fs.readFileSync(filePath);
    const ext = path.extname(filePath).toLowerCase();
    const isHashedAsset = /\/assets\//.test(filePath);
    res.writeHead(200, {
      ...SECURITY_HEADERS,
      'Content-Type': MIME[ext] || 'application/octet-stream',
      'Content-Length': data.length,
      'Cache-Control': isHashedAsset ? 'public, max-age=31536000, immutable' : 'no-cache',
    });
    res.end(req.method === 'HEAD' ? undefined : data);
  }

  return http.createServer(async (req, res) => {
    try {
      const url = new URL(req.url || '/', 'http://localhost');
      const pathname = url.pathname;

      if (!pathname.startsWith('/api/')) {
        serveStatic(req, res, pathname);
        return;
      }

      const clientId = String(req.headers['x-client-id'] || 'demo');
      const match = routes.find((r) => r.method === req.method && r.pattern.test(pathname));
      if (!match) {
        const pathExists = routes.some((r) => r.pattern.test(pathname));
        if (pathExists) sendError(res, 405, 'METHOD_NOT_ALLOWED', '接口方法不支持');
        else sendError(res, 404, 'NOT_FOUND', '接口不存在');
        return;
      }
      const params = pathname.match(match.pattern).slice(1);
      const result = await match.handler({ req, res, params, query: url.searchParams, clientId });
      if (result) sendJson(res, result.status || 200, result.body);
    } catch (error) {
      const status = Number(error?.status) || 500;
      const code = error?.code || 'INTERNAL_ERROR';
      if (status >= 500) console.error('[server]', error);
      if (!res.headersSent) sendError(res, status, code, status >= 500 ? '服务内部错误' : String(error?.message || '请求失败'));
    }
  });
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  createServer().listen(PORT, '0.0.0.0', () => {
    console.log(`[shanyezhitu] ${APP_NAME} ${VERSION} (${VERSION_STAGE}) listening on http://0.0.0.0:${PORT}`);
    console.log(`[shanyezhitu] data dir: ${DATA_DIR}; web dist: ${WEB_DIST}`);
  });
}
