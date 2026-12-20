/**
 * 业务规则补充模块（ledger.mjs）
 * 职责：装备账本的指标计算（次均/每公里成本、健康与更换提示）与行程报告生成，
 * 沿用商业企划案“装备账本”的投入、使用、成本、体验四个维度，保持可解释。
 */
export const GEAR_CATEGORIES = ['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他'];
const round = (v, d = 2) => Number(Number(v).toFixed(d));
const nonNegative = (value) => (Number.isFinite(Number(value)) && Number(value) >= 0 ? Number(value) : 0);

/** 计算单件装备的账本指标与健康提示（仅做建议，不做强制结论）。 */
export function enrichGear(raw) {
  const price = nonNegative(raw.purchasePrice);
  const uses = nonNegative(raw.uses);
  const distanceKm = nonNegative(raw.distanceKm);
  const washCount = nonNegative(raw.washCount);
  const costPerUse = uses > 0 ? round(price / uses) : null;
  const costPerKm = distanceKm > 0 ? round(price / distanceKm) : null;

  let level = '良好';
  let text = '暂无更换信号，继续保持记录。';
  if (raw.category === '鞋靴') {
    if (distanceKm >= 650) { level = '建议更换'; text = '累计里程已达中底缓震常见衰减区间（约 600–800 km），建议检查鞋底与缓震并考虑更换。'; }
    else if (distanceKm >= 450) { level = '关注'; text = '累计里程接近中底衰减观察区（建议每 100–150 km 检查一次鞋底磨损与缓震）。'; }
  } else if (raw.category === '鞋垫') {
    if (uses >= 100) { level = '建议更换'; text = '累计使用次数较多，建议检查压力传递与表面磨损，必要时更换鞋垫面层。'; }
    else if (uses >= 70) { level = '关注'; text = '使用次数接近建议检查节点，请结合足垫数据关注压力与左右平衡变化。'; }
  } else if (raw.category === '匹配袜') {
    if (washCount >= 45) { level = '建议更换'; text = '洗涤次数较多，袜底减薄会影响压力传递，建议按耗材周期更换。'; }
    else if (washCount >= 30) { level = '关注'; text = '建议检查袜底厚度、防滑点与弹性，洗涤后可与新袜对比手感。'; }
  } else if (uses >= 200) {
    level = '关注';
    text = '使用频次较高，请定期检查功能与安全状态。';
  }

  return {
    ...raw,
    purchasePrice: price,
    uses,
    distanceKm,
    washCount,
    metrics: { costPerUse, costPerKm, totalCost: price },
    health: { level, text },
  };
}

/** 校验并规范装备录入字段。 */
export function sanitizeGearInput(body, { partial = false } = {}) {
  const out = {};
  const assignString = (key, max = 80) => {
    if (body[key] !== undefined) out[key] = String(body[key]).trim().slice(0, max);
  };
  if (!partial || body.name !== undefined) {
    const name = String(body.name || '').trim().slice(0, 80);
    if (!name) throw Object.assign(new Error('装备名称不能为空'), { status: 400, code: 'INVALID_GEAR' });
    out.name = name;
  }
  if (body.category !== undefined) {
    if (!GEAR_CATEGORIES.includes(body.category)) throw Object.assign(new Error('装备类别无效'), { status: 400, code: 'INVALID_GEAR' });
    out.category = body.category;
  } else if (!partial) {
    out.category = '其他';
  }
  assignString('brand', 60);
  assignString('size', 30);
  assignString('purchaseDate', 10);
  assignString('notes', 300);
  for (const key of ['purchasePrice', 'uses', 'distanceKm', 'washCount']) {
    if (body[key] !== undefined) out[key] = nonNegative(body[key]);
  }
  return out;
}

/** 生成行程复盘报告（计划 vs 实际、装备使用与改进建议）。 */
export function buildTripReport(trip) {
  const actual = trip.actual || {};
  const plan = trip.plan || {};
  const lines = [];
  if (Number.isFinite(plan.distanceKm) && Number.isFinite(actual.distanceKm)) {
    const diff = round(actual.distanceKm - plan.distanceKm, 1);
    lines.push(`里程：计划 ${plan.distanceKm} km，实际 ${actual.distanceKm} km（${diff >= 0 ? '多' : '少'} ${Math.abs(diff)} km）。`);
  }
  if (Number.isFinite(plan.durationHours) && Number.isFinite(actual.durationHours)) {
    lines.push(`耗时：计划约 ${plan.durationHours} h，实际约 ${actual.durationHours} h。`);
  }
  lines.push(`状态：${trip.status === 'completed' ? '已完成' : '计划中'}；装备使用记录 ${Array.isArray(trip.gearUsed) ? trip.gearUsed.length : 0} 件。`);
  const suggestions = [];
  if (Number.isFinite(actual.durationHours) && Number.isFinite(plan.durationHours) && actual.durationHours > plan.durationHours * 1.2) {
    suggestions.push('实际耗时明显长于计划：下次预留更充裕的返程余量，或选择更短路线。');
  }
  if (trip.feedback?.issue) suggestions.push('已记录本次问题：建议在下次出发检查单中重点核对相关装备与路段。');
  if (trip.feedback?.comfort && Number(trip.feedback.comfort) <= 2) {
    suggestions.push('足部舒适度偏低：检查鞋靴尺码、袜层搭配与鞋垫状态，必要时更换耗材。');
  }
  if (!suggestions.length) suggestions.push('本次计划与执行基本一致，继续保持行前检查与记录习惯。');
  return { generatedAt: new Date().toISOString(), lines, suggestions, boundary: '报告为个人复盘参考，不构成安全承诺或医疗建议。' };
}
