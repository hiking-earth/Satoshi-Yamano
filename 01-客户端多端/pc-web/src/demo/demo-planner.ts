/**
 * 演示规划引擎（demo/demo-planner.ts）
 * 职责：把后端 app/services/planner.py 与 gear.py 的规则链路 1:1 移植为 TypeScript（仅 DEV 演示层使用）：
 * 自然语言正则解析 → 条件规范化（越界静默回退）→ 五维评分（25/25/15/20/15）→ 三方案选角
 * （稳妥/挑战/保底撤退）→ 装备清单（BASE_ITEMS + BY_ACTIVITY + 条件项）→ 10 项检查单 → 应急卡。
 * 为什么照抄：演示层必须仿真真实契约（ux-spec §2.3/§2.4），阈值与文案不得自创；
 * 生产构建下本模块仅被 DEV 分支引用，随摇树移除。
 */
import type { ChecklistItem, EmergencyCard, GearItem, GearList, PlanBrief, PlanOption, PlanResponse, Route } from '@/types';
import seed from './seed-routes.json';

/** 种子路线（复制自 backend/app/data/seed_routes.json，内容不改） */
export const SEED_ROUTES = seed.routes as unknown as Route[];
export const ACTIVITIES: string[] = seed.activities as string[];

export const FITNESS_RANK: Record<string, number> = { 新手: 1, 进阶: 2, 挑战: 3 };
export const RISK_SCORE: Record<string, Record<string, number>> = {
  保守: { 低: 20, 中: 12, 高: 3 },
  均衡: { 低: 20, 中: 16, 高: 6 },
  进取: { 低: 18, 中: 18, 高: 12 },
};
const ACTIVITY_PATTERNS: [RegExp, string][] = [
  [/越野跑|trail\s*run|跑山/i, '越野跑'],
  [/徒步|登山|爬山|穿越|hiking/i, '徒步登山'],
  [/骑行|骑车|单车|cycling/i, '骑行'],
  [/滑雪|单板|双板|ski/i, '滑雪'],
  [/自驾|开车|公路旅行/i, '自驾'],
  [/攀岩|岩场|climb/i, '攀岩'],
  [/冲浪|潜水|水上|桨板|皮划艇/i, '水上'],
];
export const PLACE_WORDS = ['嵩山', '三皇寨', '少林寺', '武功山', '金顶', '莫干山', '香山', '植物园', '麦理浩径', '西贡', '千岛湖', '崇礼', '太舞', '折多山', '康定', '阳朔', '日月湾', '万宁'];
export const SHORT_PLACES = ['嵩山', '武功山', '莫干山', '香山', '麦理浩径', '千岛湖', '崇礼', '折多山', '阳朔', '日月湾'];

export const BOUNDARY_NOTES = [
  '本平台是行前规划与安全辅助工具，不是导航、专业向导或救援机构，不构成通行许可或安全承诺。',
  '路线开放状态、预约、封路、天气与高风险信息必须由用户出发前向属地管理方、景区和气象部门再次核实。',
  'AI 生成的路线、装备与建议由规则引擎校验兜底；信息不足时仅提供初步方案并标注不确定项。',
  '装备清单为通用规则参考；高风险运动（攀岩、滑雪、水上、高原自驾）须遵循专业人员与场地规则。',
  '数据来源与更新时间随每条路线展示；演示数据不应当作实时官方结论。',
];

type Raw = Record<string, unknown>;

/** 对应 planner._text：字符串化 + trim + 截断 */
function text(value: unknown, maxLen = 80): string {
  return value === null || value === undefined ? '' : String(value).trim().slice(0, maxLen);
}

/** 对应 planner._number：合法域 (min, max]，越界/非法 → null（静默回退，与后端一致） */
function num(value: unknown, min: number, max: number): number | null {
  if (value === null || value === undefined || value === '') return null;
  const n = Number(value);
  if (!Number.isFinite(n)) return null;
  return n > min && n <= max ? n : null;
}

/** Python `:g` 风格数字格式化（去掉多余小数零） */
function g(n: number): string {
  return String(Number(n));
}

function validDate(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const [y, m, d] = value.split('-').map(Number);
  if (m < 1 || m > 12 || d < 1) return false;
  const days = [31, (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0 ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  return d <= days[m - 1];
}

export function seasonOf(dateStr = ''): string {
  const month = /^\d{4}-\d{2}-\d{2}$/.test(dateStr) ? Number(dateStr.slice(5, 7)) : new Date().getMonth() + 1;
  if (month >= 3 && month <= 5) return '春';
  if (month >= 6 && month <= 8) return '夏';
  if (month >= 9 && month <= 11) return '秋';
  return '冬';
}

/** 对应 planner.parse_brief_text：纯正则解析，不调用外部模型 */
export function parseBriefText(input: string): { draft: Partial<PlanBrief>; hints: string[] } {
  const raw = text(input, 300);
  const draft: Partial<PlanBrief> = { placeHints: [] };
  const hints: string[] = [];
  if (!raw) return { draft, hints };
  for (const [pattern, value] of ACTIVITY_PATTERNS) {
    if (pattern.test(raw)) {
      draft.activity = value;
      hints.push(`运动类型识别为「${value}」`);
      break;
    }
  }
  if (/半天|半日/.test(raw)) {
    draft.hours = 4;
    hints.push('时长识别为半天（约 4 小时）');
  }
  if (/一日|一天|单日|当日/.test(raw)) {
    draft.hours = 8;
    hints.push('时长识别为一日（约 8 小时）');
  }
  if (/周末|两天|2\s*天|两日/.test(raw)) {
    draft.hours = 16;
    hints.push('时长识别为周末两日（约 16 小时）');
  }
  const hoursMatch = raw.match(/(\d+(?:\.\d+)?)\s*(?:个)?小时/);
  if (hoursMatch) {
    draft.hours = Math.min(72, Number(hoursMatch[1]));
    hints.push(`时长识别为 ${g(draft.hours)} 小时`);
  }
  if (/新手|小白|第一次|零基础|没经验/.test(raw)) {
    draft.fitness = '新手';
    hints.push('体能自评识别为「新手」');
  } else if (/老手|大神|挑战|很强|常年/.test(raw)) {
    draft.fitness = '挑战';
    hints.push('体能自评识别为「挑战」');
  } else if (/进阶|经常|有经验/.test(raw)) {
    draft.fitness = '进阶';
    hints.push('体能自评识别为「进阶」');
  }
  if (/亲子|孩子|小孩|父母|老人|一家/.test(raw)) {
    draft.party = '家庭';
    hints.push('同行识别为「家庭」');
  } else if (/团队|俱乐部|社团|队伍|集体/.test(raw)) {
    draft.party = '团队';
    hints.push('同行识别为「团队」');
  } else if (/独自|一个人|单人|自己走/.test(raw)) {
    draft.party = '独行';
    hints.push('同行识别为「独行」');
  } else if (/朋友|同学|同伴|结伴|两人|几个人/.test(raw)) {
    draft.party = '朋友';
    hints.push('同行识别为「朋友」');
  }
  const budgetMatch = raw.match(/(?:预算|花费)\s*(\d{1,6})/);
  if (budgetMatch) {
    draft.budget = Number(budgetMatch[1]);
    hints.push(`预算识别为约 ${draft.budget} 元`);
  }
  const dateMatch = raw.match(/(20\d{2}-\d{2}-\d{2})/);
  if (dateMatch) {
    draft.date = dateMatch[1];
    hints.push(`出发日期识别为 ${draft.date}`);
  }
  const places = PLACE_WORDS.filter((word) => raw.includes(word));
  if (places.length) {
    hints.push(`目的地线索：${places.join('、')}`);
    draft.placeHints = places;
  }
  return { draft, hints };
}

/** 对应 planner.normalize_brief：非法值安全回退，query 解析结果作为缺省补充 */
export function normalizeBrief(rawInput: Raw | null | undefined): PlanBrief {
  const raw: Raw = rawInput || {};
  const query = text(raw.query, 300);
  const parsed = parseBriefText(query);
  const draft = parsed.draft;
  const activities = ['不限', ...ACTIVITIES];

  const pick = (key: string, allowed: string[], fallback = ''): string => {
    const value = text((raw as Raw)[key]) || text((draft as Raw)[key]);
    return allowed.includes(value) ? value : fallback;
  };

  let activity = pick('activity', activities, '不限');
  if (activity === '不限' && draft.activity) activity = draft.activity;
  const hoursRaw = raw.hours !== null && raw.hours !== undefined && raw.hours !== '' ? raw.hours : draft.hours;
  const budgetRaw = raw.budget !== null && raw.budget !== undefined && raw.budget !== '' ? raw.budget : draft.budget;
  const dateRaw = text(raw.date, 10) || text(draft.date, 10);
  const date = validDate(dateRaw) ? dateRaw : '';
  const ownedRaw = Array.isArray(raw.ownedGear) ? (raw.ownedGear as unknown[]) : [];
  const ownedGear: string[] = [];
  for (const item of ownedRaw) {
    const t = text(item, 20);
    if (t && !ownedGear.includes(t)) ownedGear.push(t);
  }
  return {
    routeId: text(raw.routeId, 80),
    query,
    parsedHints: parsed.hints,
    activity,
    hours: num(hoursRaw, 0.5, 72),
    fitness: pick('fitness', ['新手', '进阶', '挑战'], ''),
    date,
    party: pick('party', ['独行', '朋友', '家庭', '团队'], ''),
    budget: num(budgetRaw, 0, 100000),
    riskTolerance: pick('riskTolerance', ['保守', '均衡', '进取'], '均衡'),
    ownedGear: ownedGear.slice(0, 20),
    emergencyContact: text(raw.emergencyContact, 100),
    placeHints: draft.placeHints || [],
  };
}

/** 对应 planner.build_follow_ups：缺哪个条件补哪条追问（文案照抄后端） */
export function buildFollowUps(brief: PlanBrief): PlanResponse['followUps'] {
  const questions: PlanResponse['followUps'] = [];
  if (!brief.activity || brief.activity === '不限') {
    questions.push({ field: 'activity', question: '你倾向哪类户外运动？', options: [...ACTIVITIES] });
  }
  if (!brief.hours) {
    questions.push({ field: 'hours', question: '这次可支配的往返总时长大约几小时？', options: ['4', '6', '8', '12', '16'] });
  }
  if (!brief.fitness) {
    questions.push({ field: 'fitness', question: '你近期的体能自评更接近哪一档？', options: ['新手', '进阶', '挑战'] });
  }
  if (!brief.party) {
    questions.push({ field: 'party', question: '这次和谁同行？', options: ['独行', '朋友', '家庭', '团队'] });
  }
  if (!brief.date) {
    questions.push({ field: 'date', question: '计划哪天出发？（用于季节匹配与天气窗口）', options: [] });
  }
  return questions;
}

type Scored = {
  route: Route;
  score: number;
  breakdown: PlanOption['breakdown'];
  reasons: string[];
  cautions: string[];
  uncertainties: string[];
  confidence: string;
};

/** 对应 planner.score_route：五维评分 25/25/15/20/15，文案模板照抄 */
export function scoreRoute(route: Route, brief: PlanBrief): Omit<Scored, 'route'> {
  const userRank = FITNESS_RANK[brief.fitness || ''] ?? 2;
  const routeRank = FITNESS_RANK[route.difficulty || ''] ?? 2;
  const reasons: string[] = [];
  const cautions: string[] = [];
  const uncertainties = [...(route.uncertainty || [])];

  // 1) 体能匹配 25
  let fitness: number;
  if (!brief.fitness) {
    fitness = 14;
    uncertainties.push('未填写体能自评，暂按“进阶”均衡假设评分');
    reasons.push('体能自评缺失，按均衡强度估算');
  } else if (routeRank <= userRank) {
    fitness = 25;
    reasons.push(`体能匹配：路线难度「${route.difficulty}」不高于自评「${brief.fitness}」`);
  } else if (routeRank === userRank + 1) {
    fitness = 12;
    cautions.push(`路线难度「${route.difficulty}」高于自评「${brief.fitness}」一档，请评估体力或结伴`);
    reasons.push('体能略有挑战，建议预留更多休息时间');
  } else {
    fitness = 4;
    cautions.push(`路线难度「${route.difficulty}」明显高于自评「${brief.fitness}」，不建议单独尝试`);
    reasons.push('强度超出当前体能与经验范围');
  }

  // 2) 时间可行性 25
  const duration = Number(route.durationHours || 0);
  const hours = brief.hours;
  let timeScore: number;
  if (!hours) {
    timeScore = 14;
    uncertainties.push('未填写可用时长，无法精确判断能否按计划返程');
    reasons.push(`路线预计耗时约 ${g(duration)} 小时，请补充可支配时长`);
  } else {
    const ratio = duration / Number(hours);
    if (ratio <= 1) {
      timeScore = 25;
      reasons.push(`时间可行：预计 ${g(duration)}h ≤ 可支配 ${g(Number(hours))}h`);
    } else if (ratio <= 1.25) {
      timeScore = 14;
      cautions.push(`预计耗时 ${g(duration)}h 略超可支配 ${g(Number(hours))}h，需压缩休息或准备下撤`);
      reasons.push('时间偏紧，必须预留返程余量');
    } else {
      timeScore = 4;
      cautions.push(`预计耗时 ${g(duration)}h 超出可支配 ${g(Number(hours))}h，不建议完整走完`);
      reasons.push('时间明显不足，仅可考虑短距离下撤段');
    }
  }

  // 3) 季节适配 15
  const seasons = route.bestSeasons || [];
  let seasonScore: number;
  if (!brief.date) {
    seasonScore = 10;
    uncertainties.push('未选择出发日期，季节适配按当前月份估算');
    reasons.push(`当前季节与路线最佳季节（${seasons.join('/')}）作参考`);
  } else {
    const current = seasonOf(brief.date);
    if (seasons.includes(current)) {
      seasonScore = 15;
      reasons.push(`季节适配：${brief.date} 处于${current}季，属于推荐季节`);
    } else {
      seasonScore = 6;
      cautions.push(`出发季节为${current}季，不在路线推荐季节（${seasons.join('/')}）内`);
      reasons.push('非最佳季节，需重点复核天气与路况');
    }
  }

  // 4) 风险匹配 20
  const riskTable = RISK_SCORE[brief.riskTolerance || '均衡'] || RISK_SCORE['均衡'];
  const riskScore = riskTable[route.riskLevel || '中'] ?? 10;
  if (route.riskLevel === '高' && brief.riskTolerance === '保守') {
    cautions.push('路线风险等级「高」，与保守风险偏好不匹配');
  }
  reasons.push(`风险等级「${route.riskLevel}」与风险偏好「${brief.riskTolerance || '均衡'}」匹配度${riskScore >= 16 ? '较高' : '一般'}`);

  // 5) 补给、下撤与信号 15
  const exits = route.exits || [];
  const supplies = route.supplies || [];
  const signal = route.signal;
  const support = Math.min(6, exits.length * 3) + Math.min(4, supplies.length * 2) + (signal === '良好' ? 5 : signal === '一般' ? 3 : 1);
  reasons.push(`补给/下撤点 ${supplies.length} 处、撤离线 ${exits.length} 条，信号${signal}`);

  const total = fitness + timeScore + seasonScore + riskScore + support;
  let confidence = route.confidence || '中';
  if (total >= 78 && brief.fitness && brief.hours) {
    confidence = route.confidence === '低' ? '中' : '高';
  } else if (total < 50) {
    confidence = '低';
  }

  return {
    score: total,
    breakdown: { fitness, time: timeScore, season: seasonScore, risk: riskScore, support },
    reasons,
    cautions,
    uncertainties: [...new Set(uncertainties)],
    confidence,
  };
}

/** 对应 planner._filter_routes：先按活动类型过滤，再按目的地关键词匹配 */
export function filterRoutes(routes: Route[], brief: PlanBrief): { candidates: Route[]; note: string } {
  if (brief.routeId) {
    const candidates = routes.filter(r => r.id === brief.routeId);
    const conflict = candidates.length && brief.activity && !['不限', candidates[0].type].includes(brief.activity);
    return { candidates, note: !candidates.length ? '指定路线不存在或已下线' : conflict ? '运动类型与指定路线不一致，请核对条件。' : '' };
  }
  const candidates = routes.filter((route) => !brief.activity || brief.activity === '不限' || route.type === brief.activity);
  const query = brief.query || '';
  if (!query && !(brief.placeHints || []).length) return { candidates, note: '' };
  const keywords = new Set(brief.placeHints || []);
  for (const word of SHORT_PLACES) {
    if (query.includes(word)) keywords.add(word);
  }
  if (!keywords.size) return { candidates, note: '' };
  const matched = candidates.filter((route) => {
    const haystack = `${route.name}${route.region}${route.summary}${(route.highlights || []).join('')}`;
    return [...keywords].some((word) => haystack.includes(word));
  });
  if (matched.length) {
    return { candidates: matched, note: matched.length === 1 ? '已按目的地关键词筛选；如需更多备选可放宽目的地限制。' : '' };
  }
  return { candidates, note: '未找到与输入目的地直接匹配的路线，以下为同类型备选方案。' };
}

/** Python max()/min() 语义：并列时取迭代序第一个 */
function maxBy<T>(list: T[], key: (item: T) => number[]): T | undefined {
  return list.reduce<T | undefined>((best, cur) => {
    if (!best) return cur;
    const a = key(cur);
    const b = key(best);
    for (let i = 0; i < a.length; i++) {
      if (a[i] > b[i]) return cur;
      if (a[i] < b[i]) return best;
    }
    return best;
  }, undefined);
}
function minBy<T>(list: T[], key: (item: T) => number[]): T | undefined {
  return list.reduce<T | undefined>((best, cur) => {
    if (!best) return cur;
    const a = key(cur);
    const b = key(best);
    for (let i = 0; i < a.length; i++) {
      if (a[i] < b[i]) return cur;
      if (a[i] > b[i]) return best;
    }
    return best;
  }, undefined);
}

/** 对应 planner.recommend_routes：三方案去重选角（稳妥/挑战/保底撤退） */
export function recommendRoutes(brief: PlanBrief, routes: Route[] = SEED_ROUTES): { options: Omit<PlanOption, 'gear' | 'checklist' | 'emergencyCard'>[]; note: string } {
  const { candidates, note } = filterRoutes(routes, brief);
  const userRank = FITNESS_RANK[brief.fitness || ''] ?? 2;
  const hours = brief.hours;
  const scored: Scored[] = candidates.map((route) => ({ route, ...scoreRoute(route, brief) }));
  const byScore = [...scored].sort((a, b) => b.score - a.score || Number(a.route.durationHours) - Number(b.route.durationHours));
  const used = new Set<string>();
  const rank = (item: Scored) => FITNESS_RANK[item.route.difficulty || ''] ?? 2;

  const pick = (predicate: (item: Scored) => boolean, fallback?: (rest: Scored[]) => Scored | undefined): Scored | undefined => {
    let found = byScore.find((item) => !used.has(item.route.id) && predicate(item));
    if (!found && fallback) {
      const rest = scored.filter((item) => !used.has(item.route.id));
      found = rest.length ? fallback(rest) : undefined;
    }
    if (found) used.add(found.route.id);
    return found;
  };

  const steady = pick(
    (item) => rank(item) <= userRank && (!hours || Number(item.route.durationHours) <= Number(hours)),
    (rest) => maxBy(rest, (item) => [item.score]),
  );
  const steadyRank = steady ? rank(steady) : 1;
  const challenge = pick(
    (item) => rank(item) <= userRank + 1 && (!hours || Number(item.route.durationHours) <= Number(hours) * 1.15) && rank(item) >= steadyRank,
    (rest) => maxBy(rest, (item) => [Number(item.route.ascentM), item.score]),
  );
  const bailout = pick(
    () => true,
    (rest) => minBy(rest, (item) => [rank(item), Number(item.route.durationHours), Number(item.route.distanceKm || 0)]),
  );

  const roleData: [PlanOption['roleKey'], string, Scored | undefined][] = [
    ['steady', '稳妥方案', steady],
    ['challenge', '挑战方案', challenge],
    ['bailout', '保底撤退方案', bailout],
  ];
  const options: Omit<PlanOption, 'gear' | 'checklist' | 'emergencyCard'>[] = [];
  for (const [roleKey, role, item] of roleData) {
    if (!item) continue;
    options.push({
      roleKey,
      role,
      route: item.route,
      score: item.score,
      breakdown: item.breakdown,
      reasons: item.reasons,
      cautions: item.cautions,
      uncertainties: item.uncertainties,
      confidence: item.confidence,
      source: item.route.source,
      updatedAt: item.route.updatedAt,
    });
  }
  if (!options.length) {
    return { options: [], note: note || '当前条件下没有可推荐的路线，请放宽运动类型或补充需求。' };
  }
  return { options, note };
}

/* ============ 装备清单规则（照抄 backend/app/services/gear.py） ============ */

type GearDef = Omit<GearItem, 'owned' | 'quantity' | 'priority'>;

export const BASE_ITEMS: GearDef[] = [
  { id: 'offline-map-power', name: '离线地图与充电宝', category: '导航与电源', necessity: '必备', ownedTag: '导航', why: '山区信号不稳定，离线地图与持续供电是返程底线。', canRent: false, alt: '手机离线地图 + 充电宝；可另带纸质地图', priceRange: [100, 300] },
  { id: 'headlamp', name: '头灯与备用电量', category: '照明', necessity: '必备', ownedTag: '照明', why: '行程延误或天气突变时可能天黑，头灯解放双手更安全。', canRent: false, alt: '头灯 + 备用电池/充电仓', priceRange: [80, 300] },
  { id: 'water-food', name: '饮水与应急能量食品', category: '饮水与食品', necessity: '必备', ownedTag: '饮水', why: '按时长与强度准备饮水与高热量补给，并多备一份应急口粮。', canRent: false, alt: '水袋/水壶 + 能量棒、坚果、葡萄糖', priceRange: [30, 100] },
  { id: 'first-aid', name: '基础急救包', category: '急救与修护', necessity: '必备', ownedTag: '急救', why: '处理擦伤、水泡、扭伤与常见不适，含个人常用药。', canRent: false, alt: '成品急救包 + 个人常用药（遵医嘱）', priceRange: [50, 150] },
  { id: 'rain-layer', name: '轻便防雨层', category: '服装与防护', necessity: '必备', ownedTag: '防雨', why: '山地小气候多变，防雨层同时具备防风保温作用。', canRent: false, alt: '轻量冲锋衣或雨衣，避免一次性薄雨披', priceRange: [100, 400] },
  { id: 'sun-id', name: '防晒与个人证件', category: '防护与证件', necessity: '建议', ownedTag: '防晒', why: '高海拔与雪面紫外线强；证件与应急信息便于核验和联络。', canRent: false, alt: '防晒霜、遮阳帽、证件与少量现金', priceRange: [20, 80] },
];

export const BY_ACTIVITY: Record<string, GearDef[]> = {
  徒步登山: [
    { id: 'hiking-shoes', name: '防滑徒步鞋', category: '鞋靴与足部', necessity: '必备', ownedTag: '鞋靴', why: '抓地与支撑是湿滑石阶、土路和碎石路的基本保障。', canRent: true, alt: '鞋底齿纹清晰的徒步鞋/越野跑鞋；不合脚时先磨合', priceRange: [300, 900] },
    { id: 'quickdry-socks', name: '速干层与备用袜', category: '鞋靴与足部', necessity: '必备', ownedTag: '鞋靴', why: '保持足部干爽，降低水泡与磨伤风险。', canRent: false, alt: '速干排汗袜 + 备用一双，勿穿纯棉厚袜', priceRange: [40, 150] },
    { id: 'daypack', name: '15–25L 日用背包', category: '背负系统', necessity: '建议', ownedTag: '背包', why: '合理分担负重，解放双手并固定装备。', canRent: true, alt: '有腰带与胸带的轻量背包，配防雨罩', priceRange: [150, 500] },
  ],
  越野跑: [
    { id: 'trail-shoes', name: '越野跑鞋', category: '鞋靴与足部', necessity: '必备', ownedTag: '鞋靴', why: '抓地大底与包裹性对碎石、土路和下坡保护关键。', canRent: false, alt: '齿纹较深的越野跑鞋，赛前充分磨合', priceRange: [400, 1200] },
    { id: 'trail-vest', name: '越野水袋包', category: '背负系统', necessity: '必备', ownedTag: '背包', why: '贴身携带水、能量补给、急救毯与手机。', canRent: true, alt: '5L 左右越野背心包，含水壶/软水袋', priceRange: [200, 700] },
    { id: 'energy-gel', name: '能量胶与盐丸', category: '饮水与食品', necessity: '建议', ownedTag: '饮水', why: '长时间越野需按计划补充碳水与电解质。', canRent: false, alt: '按每小时 30–60g 碳水准备，结合个人肠胃测试', priceRange: [30, 120] },
  ],
  骑行: [
    { id: 'helmet', name: '骑行头盔', category: '专项装备', necessity: '必备', ownedTag: '骑行头盔', why: '头部保护是骑行底线装备。', canRent: true, alt: '通过安全认证的自行车头盔', priceRange: [150, 600] },
    { id: 'bike-lights', name: '前后车灯', category: '照明', necessity: '必备', ownedTag: '照明', why: '隧道、阴影与延误至傍晚都需要主动照明和警示。', canRent: false, alt: '前灯 + 红色尾灯，检查续航', priceRange: [60, 250] },
    { id: 'repair-kit', name: '补胎工具与备用内胎', category: '修护工具', necessity: '必备', ownedTag: '修车', why: '远离补给点的扎胎需要能自行处理。', canRent: false, alt: '撬胎棒、补胎片、便携打气筒、备用内胎', priceRange: [50, 150] },
  ],
  滑雪: [
    { id: 'ski-helmet', name: '头盔与护具', category: '专项装备', necessity: '必备', ownedTag: '雪具', why: '冰雪运动摔倒冲击大，头盔、护腕护臀不可省略。', canRent: true, alt: '雪场可租赁，确认尺码与消毒情况', priceRange: [200, 800] },
    { id: 'goggles', name: '雪镜与防晒', category: '服装与防护', necessity: '必备', ownedTag: '雪镜', why: '雪面反光强、风雪天能见度低。', canRent: true, alt: '防雾雪镜 + 高倍防晒唇膏', priceRange: [150, 600] },
    { id: 'warm-gloves', name: '防水保暖手套', category: '服装与防护', necessity: '必备', ownedTag: '保暖', why: '低温与摔倒时手部最先失温或受伤。', canRent: true, alt: '防水滑雪手套，备用一副', priceRange: [100, 400] },
  ],
  自驾: [
    { id: 'car-safety', name: '车辆防滑链与三角警示牌', category: '专项装备', necessity: '必备', ownedTag: '车载', why: '高原垭口雨雪结冰与临时停车都需要。', canRent: true, alt: '适配轮胎规格的防滑链、反光背心、警示牌', priceRange: [150, 500] },
    { id: 'offline-nav', name: '离线地图与纸质应急卡', category: '导航与电源', necessity: '必备', ownedTag: '导航', why: '信号盲区需提前下载离线地图并记录路线与联系人。', canRent: false, alt: '离线导航 App + 纸质行程卡', priceRange: [0, 50] },
  ],
  攀岩: [
    { id: 'climb-helmet', name: '攀岩头盔', category: '专项装备', necessity: '必备', ownedTag: '绳索', why: '落石与脱落时保护头部。', canRent: true, alt: 'UIAA/CE 认证攀岩头盔', priceRange: [200, 600] },
    { id: 'climb-harness', name: '安全带与主锁', category: '专项装备', necessity: '必备', ownedTag: '绳索', why: '攀登与保护的基础装备，需检查磨损与认证。', canRent: true, alt: '坐式安全带、丝扣主锁、保护器', priceRange: [300, 900] },
    { id: 'climb-shoes', name: '攀岩鞋与镁粉', category: '鞋靴与足部', necessity: '建议', ownedTag: '鞋靴', why: '提升踩点稳定性，镁粉保持手部干燥。', canRent: true, alt: '入门级攀岩鞋 + 镁粉袋', priceRange: [200, 600] },
  ],
  水上: [
    { id: 'swim-sun', name: '防晒衣与防水防晒', category: '服装与防护', necessity: '必备', ownedTag: '防晒', why: '水面反射紫外线强，长时间暴露易晒伤。', canRent: false, alt: '长袖防晒衣 + 海洋友好防晒', priceRange: [80, 300] },
    { id: 'beach-shoes', name: '沙滩鞋/防割鞋', category: '鞋靴与足部', necessity: '建议', ownedTag: '鞋靴', why: '礁石与贝壳可能割伤足底。', canRent: false, alt: '包趾沙滩鞋或潜水袜', priceRange: [50, 200] },
    { id: 'float-aid', name: '合规浮具/救生衣', category: '专项装备', necessity: '必备', ownedTag: '水上', why: '水上运动必须确认浮具与俱乐部安全规则。', canRent: true, alt: '浮袖/救生衣（按现场要求）', priceRange: [80, 300] },
  ],
};

export const GEAR_CATEGORIES = ['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他'];

function needsColdKit(route: Route): boolean {
  const region = String(route.region || '');
  return ['川', '甘孜', '江西'].some((part) => region.includes(part)) || ['滑雪', '自驾'].includes(route.type) || route.riskLevel === '高';
}

/** 对应 gear.build_gear_list：场景—能力—装备三层规则 + 缺口优先级 + 预算区间 */
export function buildGearList(route: Route, brief: PlanBrief): GearList {
  const items: GearDef[] = BASE_ITEMS.map((item) => ({ ...item }));
  const existingIds = new Set(items.map((item) => item.id));
  const add = (item: GearDef) => {
    if (!existingIds.has(item.id)) {
      items.push({ ...item });
      existingIds.add(item.id);
    }
  };
  for (const item of BY_ACTIVITY[String(route.type)] || []) add(item);

  if (route.packStyle === '重装' || Number(route.durationHours || 0) >= 10) {
    add({ id: 'big-pack', name: '45–60L 重装背包', category: '背负系统', necessity: '必备', ownedTag: '背包', why: '长线或重装需携带露营、保暖与补给，背负系统决定舒适与安全。', canRent: true, alt: '有腰封与背负调节的登山包 + 防雨罩', priceRange: [400, 1200] });
    add({ id: 'camp-kit', name: '露营与睡眠装备', category: '露营装备', necessity: '建议', ownedTag: '露营', why: '长线若遇延误或计划营地扎营，需要适温睡袋与防潮垫。', canRent: true, alt: '按温标选择睡袋、轻量帐篷、头灯与炊具', priceRange: [800, 2500] });
  }
  if (needsColdKit(route)) {
    add({ id: 'insulation', name: '保暖中层与帽手套', category: '服装与防护', necessity: '必备', ownedTag: '保暖', why: '低温、大风或高海拔环境需分层保暖，预防失温。', canRent: false, alt: '抓绒/羽绒中层、保暖帽、手套', priceRange: [150, 600] });
    add({ id: 'emergency-blanket', name: '应急保温毯', category: '急救与修护', necessity: '建议', ownedTag: '急救', why: '低成本、轻量，用于等待救援或意外滞留时保温。', canRent: false, alt: '铝膜应急毯 + 哨子', priceRange: [10, 50] });
  }
  if (route.riskLevel === '高') {
    add({ id: 'comm-redundancy', name: '通信冗余（哨子/卫星通信）', category: '导航与电源', necessity: '建议', ownedTag: '通信', why: '高风险或信号弱路段需要多一种求助方式。', canRent: true, alt: '高频哨 + 可选卫星通信器/对讲机', priceRange: [20, 3000] });
  }
  if (['家庭', '团队'].includes(brief.party)) {
    add({ id: 'group-kit', name: '团队公共补给与常用药品', category: '急救与修护', necessity: '建议', ownedTag: '急救', why: '多人同行需统一携带公共药品、补给与应急联络信息。', canRent: false, alt: '按人数分配公共装备，明确领队与收队', priceRange: [50, 200] });
  }

  const ownedRaw = brief.ownedGear || [];
  const ownedSet = new Set(ownedRaw.map((tag) => String(tag)));
  const enriched: GearItem[] = items.map((item) => ({
    ...item,
    quantity: 1,
    owned: ownedSet.has(item.ownedTag) || ownedSet.has(item.name),
  }));
  const order: Record<string, number> = { 必备: 0, 建议: 1, 可选: 2 };
  enriched.sort((a, b) => (order[a.necessity] ?? 9) - (order[b.necessity] ?? 9));
  const gaps = enriched.filter((item) => !item.owned && item.necessity !== '可选');
  gaps.forEach((item, index) => {
    item.priority = index + 1;
  });
  const estimated = {
    low: gaps.reduce((sum, item) => sum + item.priceRange[0], 0),
    high: gaps.reduce((sum, item) => sum + item.priceRange[1], 0),
  };
  const notes = [
    '清单为行前决策参考，不替代属地管理方、景区或专业向导要求。',
    '优先补齐“必备”缺口；可租赁或借用替代项后再决定是否购买。',
  ];
  if (route.riskLevel === '高') notes.push('该路线风险等级较高：请结伴同行、确认通信方案并遵循现场专业人员指引。');
  if (['攀岩', '水上', '滑雪'].includes(route.type)) notes.push('高风险运动须在专业人员/教练指导下进行，并遵守场地规则。');

  return {
    items: enriched,
    gaps,
    summary: {
      total: enriched.length,
      owned: enriched.filter((item) => item.owned).length,
      missingRequired: gaps.filter((item) => item.necessity === '必备').length,
      estimatedCost: estimated,
    },
    notes,
  };
}

/** 对应 planner.build_checklist：固定 10 项，detail 内插路线区域/救援电话/最近撤离线 */
export function buildChecklist(route: Route): ChecklistItem[] {
  const exits = route.exits || [];
  const rescue = route.rescue || { name: '', phone: '' };
  const items: [string, string, string][] = [
    ['check-open', '核对开放状态与预约', `确认 ${route.region} 属地公告、景区开放与限流规则（以官方为准）`],
    ['check-weather', '复核天气窗口与预警', '查看降水、风力、气温与预警；雷雨、大风、暴雨预警时调整或取消'],
    ['check-route', '告知行程与紧急联系人', '把路线、返回时间、集合点与紧急联系人留给未同行人员'],
    ['check-offline', '离线地图与轨迹', '下载离线地图，确认手机与备用电源电量'],
    ['check-light', '照明与备用电源', '头灯/手电、充电宝与备用电池可用'],
    ['check-water', '饮水与食品', '按个人消耗与时长准备饮水与高热量应急口粮'],
    ['check-gear', '鞋袜与防雨保暖', '检查鞋底抓地、备用袜、防雨层与保暖层'],
    ['check-aid', '急救与个人药品', '急救包、创可贴、个人常用药与保温毯'],
    ['check-emergency', '应急卡与当地救援电话', `记录紧急联系人、集合时间、最近救援点与当地救援方式（${rescue.phone || '以现场标识为准'}）`],
    ['check-exit', '确认撤离线', `牢记最近撤离线：${exits[0] || '以现场标识为准'}`],
  ];
  return items.map(([id, label, detail]) => ({ id, label, detail, done: false }));
}

/** 对应 planner.build_emergency_card */
export function buildEmergencyCard(route: Route, brief: PlanBrief): EmergencyCard {
  return {
    contact: brief.emergencyContact || '（请填写紧急联系人姓名与电话）',
    meetingPoint: '（请与同行者约定集合点与最晚返程时间）',
    routeName: route.name,
    region: route.region,
    planSummary: `${route.distanceKm} km · 爬升 ${route.ascentM} m · 预计 ${route.durationHours} h · 风险${route.riskLevel}`,
    nearestRescue: route.rescue,
    exits: route.exits || [],
    boundary: '紧急通知依赖通信条件，可能失败；遇险请第一时间拨打当地救援电话并向同行者求助，本平台不替代专业救援。',
  };
}

/** ISO 毫秒时间戳（Z 结尾，与后端一致） */
export function nowIso(): string {
  return new Date().toISOString();
}

/**
 * 对应 planner.build_plan：完整 PlanResponse（weather/ai 由 demo-client 附加）。
 * routes 参数供演示面板「规划返回空方案」注入空数组。
 */
export function buildPlan(raw: Raw | null | undefined, routes: Route[] = SEED_ROUTES): PlanResponse {
  const brief = normalizeBrief(raw);
  const followUps = buildFollowUps(brief);
  const result = recommendRoutes(brief, routes);
  const options: PlanOption[] = result.options.map((option) => ({
    ...option,
    gear: buildGearList(option.route, brief),
    checklist: buildChecklist(option.route),
    emergencyCard: buildEmergencyCard(option.route, brief),
  }));
  const preliminary = !brief.activity || brief.activity === '不限' || !brief.hours || !brief.fitness;
  const conditions = [
    { key: 'activity', label: '运动类型', value: brief.activity || '不限' },
    { key: 'hours', label: '可支配时长', value: brief.hours ? `${g(Number(brief.hours))} 小时` : '未填写' },
    { key: 'fitness', label: '体能自评', value: brief.fitness || '未填写' },
    { key: 'date', label: '出发日期', value: brief.date || '未选择' },
    { key: 'party', label: '同行情况', value: brief.party || '未填写' },
    { key: 'riskTolerance', label: '风险偏好', value: brief.riskTolerance || '均衡' },
    { key: 'ownedGear', label: '已有装备', value: (brief.ownedGear || []).join('、') || '未填写' },
  ];
  const top = options[0];
  let summaryText: string;
  if (top) {
    const cautionText = top.cautions.length ? `需注意：${top.cautions.join('；')}。` : '';
    summaryText = `首选「${top.route.name}」（${top.role}，匹配分 ${top.score}）：${top.route.summary} ${cautionText}`;
  } else {
    summaryText = '当前信息不足或条件过严，暂无法给出可执行方案，请补充左侧条件后重试。';
  }
  return {
    brief,
    conditions,
    followUps,
    preliminary,
    note: result.note || '',
    options,
    summary: {
      headline: top ? `为你生成 ${options.length} 套可解释方案` : '需要补充更多条件',
      text: summaryText,
      basis: top ? top.reasons.slice(0, 4) : [],
    },
    boundaries: BOUNDARY_NOTES,
    generatedAt: nowIso(),
  };
}