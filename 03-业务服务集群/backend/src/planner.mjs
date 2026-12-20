/**
 * 规划引擎（planner.mjs）
 * 职责：把用户填写或自然语言输入的需求规范化为“决策条件”，基于路线库做可解释打分，
 * 输出 稳妥 / 挑战 / 保底撤退 三套方案，并生成出发检查单与应急卡片。
 * 原则：规则引擎负责“能不能、是否超限、缺什么”；所有评分均返回分项依据、不确定项与数据来源，
 * 不使用黑盒模型做安全结论。
 */
import { ACTIVITY_TYPES } from './seed-routes.mjs';
import { buildGearList } from './gear.mjs';

export const BOUNDARY_NOTES = [
  '本平台是行前规划与安全辅助工具，不是导航、专业向导或救援机构，不构成通行许可或安全承诺。',
  '路线开放状态、预约、封路、天气与高风险信息必须由用户出发前向属地管理方、景区和气象部门再次核实。',
  'AI 生成的路线、装备与建议由规则引擎校验兜底；信息不足时仅提供初步方案并标注不确定项。',
  '装备清单为通用规则参考；高风险运动（攀岩、滑雪、水上、高原自驾）须遵循专业人员与场地规则。',
  '数据来源与更新时间随每条路线展示；演示数据不应当作实时官方结论。',
];

const FITNESS_RANK = { 新手: 1, 进阶: 2, 挑战: 3 };
const RISK_TOLERANCE_SCORE = {
  保守: { 低: 20, 中: 12, 高: 3 },
  均衡: { 低: 20, 中: 16, 高: 6 },
  进取: { 低: 18, 中: 18, 高: 12 },
};

/** 把任意输入压成安全的短字符串，防止超长/异常内容进入规则引擎。 */
function text(value, max = 80) {
  return typeof value === 'string' ? value.trim().slice(0, max) : '';
}

/** 计算给定日期（YYYY-MM-DD）或当前时间所在的季节。 */
export function seasonOf(dateStr) {
  const month = dateStr ? Number(dateStr.slice(5, 7)) : new Date().getMonth() + 1;
  if (month >= 3 && month <= 5) return '春';
  if (month >= 6 && month <= 8) return '夏';
  if (month >= 9 && month <= 11) return '秋';
  return '冬';
}

/** 从自然语言里提取结构化需求（规则解析，不调用外部模型）。 */
export function parseBriefText(input) {
  const raw = text(input, 300);
  const draft = {};
  const hints = [];
  if (!raw) return { draft, hints };

  const activityMap = [
    [/越野跑|trail\s*run|跑山/i, '越野跑'],
    [/徒步|登山|爬山|穿越|hiking/i, '徒步登山'],
    [/骑行|骑车|单车|cycling/i, '骑行'],
    [/滑雪|单板|双板|ski/i, '滑雪'],
    [/自驾|开车|公路旅行/i, '自驾'],
    [/攀岩|岩场|climb/i, '攀岩'],
    [/冲浪|潜水|水上|桨板|皮划艇/i, '水上'],
  ];
  for (const [pattern, value] of activityMap) {
    if (pattern.test(raw)) { draft.activity = value; hints.push(`运动类型识别为「${value}」`); break; }
  }
  if (/半天|半日/.test(raw)) { draft.hours = 4; hints.push('时长识别为半天（约 4 小时）'); }
  if (/一日|一天|单日|当日/.test(raw)) { draft.hours = 8; hints.push('时长识别为一日（约 8 小时）'); }
  if (/周末|两天|2\s*天|两日/.test(raw)) { draft.hours = 16; hints.push('时长识别为周末两日（约 16 小时）'); }
  const hoursMatch = raw.match(/(\d+(?:\.\d+)?)\s*(?:个)?小时/);
  if (hoursMatch) { draft.hours = Math.min(72, Number(hoursMatch[1])); hints.push(`时长识别为 ${draft.hours} 小时`); }

  if (/新手|小白|第一次|零基础|没经验/.test(raw)) { draft.fitness = '新手'; hints.push('体能自评识别为「新手」'); }
  else if (/老手|大神|挑战|很强|常年/.test(raw)) { draft.fitness = '挑战'; hints.push('体能自评识别为「挑战」'); }
  else if (/进阶|经常|有经验/.test(raw)) { draft.fitness = '进阶'; hints.push('体能自评识别为「进阶」'); }

  if (/亲子|孩子|小孩|父母|老人|一家/.test(raw)) { draft.party = '家庭'; hints.push('同行识别为「家庭」'); }
  else if (/团队|俱乐部|社团|队伍|集体/.test(raw)) { draft.party = '团队'; hints.push('同行识别为「团队」'); }
  else if (/独自|一个人|单人|自己走/.test(raw)) { draft.party = '独行'; hints.push('同行识别为「独行」'); }
  else if (/朋友|同学|同伴|结伴|两人|几个人/.test(raw)) { draft.party = '朋友'; hints.push('同行识别为「朋友」'); }

  const budgetMatch = raw.match(/(?:预算|花费)\s*(\d{1,6})/);
  if (budgetMatch) { draft.budget = Number(budgetMatch[1]); hints.push(`预算识别为约 ${draft.budget} 元`); }
  const dateMatch = raw.match(/(20\d{2}-\d{2}-\d{2})/);
  if (dateMatch) { draft.date = dateMatch[1]; hints.push(`出发日期识别为 ${draft.date}`); }

  // 目的地关键词：直接匹配路线名/地区的核心词，交由路线筛选处理。
  const placeWords = ['嵩山', '三皇寨', '少林寺', '武功山', '金顶', '莫干山', '香山', '植物园', '麦理浩径', '西贡', '千岛湖', '崇礼', '太舞', '折多山', '康定', '阳朔', '日月湾', '万宁'];
  const places = placeWords.filter((word) => raw.includes(word));
  if (places.length) hints.push(`目的地线索：${places.join('、')}`);
  draft.placeHints = places;
  return { draft, hints };
}

/** 规范化请求体为稳定的决策条件结构。 */
export function normalizeBrief(input = {}) {
  const raw = input && typeof input === 'object' ? input : {};
  const query = text(raw.query, 300);
  const parsed = parseBriefText(query);
  const pick = (key, allowed, fallback = '') => {
    const value = text(raw[key], 40) || text(parsed.draft[key], 40);
    return allowed.includes(value) ? value : fallback;
  };
  const numberOrNull = (value, min, max) => {
    const n = Number(value);
    return Number.isFinite(n) && n > min && n <= max ? n : null;
  };
  const dateRaw = text(raw.date, 10) || text(parsed.draft.date, 10);
  const date = /^\d{4}-\d{2}-\d{2}$/.test(dateRaw) && Number.isFinite(Date.parse(dateRaw)) ? dateRaw : '';
  const ownedGear = Array.isArray(raw.ownedGear)
    ? [...new Set(raw.ownedGear.map((item) => text(String(item), 20)).filter(Boolean))].slice(0, 20)
    : [];
  return {
    query,
    parsedHints: parsed.hints,
    activity: pick('activity', ACTIVITY_TYPES, '不限'),
    hours: numberOrNull(raw.hours ?? parsed.draft.hours, 0.5, 72),
    fitness: pick('fitness', ['新手', '进阶', '挑战'], ''),
    date,
    party: pick('party', ['独行', '朋友', '家庭', '团队'], ''),
    budget: numberOrNull(raw.budget ?? parsed.draft.budget, 0, 100000),
    riskTolerance: pick('riskTolerance', ['保守', '均衡', '进取'], '均衡'),
    ownedGear,
    emergencyContact: text(raw.emergencyContact, 100),
    placeHints: Array.isArray(parsed.draft.placeHints) ? parsed.draft.placeHints : [],
  };
}

/** 根据缺失的关键字段生成“追问补全”提示。 */
export function buildFollowUps(brief) {
  const questions = [];
  if (!brief.activity || brief.activity === '不限') {
    questions.push({ field: 'activity', question: '你倾向哪类户外运动？', options: [...ACTIVITY_TYPES] });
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

/** 计算单条路线在给定条件下的可解释得分（满分 100）。 */
export function scoreRoute(route, brief) {
  const userRank = brief.fitness ? FITNESS_RANK[brief.fitness] : 2;
  const routeRank = FITNESS_RANK[route.difficulty] || 2;
  const reasons = [];
  const cautions = [];
  const uncertainties = [...route.uncertainty];

  // 1) 体能匹配（25 分）
  let fitness;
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

  // 2) 时间可行性（25 分）
  let time;
  if (!brief.hours) {
    time = 14;
    uncertainties.push('未填写可用时长，无法精确判断能否按计划返程');
    reasons.push(`路线预计耗时约 ${route.durationHours} 小时，请补充可支配时长`);
  } else {
    const ratio = route.durationHours / brief.hours;
    if (ratio <= 1) {
      time = 25;
      reasons.push(`时间可行：预计 ${route.durationHours}h ≤ 可支配 ${brief.hours}h`);
    } else if (ratio <= 1.25) {
      time = 14;
      cautions.push(`预计耗时 ${route.durationHours}h 略超可支配 ${brief.hours}h，需压缩休息或准备下撤`);
      reasons.push('时间偏紧，必须预留返程余量');
    } else {
      time = 4;
      cautions.push(`预计耗时 ${route.durationHours}h 超出可支配 ${brief.hours}h，不建议完整走完`);
      reasons.push('时间明显不足，仅可考虑短距离下撤段');
    }
  }

  // 3) 季节适配（15 分）
  let season;
  if (!brief.date) {
    season = 10;
    uncertainties.push('未选择出发日期，季节适配按当前月份估算');
    reasons.push(`当前季节与路线最佳季节（${route.bestSeasons.join('/')}）作参考`);
  } else {
    const current = seasonOf(brief.date);
    if (route.bestSeasons.includes(current)) {
      season = 15;
      reasons.push(`季节适配：${brief.date} 处于${current}季，属于推荐季节`);
    } else {
      season = 6;
      cautions.push(`出发季节为${current}季，不在路线推荐季节（${route.bestSeasons.join('/')}）内`);
      reasons.push('非最佳季节，需重点复核天气与路况');
    }
  }

  // 4) 风险匹配（20 分）
  const riskTable = RISK_TOLERANCE_SCORE[brief.riskTolerance] || RISK_TOLERANCE_SCORE.均衡;
  const risk = riskTable[route.riskLevel] ?? 10;
  if (route.riskLevel === '高' && brief.riskTolerance === '保守') {
    cautions.push('路线风险等级「高」，与保守风险偏好不匹配');
  }
  reasons.push(`风险等级「${route.riskLevel}」与风险偏好「${brief.riskTolerance}」匹配度${risk >= 16 ? '较高' : '一般'}`);

  // 5) 补给、下撤与信号（15 分）
  const exitScore = Math.min(6, route.exits.length * 3);
  const supplyScore = Math.min(4, route.supplies.length * 2);
  const signalScore = route.signal === '良好' ? 5 : route.signal === '一般' ? 3 : 1;
  const support = exitScore + supplyScore + signalScore;
  reasons.push(`补给/下撤点 ${route.supplies.length} 处、撤离线 ${route.exits.length} 条，信号${route.signal}`);

  const total = Math.round(fitness + time + season + risk + support);
  let confidence = route.confidence;
  if (total >= 78 && brief.fitness && brief.hours) confidence = route.confidence === '低' ? '中' : '高';
  else if (total < 50) confidence = '低';

  return {
    score: total,
    breakdown: { fitness, time, season, risk, support },
    reasons,
    cautions,
    uncertainties: [...new Set(uncertainties)],
    confidence,
  };
}

/** 从自然语言与关键词中筛出候选路线。 */
function filterRoutes(routes, brief) {
  let candidates = routes.filter((route) => brief.activity === '不限' || route.type === brief.activity);
  const query = brief.query;
  if (!query && !brief.placeHints?.length) return { candidates, note: '' };

  const keywords = new Set([...(brief.placeHints || [])]);
  ['嵩山', '武功山', '莫干山', '香山', '麦理浩径', '千岛湖', '崇礼', '折多山', '阳朔', '日月湾'].forEach((word) => {
    if (query.includes(word)) keywords.add(word);
  });
  if (!keywords.size) return { candidates, note: '' };

  const matched = candidates.filter((route) => [...keywords].some((word) =>
    `${route.name}${route.region}${route.summary}${route.highlights.join('')}`.includes(word)));
  if (matched.length) {
    return { candidates: matched, note: matched.length === 1 ? '已按目的地关键词筛选；如需更多备选可放宽目的地限制。' : '' };
  }
  return { candidates, note: '未找到与输入目的地直接匹配的路线，以下为同类型备选方案。' };
}

/**
 * 生成路线方案：稳妥 / 挑战 / 保底撤退，每套方案附带评分依据与不确定项。
 */
export function recommendRoutes(brief, routes) {
  const { candidates, note } = filterRoutes(routes, brief);
  const userRank = brief.fitness ? FITNESS_RANK[brief.fitness] : 2;
  const hours = brief.hours || null;

  const scored = candidates.map((route) => ({
    route,
    ...scoreRoute(route, brief),
  }));

  const byScore = [...scored].sort((a, b) => b.score - a.score || a.route.durationHours - b.route.durationHours);
  const used = new Set();
  const pick = (predicate, fallbackSort) => {
    let found = byScore.find((item) => !used.has(item.route.id) && predicate(item));
    if (!found && fallbackSort) found = [...scored].filter((item) => !used.has(item.route.id)).sort(fallbackSort)[0];
    if (found) used.add(found.route.id);
    return found || null;
  };

  const steady = pick(
    (item) => (FITNESS_RANK[item.route.difficulty] || 2) <= userRank && (!hours || item.route.durationHours <= hours),
    (a, b) => b.score - a.score,
  );
  const challenge = pick(
    (item) => (FITNESS_RANK[item.route.difficulty] || 2) <= userRank + 1
      && (!hours || item.route.durationHours <= hours * 1.15)
      && (FITNESS_RANK[item.route.difficulty] || 2) >= (FITNESS_RANK[steady?.route.difficulty] || 1),
    (a, b) => b.route.ascentM - a.route.ascentM || b.score - a.score,
  );
  const bailout = pick(
    () => true,
    (a, b) => (FITNESS_RANK[a.route.difficulty] - FITNESS_RANK[b.route.difficulty])
      || (a.route.durationHours - b.route.durationHours) || (a.route.distanceKm - b.route.distanceKm),
  );

  const roleData = [
    ['steady', '稳妥方案', steady],
    ['challenge', '挑战方案', challenge],
    ['bailout', '保底撤退方案', bailout],
  ].filter(([, , item]) => item);

  const options = roleData.map(([roleKey, role, item]) => ({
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
  }));

  if (!options.length) {
    return { options: [], note: '当前条件下没有可推荐的路线，请放宽运动类型或补充需求。' };
  }
  // 当稳妥与挑战指向同一条路线时（候选较少），用角色说明区分并保留唯一条目。
  return { options, note };
}

/** 生成出发前检查单（可在前端逐项勾选）。 */
export function buildChecklist(route) {
  const items = [
    ['check-open', '核对开放状态与预约', `确认 ${route.region} 属地公告、景区开放与限流规则（以官方为准）`],
    ['check-weather', '复核天气窗口与预警', '查看降水、风力、气温与预警；雷雨、大风、暴雨预警时调整或取消'],
    ['check-route', '告知行程与紧急联系人', '把路线、返回时间、集合点与紧急联系人留给未同行人员'],
    ['check-offline', '离线地图与轨迹', '下载离线地图，确认手机与备用电源电量'],
    ['check-light', '照明与备用电源', '头灯/手电、充电宝与备用电池可用'],
    ['check-water', '饮水与食品', '按个人消耗与时长准备饮水与高热量应急口粮'],
    ['check-gear', '鞋袜与防雨保暖', '检查鞋底抓地、备用袜、防雨层与保暖层'],
    ['check-aid', '急救与个人药品', '急救包、创可贴、个人常用药与保温毯'],
    ['check-emergency', '应急卡与当地救援电话', `记录紧急联系人、集合时间、最近救援点与当地救援方式（${route.rescue.phone}）`],
    ['check-exit', '确认撤离线', `牢记最近撤离线：${route.exits[0] || '以现场标识为准'}`],
  ];
  return items.map(([id, label, detail]) => ({ id, label, detail, done: false }));
}

/** 生成应急卡片（用户可保存、打印或截图）。 */
export function buildEmergencyCard(route, brief) {
  return {
    contact: brief.emergencyContact || '（请填写紧急联系人姓名与电话）',
    meetingPoint: '（请与同行者约定集合点与最晚返程时间）',
    routeName: route.name,
    region: route.region,
    planSummary: `${route.distanceKm} km · 爬升 ${route.ascentM} m · 预计 ${route.durationHours} h · 风险${route.riskLevel}`,
    nearestRescue: route.rescue,
    exits: route.exits,
    boundary: '紧急通知依赖通信条件，可能失败；遇险请第一时间拨打当地救援电话并向同行者求助，本平台不替代专业救援。',
  };
}

/** 组合单条路线方案的行前详情（装备、检查单、应急卡）。 */
export function attachOptionDetail(option, brief) {
  const gear = buildGearList(option.route, brief);
  return {
    ...option,
    gear,
    checklist: buildChecklist(option.route),
    emergencyCard: buildEmergencyCard(option.route, brief),
  };
}

/** 生成整体规划结果（不含天气；天气由服务层异步补充）。 */
export function buildPlan(input, routes) {
  const brief = normalizeBrief(input);
  const followUps = buildFollowUps(brief);
  const { options, note } = recommendRoutes(brief, routes);
  const enriched = options.map((option) => attachOptionDetail(option, brief));
  const preliminary = !brief.activity || brief.activity === '不限' ? true : !brief.hours || !brief.fitness;
  const conditions = [
    { key: 'activity', label: '运动类型', value: brief.activity === '不限' ? '不限' : brief.activity },
    { key: 'hours', label: '可支配时长', value: brief.hours ? `${brief.hours} 小时` : '未填写' },
    { key: 'fitness', label: '体能自评', value: brief.fitness || '未填写' },
    { key: 'date', label: '出发日期', value: brief.date || '未选择' },
    { key: 'party', label: '同行情况', value: brief.party || '未填写' },
    { key: 'riskTolerance', label: '风险偏好', value: brief.riskTolerance },
    { key: 'ownedGear', label: '已有装备', value: brief.ownedGear.length ? brief.ownedGear.join('、') : '未填写' },
  ];
  const top = enriched[0];
  const summaryText = top
    ? `首选「${top.route.name}」（${top.role}，匹配分 ${top.score}）：${top.route.summary} ${top.cautions.length ? `需注意：${top.cautions.join('；')}。` : ''}`
    : '当前信息不足或条件过严，暂无法给出可执行方案，请补充左侧条件后重试。';

  return {
    brief,
    conditions,
    followUps,
    preliminary,
    note,
    options: enriched,
    summary: {
      headline: top ? `为你生成 ${enriched.length} 套可解释方案` : '需要补充更多条件',
      text: summaryText,
      basis: top ? top.reasons.slice(0, 4) : [],
    },
    boundaries: BOUNDARY_NOTES,
    generatedAt: new Date().toISOString(),
  };
}
