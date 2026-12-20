/**
 * 演示内存数据库（demo/demo-db.ts）
 * 职责：演示层全部内存表（users/sessions/codes/gear/trips/insole/llmConfigs）与数据所有权隔离
 * （匿名 owner=clientId、登录 owner=userId，登录不合并匿名数据，与后端 get_owner 语义一致）；
 * 匿名首访播种（3 装备/1 行程/1 足垫，ux-spec §2.0.3）；重置/清空；
 * 并移植 backend/app/services/ledger.py 的装备健康规则（R2 阈值）与行程复盘报告规则。
 * 为什么惰性初始化：模块顶层无副作用，生产构建（import.meta.env.DEV=false）可被完整摇树。
 */
import type { GearRecord, InsoleSession, Trip } from '@/types';
import { DemoApiError } from './demo-error';
import { GEAR_CATEGORIES, SEED_ROUTES, nowIso } from './demo-planner';
import { simulateInsoleSession } from './demo-insole';

/** 每次演示请求的上下文（由 http.ts 传入，避免与 http.ts 循环依赖） */
export interface DemoContext {
  clientId: string;
  platform: string;
  token: string;
  userAgent: string;
}

export interface DemoUser {
  id: string;
  email: string;
  /** 演示层简化：明文密码仅存内存（真实后端为 scrypt 哈希），刷新即空 */
  password: string;
  nickname: string;
  emailVerified: boolean;
  createdAt: string;
}

export interface DemoSession {
  id: string;
  userId: string;
  platform: string;
  clientId: string;
  userAgent: string;
  createdAt: number; // 秒
  expiresAt: number; // 秒
  revokedAt: number | null;
}

export interface DemoCode {
  code: string;
  createdAt: number;
  expiresAt: number;
  attempts: number;
}

export interface DemoLlmConfig {
  mode: 'default' | 'custom';
  baseUrl: string;
  model: string;
  /** 仅存内存，任何响应/日志只出现掩码（N25/N60） */
  apiKey: string;
  last4: string;
  updatedAt: string;
}

interface DemoDb {
  users: Map<string, DemoUser>;
  usersByEmail: Map<string, string>;
  sessions: Map<string, DemoSession>;
  codes: Map<string, DemoCode>; // key = email:purpose
  gear: Map<string, GearRecord[]>;
  trips: Map<string, Trip[]>;
  insole: Map<string, InsoleSession[]>;
  llmConfigs: Map<string, DemoLlmConfig>;
  seededOwners: Set<string>;
  /** 面板「清空业务数据」后抑制重新播种（否则匿名首访播种会让空态失效） */
  businessCleared: boolean;
  seq: number;
}

let db: DemoDb | null = null;

function createDb(): DemoDb {
  return {
    users: new Map(),
    usersByEmail: new Map(),
    sessions: new Map(),
    codes: new Map(),
    gear: new Map(),
    trips: new Map(),
    insole: new Map(),
    llmConfigs: new Map(),
    seededOwners: new Set(),
    businessCleared: false,
    seq: 0,
  };
}

export function getDb(): DemoDb {
  if (!db) db = createDb();
  return db;
}

export function nextId(prefix: string): string {
  const d = getDb();
  d.seq += 1;
  return `${prefix}_${d.seq.toString(36)}${Date.now().toString(36)}`;
}

/** 数据所有权：有效登录会话 → userId；否则匿名 clientId（与后端 get_owner 一致） */
export function ownerOf(ctx: DemoContext): string {
  const resolved = resolveSession(ctx.token);
  return resolved ? resolved.user.id : ctx.clientId;
}

/** 解析 demo. 前缀 token → 有效会话 + 用户；无效/过期/已撤销 → null */
export function resolveSession(token: string): { user: DemoUser; session: DemoSession } | null {
  if (!token || !token.startsWith('demo.')) return null;
  const d = getDb();
  const session = d.sessions.get(token.slice(5));
  const now = Math.floor(Date.now() / 1000);
  if (!session || session.revokedAt !== null || session.expiresAt <= now) return null;
  const user = d.users.get(session.userId);
  if (!user) return null;
  return { user, session };
}

/** 受保护接口鉴权：有 token 但无效 → TOKEN_INVALID；无 token → AUTH_REQUIRED（ux-spec §2.10） */
export function requireAuth(ctx: DemoContext): { user: DemoUser; session: DemoSession } {
  const resolved = resolveSession(ctx.token);
  if (!resolved) {
    if (ctx.token) throw new DemoApiError(401, 'TOKEN_INVALID', '登录已过期，请重新登录');
    throw new DemoApiError(401, 'AUTH_REQUIRED', '请先登录账号');
  }
  return resolved;
}

/* ============ 匿名首访播种（ux-spec §2.0.3） ============ */

/** 匿名 owner 首次访问 gear/trips/insole 时播种演示数据；登录新账号不播种（演示空态路径） */
export function ensureSeeded(owner: string, ctx: DemoContext): void {
  const d = getDb();
  if (owner !== ctx.clientId || d.seededOwners.has(owner) || d.businessCleared) return;
  d.seededOwners.add(owner);
  const now = nowIso();

  // 3 件装备：鞋靴 520km「关注」、鞋垫 82 次「关注」、匹配袜 12 洗「良好」（演示健康三档与置顶）
  const gearSeed: Array<Partial<GearRecord> & { name: string; category: string }> = [
    { name: '徒步鞋（演示）', category: '鞋靴', brand: '示例品牌', size: '42', purchaseDate: '2026-06-18', purchasePrice: 899, uses: 46, distanceKm: 520, washCount: 0, notes: '演示播种数据：中里程徒步鞋，用于展示「关注」档。' },
    { name: '运动鞋垫（演示）', category: '鞋垫', brand: '示例品牌', size: '42', purchaseDate: '2026-08-02', purchasePrice: 199, uses: 82, distanceKm: 0, washCount: 0, notes: '演示播种数据：高频使用鞋垫，用于展示「关注」档。' },
    { name: '徒步袜（演示）', category: '匹配袜', brand: '示例品牌', size: 'M', purchaseDate: '2026-10-11', purchasePrice: 79, uses: 30, distanceKm: 0, washCount: 12, notes: '演示播种数据：低洗涤次数，用于展示「良好」档。' },
  ];
  d.gear.set(owner, gearSeed.map((item) => enrichGear({
    id: nextId('g'),
    name: item.name,
    category: item.category,
    brand: item.brand || '',
    size: item.size || '',
    purchaseDate: item.purchaseDate || '',
    purchasePrice: item.purchasePrice || 0,
    uses: item.uses || 0,
    distanceKm: item.distanceKm || 0,
    washCount: item.washCount || 0,
    notes: item.notes || '',
    createdAt: now,
    updatedAt: now,
  } as unknown as GearRecord)));

  // 1 条已完成行程：武功山金顶穿越（plan/actual 有差值，报告可展开）
  const route = SEED_ROUTES.find((r) => r.id === 'wugongshan-jinding') || SEED_ROUTES[0];
  const trip: Trip = {
    id: nextId('t'),
    title: '武功山金顶穿越（演示）',
    routeId: route.id,
    routeName: route.name,
    date: '2026-12-14',
    status: 'completed',
    role: '稳妥方案',
    plan: { distanceKm: route.distanceKm, ascentM: route.ascentM, durationHours: route.durationHours, difficulty: route.difficulty },
    actual: {
      distanceKm: Math.round((route.distanceKm + 1.5) * 10) / 10,
      ascentM: route.ascentM + 60,
      durationHours: Math.round(route.durationHours * 1.25 * 10) / 10,
      weatherNote: '午后山脊起风，能见度下降（演示）',
    },
    gearUsed: ['徒步鞋（演示）', '运动鞋垫（演示）', '徒步袜（演示）'],
    feedback: { difficulty: 3, comfort: 3, issue: '返程比计划晚，头灯电量偏低（演示）', highlight: '金顶草甸与云海（演示）' },
    report: { generatedAt: now, lines: [], suggestions: [], boundary: '' },
    createdAt: now,
    updatedAt: now,
  };
  trip.report = buildTripReport(trip);
  d.trips.set(owner, [trip]);

  // 1 条 walk 600s seed=42 的模拟会话
  const sim = simulateInsoleSession(600, 'walk', 42);
  d.insole.set(owner, [{
    id: nextId('i'),
    name: '模拟徒步 10 分钟',
    activity: 'walk',
    source: 'simulated',
    metrics: sim.metrics,
    createdAt: now,
  }]);
}

/** 面板「清空业务数据」：清空 gear/trips/insole 并抑制播种（演示空态） */
export function clearBusinessData(): void {
  const d = getDb();
  d.gear.clear();
  d.trips.clear();
  d.insole.clear();
  d.businessCleared = true;
}

/** 面板「重置演示数据」：全量重置（下次匿名访问重新播种）+ 清除验证码倒计时持久化 */
export function resetDemoData(): void {
  db = createDb();
  try {
    uni.removeStorageSync('syz_code_deadline');
  } catch {
    // 存储不可用时忽略（不影响内存重置）
  }
}

/* ============ 装备账本规则（照抄 backend/app/services/ledger.py，R2） ============ */

function nonNegative(value: unknown): number {
  const n = Number(value);
  return Number.isFinite(n) && n >= 0 ? n : 0;
}

function round2(value: number): number {
  return Math.round(value * 100) / 100;
}

/** 对应 ledger.sanitize_gear_input：name 必填≤80、类别白名单、数值非负（非法→0） */
export function sanitizeGearInput(body: Record<string, unknown>, partial = false): Partial<GearRecord> {
  const out: Record<string, unknown> = {};
  if (!partial || 'name' in body) {
    const name = String(body.name ?? '').trim().slice(0, 80);
    if (!name) throw new DemoApiError(400, 'INVALID_GEAR', '装备名称不能为空');
    out.name = name;
  }
  if ('category' in body && body.category !== null && body.category !== undefined) {
    const category = String(body.category ?? '').trim();
    if (!GEAR_CATEGORIES.includes(category)) throw new DemoApiError(400, 'INVALID_GEAR', '装备类别无效');
    out.category = category;
  } else if (!partial) {
    out.category = '其他';
  }
  for (const [key, limit] of [['brand', 60], ['size', 30], ['purchaseDate', 10], ['notes', 300]] as const) {
    if (key in body && body[key] !== null && body[key] !== undefined) {
      out[key] = String(body[key]).trim().slice(0, limit);
    }
  }
  for (const key of ['purchasePrice', 'uses', 'distanceKm', 'washCount'] as const) {
    if (key in body && body[key] !== null && body[key] !== undefined) {
      out[key] = nonNegative(body[key]);
    }
  }
  return out as Partial<GearRecord>;
}

/**
 * 对应 ledger.enrich_gear：健康三档阈值（鞋靴 450/650km、鞋垫 70/100 次、匹配袜 30/45 洗、其他 ≥200 次关注）
 * 与成本指标（costPerUse/costPerKm，round2）。前端只渲染返回值，不重复计算（I01）。
 */
export function enrichGear(raw: GearRecord): GearRecord {
  const price = nonNegative(raw.purchasePrice);
  const uses = nonNegative(raw.uses);
  const distance = nonNegative(raw.distanceKm);
  const wash = nonNegative(raw.washCount);
  const costPerUse = uses > 0 ? round2(price / uses) : null;
  const costPerKm = distance > 0 ? round2(price / distance) : null;
  let level = '良好';
  let text = '暂无更换信号，继续保持记录。';
  if (raw.category === '鞋靴') {
    if (distance >= 650) {
      level = '建议更换';
      text = '累计里程已达中底缓震常见衰减区间（约 600–800 km），建议检查鞋底与缓震并考虑更换。';
    } else if (distance >= 450) {
      level = '关注';
      text = '累计里程接近中底衰减观察区（建议每 100–150 km 检查一次鞋底磨损与缓震）。';
    }
  } else if (raw.category === '鞋垫') {
    if (uses >= 100) {
      level = '建议更换';
      text = '累计使用次数较多，建议检查压力传递与表面磨损，必要时更换鞋垫面层。';
    } else if (uses >= 70) {
      level = '关注';
      text = '使用次数接近建议检查节点，请结合足垫数据关注压力与左右平衡变化。';
    }
  } else if (raw.category === '匹配袜') {
    if (wash >= 45) {
      level = '建议更换';
      text = '洗涤次数较多，袜底减薄会影响压力传递，建议按耗材周期更换。';
    } else if (wash >= 30) {
      level = '关注';
      text = '建议检查袜底厚度、防滑点与弹性，洗涤后可与新袜对比手感。';
    }
  } else if (uses >= 200) {
    level = '关注';
    text = '使用频次较高，请定期检查功能与安全状态。';
  }
  return {
    ...raw,
    purchasePrice: price,
    uses,
    distanceKm: distance,
    washCount: wash,
    metrics: { costPerUse, costPerKm, totalCost: price },
    health: { level, text },
  };
}

/* ============ 行程复盘报告（照抄 ledger.build_trip_report） ============ */

function g(n: number): string {
  return String(Number(n));
}

export function buildTripReport(trip: Trip): Trip['report'] {
  const actual = trip.actual || { distanceKm: 0, ascentM: 0, durationHours: 0 };
  const plan = trip.plan || { distanceKm: 0, ascentM: 0, durationHours: 0, difficulty: '' };
  const lines: string[] = [];
  if (plan.distanceKm !== null && plan.distanceKm !== undefined && actual.distanceKm !== null && actual.distanceKm !== undefined) {
    const diff = Math.round((Number(actual.distanceKm) - Number(plan.distanceKm)) * 10) / 10;
    lines.push(`里程：计划 ${g(Number(plan.distanceKm))} km，实际 ${g(Number(actual.distanceKm))} km（${diff >= 0 ? '多' : '少'} ${g(Math.abs(diff))} km）。`);
  }
  if (plan.durationHours !== null && plan.durationHours !== undefined && actual.durationHours !== null && actual.durationHours !== undefined) {
    lines.push(`耗时：计划约 ${g(Number(plan.durationHours))} h，实际约 ${g(Number(actual.durationHours))} h。`);
  }
  lines.push(`状态：${trip.status === 'completed' ? '已完成' : '计划中'}；装备使用记录 ${(trip.gearUsed || []).length} 件。`);

  const suggestions: string[] = [];
  const feedback = trip.feedback || {};
  if (actual.durationHours !== undefined && plan.durationHours !== undefined && Number(actual.durationHours) > Number(plan.durationHours) * 1.2) {
    suggestions.push('实际耗时明显长于计划：下次预留更充裕的返程余量，或选择更短路线。');
  }
  if (feedback.issue) {
    suggestions.push('已记录本次问题：建议在下次出发检查单中重点核对相关装备与路段。');
  }
  if (feedback.comfort !== undefined && feedback.comfort !== null && Number(feedback.comfort) <= 2) {
    suggestions.push('足部舒适度偏低：检查鞋靴尺码、袜层搭配与鞋垫状态，必要时更换耗材。');
  }
  if (!suggestions.length) {
    suggestions.push('本次计划与执行基本一致，继续保持行前检查与记录习惯。');
  }
  return {
    generatedAt: nowIso(),
    lines,
    suggestions,
    boundary: '报告为个人复盘参考，不构成安全承诺或医疗建议。',
  };
}