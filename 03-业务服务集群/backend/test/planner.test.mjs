/**
 * 规划与装备规则单元测试（planner.test.mjs）
 * 覆盖：自然语言解析、需求规范化、路线推荐三角色、评分可解释性、装备缺口与优先级、应急卡与检查单。
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import { SEED_ROUTES } from '../src/seed-routes.mjs';
import {
  buildChecklist, buildEmergencyCard, buildFollowUps, buildPlan, normalizeBrief,
  parseBriefText, recommendRoutes, scoreRoute, seasonOf,
} from '../src/planner.mjs';
import { buildGearList } from '../src/gear.mjs';

test('自然语言解析：周末嵩山徒步新手', () => {
  const parsed = parseBriefText('周末想去嵩山徒步，我是新手，和朋友一起，预算500');
  assert.equal(parsed.draft.activity, '徒步登山');
  assert.equal(parsed.draft.hours, 16);
  assert.equal(parsed.draft.fitness, '新手');
  assert.equal(parsed.draft.party, '朋友');
  assert.equal(parsed.draft.budget, 500);
  assert.ok(parsed.draft.placeHints.includes('嵩山'));
  assert.ok(parsed.hints.length >= 4);
});

test('需求规范化：非法值被安全回退并生成追问', () => {
  const brief = normalizeBrief({ activity: '未知运动', hours: -3, fitness: '超人', date: '2026-13-99', ownedGear: ['鞋靴', 123, '鞋靴'] });
  assert.equal(brief.activity, '不限');
  assert.equal(brief.hours, null);
  assert.equal(brief.fitness, '');
  assert.equal(brief.date, '');
  assert.deepEqual(brief.ownedGear, ['鞋靴', '123']);
  const followUps = buildFollowUps(brief);
  assert.ok(followUps.some((q) => q.field === 'activity'));
  assert.ok(followUps.some((q) => q.field === 'hours'));
  assert.ok(followUps.some((q) => q.field === 'fitness'));
});

test('季节计算与评分边界', () => {
  assert.equal(seasonOf('2026-04-01'), '春');
  assert.equal(seasonOf('2026-07-15'), '夏');
  assert.equal(seasonOf('2026-10-01'), '秋');
  assert.equal(seasonOf('2026-01-01'), '冬');
  const route = SEED_ROUTES.find((r) => r.id === 'songshan-sanhuangzhai');
  const brief = normalizeBrief({ activity: '徒步登山', hours: 8, fitness: '进阶', date: '2026-10-01', riskTolerance: '均衡' });
  const scored = scoreRoute(route, brief);
  assert.equal(scored.breakdown.fitness, 25);
  assert.equal(scored.breakdown.time, 25);
  assert.equal(scored.breakdown.season, 15);
  assert.ok(scored.score > 80 && scored.score <= 100);
  assert.ok(scored.reasons.length >= 4);
  assert.ok(scored.source === undefined);
});

test('推荐引擎输出稳妥/挑战/保底三套可解释方案', () => {
  const brief = normalizeBrief({ activity: '徒步登山', hours: 8, fitness: '新手', date: '2026-10-01', party: '朋友' });
  const { options } = buildPlan({ activity: '徒步登山', hours: 8, fitness: '新手', date: '2026-10-01', party: '朋友' }, SEED_ROUTES);
  assert.ok(options.length >= 2);
  const roles = options.map((o) => o.role);
  assert.ok(roles.includes('稳妥方案'));
  assert.ok(roles.some((r) => ['挑战方案', '保底撤退方案'].includes(r)));
  assert.ok(recommendRoutes(brief, SEED_ROUTES).options.every((o) => o.route && o.breakdown && o.reasons));
  for (const option of options) {
    assert.ok(option.route.id);
    assert.ok(option.score >= 0 && option.score <= 100);
    assert.deepEqual(Object.keys(option.breakdown).sort(), ['fitness', 'risk', 'season', 'support', 'time']);
    assert.ok(Array.isArray(option.reasons) && option.reasons.length > 0);
    assert.ok(option.source?.label && option.updatedAt);
    assert.ok(option.gear?.items?.length > 0);
    assert.ok(option.checklist?.length === 10);
    assert.ok(option.emergencyCard?.boundary.includes('不替代专业救援'));
  }
  // 新手在 8 小时内不应被推荐「挑战」级长线作为稳妥方案。
  const steady = options.find((o) => o.role === '稳妥方案');
  assert.notEqual(steady.route.difficulty, '挑战');
});

test('目的地关键词过滤：嵩山只返回匹配路线并提示', () => {
  const brief = normalizeBrief({ query: '想去嵩山徒步，一天，进阶', hours: 8, fitness: '进阶' });
  const { options, note } = recommendRoutes(brief, SEED_ROUTES);
  assert.ok(options.length >= 1);
  assert.ok(options.every((o) => o.route.name.includes('嵩山')));
  assert.match(note, /放宽目的地限制/);
});

test('信息严重缺失时产出初步方案与追问', () => {
  const plan = buildPlan({ query: '' }, SEED_ROUTES);
  assert.equal(plan.preliminary, true);
  assert.ok(plan.followUps.length >= 3);
  assert.ok(plan.boundaries.length >= 4);
  assert.equal(plan.conditions.find((c) => c.key === 'fitness').value, '未填写');
});

test('装备清单：已有装备复用、缺口优先级与预算区间', () => {
  const route = SEED_ROUTES.find((r) => r.id === 'songshan-sanhuangzhai');
  const brief = normalizeBrief({ activity: '徒步登山', hours: 8, fitness: '新手', ownedGear: ['鞋靴', '照明', '急救'] });
  const gear = buildGearList(route, brief);
  const shoes = gear.items.find((i) => i.id === 'hiking-shoes');
  assert.equal(shoes.owned, true);
  assert.ok(gear.gaps.every((gap) => !gap.owned && gap.necessity !== '可选'));
  const priorities = gear.gaps.map((g) => g.priority);
  assert.deepEqual(priorities, [...priorities].sort((a, b) => a - b));
  assert.equal(priorities[0], 1);
  assert.ok(gear.summary.estimatedCost.low <= gear.summary.estimatedCost.high);
  assert.equal(gear.summary.owned >= 3, true);
});

test('检查单与应急卡包含关键信息', () => {
  const route = SEED_ROUTES[0];
  const brief = normalizeBrief({ emergencyContact: '张三 13800000000' });
  const checklist = buildChecklist(route);
  assert.equal(checklist.length, 10);
  assert.ok(checklist.every((item) => item.id && item.label && item.detail && item.done === false));
  const card = buildEmergencyCard(route, brief);
  assert.equal(card.contact, '张三 13800000000');
  assert.ok(card.planSummary.includes(`${route.distanceKm} km`));
  assert.ok(card.nearestRescue.phone);
});
