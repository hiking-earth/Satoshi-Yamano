/**
 * HTTP 接口冒烟测试（api.test.mjs）
 * 覆盖：健康检查、元信息、路线接口、规划接口（离线天气）、装备/行程/足垫 CRUD、客户端隔离与错误格式。
 */
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createServer } from '../src/server.mjs';

process.env.WEATHER_OFFLINE = '1';

let server;
let base;
let dataDir;

before(async () => {
  dataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'shanyezhitu-test-'));
  fs.writeFileSync(path.join(dataDir, 'index.html'), '<!doctype html><title>ok</title>');
  server = createServer({ dataDir, webDist: dataDir, version: 'v0.0.1' });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const { port } = server.address();
  base = `http://127.0.0.1:${port}`;
});

after(async () => {
  await new Promise((resolve) => server.close(resolve));
  fs.rmSync(dataDir, { recursive: true, force: true });
});

async function api(pathname, options = {}, clientId = 'tester') {
  const response = await fetch(`${base}${pathname}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', 'x-client-id': clientId, ...(options.headers || {}) },
  });
  const text = await response.text();
  let json = null;
  try { json = JSON.parse(text); } catch { /* 非 JSON 响应 */ }
  return { status: response.status, json, text, headers: response.headers };
}

test('健康检查与版本号 v0.0.1', async () => {
  const health = await api('/api/health');
  assert.equal(health.status, 200);
  assert.equal(health.json.status, 'ok');
  assert.equal(health.json.version, 'v0.0.1');
  assert.equal(health.json.stage, 'test');

  const meta = await api('/api/meta');
  assert.equal(meta.json.name, '山野智途');
  assert.ok(meta.json.routeCount >= 10);
  assert.ok(meta.json.boundaries.length >= 4);
  assert.ok(meta.json.insoleDisclaimer.includes('非医疗器械') || meta.json.insoleDisclaimer.includes('不是医疗器械'));
  assert.ok(health.headers.get('content-security-policy').includes("default-src 'self'"));
});

test('路线列表与详情', async () => {
  const list = await api('/api/routes');
  assert.equal(list.status, 200);
  assert.ok(list.json.routes.length >= 10);
  assert.ok(list.json.routes.every((r) => r.id && r.name && r.type));
  const detail = await api('/api/routes/songshan-sanhuangzhai');
  assert.equal(detail.status, 200);
  assert.ok(detail.json.route.elevationProfile.length >= 4);
  assert.ok(Array.isArray(detail.json.route.track));
  const missing = await api('/api/routes/not-exist');
  assert.equal(missing.status, 404);
  assert.equal(missing.json.error.code, 'ROUTE_NOT_FOUND');
});

test('自然语言解析接口', async () => {
  const result = await api('/api/brief/parse', { method: 'POST', body: JSON.stringify({ text: '周末去嵩山徒步，新手' }) });
  assert.equal(result.status, 200);
  assert.equal(result.json.brief.activity, '徒步登山');
  assert.ok(result.json.followUps.some((q) => q.field === 'party'));
});

test('规划接口返回三套方案、装备、检查单、应急卡与天气降级', async () => {
  const response = await api('/api/plan', {
    method: 'POST',
    body: JSON.stringify({ activity: '徒步登山', hours: 8, fitness: '进阶', date: '2026-10-01', party: '朋友', ownedGear: ['鞋靴', '照明'], emergencyContact: '李四 13900000000' }),
  });
  assert.equal(response.status, 200);
  const plan = response.json;
  assert.equal(plan.version, 'v0.0.1');
  assert.ok(plan.options.length >= 2);
  assert.ok(plan.options[0].role);
  assert.ok(plan.options[0].gear.items.length > 5);
  assert.ok(plan.options[0].checklist.length === 10);
  assert.equal(plan.options[0].emergencyCard.contact, '李四 13900000000');
  assert.equal(plan.weather.available, false);
  assert.match(plan.weather.reason, /离线测试/);
  assert.equal(plan.ai.mode, 'rule-engine');
  assert.equal(plan.ai.enabled, false);
  assert.ok(plan.summary.text.includes('首选'));
});

test('装备账本 CRUD 与客户端隔离', async () => {
  const created = await api('/api/gear', {
    method: 'POST',
    body: JSON.stringify({ name: '测试徒步鞋', category: '鞋靴', purchasePrice: 800, uses: 10, distanceKm: 700 }),
  }, 'alice');
  assert.equal(created.status, 201);
  const item = created.json.item;
  assert.equal(item.health.level, '建议更换');
  assert.equal(item.metrics.costPerUse, 80);
  assert.equal(item.metrics.costPerKm, 1.14);

  const listAlice = await api('/api/gear', {}, 'alice');
  assert.equal(listAlice.json.items.length, 1);
  assert.equal(listAlice.json.summary.attention, 1);
  const listBob = await api('/api/gear', {}, 'bob');
  assert.equal(listBob.json.items.length, 0);

  const patched = await api(`/api/gear/${item.id}`, { method: 'PATCH', body: JSON.stringify({ uses: 20 }) }, 'alice');
  assert.equal(patched.json.item.metrics.costPerUse, 40);
  const denied = await api(`/api/gear/${item.id}`, { method: 'PATCH', body: JSON.stringify({ uses: 30 }) }, 'bob');
  assert.equal(denied.status, 404);
  const removed = await api(`/api/gear/${item.id}`, { method: 'DELETE' }, 'alice');
  assert.equal(removed.json.ok, true);
});

test('行程创建、更新与报告生成', async () => {
  const created = await api('/api/trips', {
    method: 'POST',
    body: JSON.stringify({
      title: '国庆嵩山行', routeId: 'songshan-sanhuangzhai', routeName: '嵩山三皇寨—少林寺穿越', date: '2026-10-01',
      plan: { distanceKm: 12, ascentM: 760, durationHours: 6, difficulty: '进阶' }, gearUsed: ['鞋靴', '照明'],
    }),
  }, 'alice');
  assert.equal(created.status, 201);
  const trip = created.json.trip;
  assert.ok(trip.report.lines.length >= 2);

  const updated = await api(`/api/trips/${trip.id}`, {
    method: 'PATCH',
    body: JSON.stringify({ status: 'completed', actual: { distanceKm: 11.2, durationHours: 7.5 }, feedback: { comfort: 4, issue: '' } }),
  }, 'alice');
  assert.equal(updated.status, 200);
  assert.ok(updated.json.trip.report.suggestions.some((s) => s.includes('返程余量')));
  assert.equal(updated.json.trip.status, 'completed');
});

test('足垫模拟与帧计算接口', async () => {
  const simulated = await api('/api/insole/simulate', { method: 'POST', body: JSON.stringify({ activity: 'walk', durationSec: 120, seed: 7 }) }, 'alice');
  assert.equal(simulated.status, 201);
  const metrics = simulated.json.session.metrics;
  assert.ok(metrics.steps > 150);
  assert.ok(Math.abs(metrics.balanceIndex) < 0.3);
  assert.equal(metrics.pressureByZone.length, 4);
  assert.ok(metrics.disclaimer.includes('不是医疗器械'));

  const frames = [
    { seq: 0, ts: 1, activity: 'walk', steps: 2, pressure: { left: [100, 50, 80, 20], right: [100, 50, 80, 20] }, impactG: 2.2, contactMs: 250 },
  ];
  const ingested = await api('/api/insole/sessions', { method: 'POST', body: JSON.stringify({ name: '标定测试', activity: 'walk', frames }) }, 'alice');
  assert.equal(ingested.status, 201);
  assert.equal(ingested.json.session.metrics.balanceIndex, 0);

  const list = await api('/api/insole/sessions', {}, 'alice');
  assert.equal(list.json.items.length, 2);
});

test('错误格式与静态托管', async () => {
  const bad = await api('/api/plan', { method: 'POST', body: '{bad json' });
  assert.equal(bad.status, 400);
  assert.equal(bad.json.error.code, 'INVALID_JSON');
  const notFound = await api('/api/unknown');
  assert.equal(notFound.status, 404);
  assert.equal(notFound.json.error.code, 'NOT_FOUND');
  const page = await fetch(`${base}/some/spa/path`);
  assert.equal(page.status, 200);
  assert.match(await page.text(), /<title>ok<\/title>/);
  const traversal = await fetch(`${base}/..%2f..%2fetc/passwd`);
  assert.ok([400, 404].includes(traversal.status));
});
