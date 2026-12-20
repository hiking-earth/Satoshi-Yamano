/**
 * 足垫指标与装备账本单元测试（metrics.test.mjs）
 * 覆盖：平衡指数公式、压力分区、模拟数据确定性、疲劳/冲击提示、装备成本与健康阈值、行程报告。
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import { computeInsoleMetrics, simulateInsoleSession } from '../src/insole.mjs';
import { buildTripReport, enrichGear, sanitizeGearInput } from '../src/ledger.mjs';

test('平衡指数按 (L-R)/(L+R) 计算并输出左右占比', () => {
  const frames = [
    { seq: 0, ts: 1000, activity: 'walk', steps: 2, pressure: { left: [100, 50, 80, 20], right: [50, 25, 40, 10] }, impactG: 2.5, contactMs: 260 },
    { seq: 1, ts: 2000, activity: 'walk', steps: 2, pressure: { left: [100, 50, 80, 20], right: [50, 25, 40, 10] }, impactG: 2.7, contactMs: 280 },
  ];
  const m = computeInsoleMetrics(frames);
  // 左总和 250+250=500，右总和 125+125=250 → BI = 250/750 = 0.333
  assert.equal(m.balanceIndex, 0.333);
  assert.equal(m.loadShare.left, 66.7);
  assert.equal(m.loadShare.right, 33.3);
  assert.equal(m.steps, 4);
  assert.equal(m.avgCadence, 120);
  assert.equal(m.avgContactMs, 270);
  assert.equal(m.peakImpactG, 2.7);
  assert.equal(m.frames, 2);
  assert.ok(m.hints.some((h) => h.includes('左右负荷差异偏大')));
  assert.ok(m.disclaimer.includes('不是医疗器械'));
});

test('模拟徒步会话：确定性、合理区间与疲劳提示', () => {
  const a = simulateInsoleSession({ durationSec: 300, activity: 'walk', seed: 42 });
  const b = simulateInsoleSession({ durationSec: 300, activity: 'walk', seed: 42 });
  assert.equal(a.frames.length, 300);
  assert.equal(a.metrics.steps, b.metrics.steps);
  assert.equal(a.metrics.balanceIndex, b.metrics.balanceIndex);
  assert.ok(a.metrics.steps > 400 && a.metrics.steps < 650);
  assert.ok(a.metrics.avgCadence > 90 && a.metrics.avgCadence < 120);
  assert.ok(a.metrics.peakImpactG > 1.5 && a.metrics.peakImpactG < 5);
  assert.equal(a.metrics.pressureByZone.length, 4);
  assert.ok(a.metrics.cadenceChangePct < 0);
  assert.ok(a.metrics.hints.length >= 1);
});

test('模拟越野跑会话：步频高于徒步', () => {
  const walk = simulateInsoleSession({ durationSec: 120, activity: 'walk' });
  const run = simulateInsoleSession({ durationSec: 120, activity: 'run' });
  assert.ok(run.metrics.avgCadence > walk.metrics.avgCadence + 40);
  assert.ok(run.metrics.avgContactMs < walk.metrics.avgContactMs);
});

test('非法帧被拒绝', () => {
  assert.throws(() => computeInsoleMetrics([]), /非空数组/);
  assert.throws(() => computeInsoleMetrics([{ pressure: { left: [1, 2], right: [1, 2] } }]), /压力分区无效/);
});

test('装备账本：成本指标与更换阈值提示', () => {
  const shoes = enrichGear({ name: '徒步鞋', category: '鞋靴', purchasePrice: 600, uses: 20, distanceKm: 700 });
  assert.equal(shoes.metrics.costPerUse, 30);
  assert.equal(shoes.metrics.costPerKm, 0.86);
  assert.equal(shoes.health.level, '建议更换');
  const socks = enrichGear({ name: '匹配袜', category: '匹配袜', purchasePrice: 39, washCount: 32 });
  assert.equal(socks.health.level, '关注');
  const empty = enrichGear({ name: '头灯', category: '照明', purchasePrice: 100, uses: 0, distanceKm: 0 });
  assert.equal(empty.metrics.costPerUse, null);
  assert.equal(empty.health.level, '良好');
});

test('装备录入校验', () => {
  assert.throws(() => sanitizeGearInput({ name: '' }), /装备名称不能为空/);
  assert.throws(() => sanitizeGearInput({ name: 'x', category: '不存在的类别' }), /装备类别无效/);
  const ok = sanitizeGearInput({ name: '鞋', category: '鞋靴', purchasePrice: -10, notes: 'n'.repeat(500) });
  assert.equal(ok.purchasePrice, 0);
  assert.equal(ok.notes.length, 300);
});

test('行程报告对比计划与实际', () => {
  const report = buildTripReport({
    status: 'completed',
    plan: { distanceKm: 10, durationHours: 4 },
    actual: { distanceKm: 8.5, durationHours: 5.2 },
    gearUsed: ['a', 'b'],
    feedback: { issue: '补给不足', comfort: 2 },
  });
  assert.ok(report.lines.some((line) => line.includes('少 1.5 km')));
  assert.ok(report.suggestions.some((s) => s.includes('预留更充裕')));
  assert.ok(report.suggestions.some((s) => s.includes('舒适度偏低')));
  assert.ok(report.suggestions.some((s) => s.includes('已记录本次问题')));
});
