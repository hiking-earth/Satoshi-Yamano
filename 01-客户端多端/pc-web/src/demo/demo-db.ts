/**
 * 演示内存数据库（demo/demo-db.ts）
 * 职责：演示层全部内存表（users/sessions/codes/gear/trips/insole/llmConfigs）与数据所有权隔离
 * （匿名 owner=clientId、登录 owner=userId，登录不合并匿名数据，与后端 get_owner 语义一致）；
 * 匿名首访播种（3 装备/1 行程/1 足垫，ux-spec §2.0.3）；重置/清空；
 * 并移植 backend/app/services/ledger.py 的装备健康规则（R2 阈值）与行程复盘报告规则。
 * 为什么惰性初始化：模块顶层无副作用，生产构建（import.meta.env.DEV=false）可被完整摇树。
 */
import type {
  AgentMessageRecord, ForumComment, ForumPost, GearRecommendation, GearRecord, InsoleSession, Trip, UserRoute,
} from '@/types';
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
  // v0.4/v0.5 演示表：我的路线、推荐装备库、论坛、Agent 对话与偏好（全部内存态，刷新重置）
  userRoutes: Map<string, UserRoute[]>;
  gearRecs: Map<string, GearRecommendation[]>;
  forumPosts: Array<ForumPost & { _owner?: string }>;
  forumComments: Array<ForumComment & { _owner?: string }>;
  forumLikes: Map<string, Set<string>>;
  forumReports: Array<{ postId: string; owner: string; reason: string; createdAt: string }>;
  agentMessages: Map<string, AgentMessageRecord[]>;
  preferences: Map<string, string>;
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
    userRoutes: new Map(),
    gearRecs: new Map(),
    forumPosts: [],
    forumComments: [],
    forumLikes: new Map(),
    forumReports: [],
    agentMessages: new Map(),
    preferences: new Map(),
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

  seedCommunityDemo(d, owner, now, route);
}

/** v0.4 演示播种：我的路线 3 条、推荐装备 6 条、论坛 8 帖（含 3 条推荐装备帖）与评论点赞、对话 2 轮 */
function seedCommunityDemo(d: DemoDb, owner: string, now: string, route: (typeof SEED_ROUTES)[number]): void {
  if (d.forumPosts.length) return;
  d.userRoutes.set(owner, [
    { id: nextId('mr'), source: 'favorite', libraryRouteId: route.id, title: route.name, activity: route.type, summary: route.summary, distanceKm: route.distanceKm, ascentM: route.ascentM, durationHours: route.durationHours, difficulty: route.difficulty, score: 92, lat: route.center.lat, lon: route.center.lon, plan: {}, createdAt: now, updatedAt: now },
    { id: nextId('mr'), source: 'ai', libraryRouteId: '', title: 'AI 推荐 · ' + SEED_ROUTES[1].name, activity: SEED_ROUTES[1].type, summary: '按周末半日、新手条件由规则引擎推荐。', distanceKm: SEED_ROUTES[1].distanceKm, ascentM: SEED_ROUTES[1].ascentM, durationHours: SEED_ROUTES[1].durationHours, difficulty: SEED_ROUTES[1].difficulty, score: 88, lat: SEED_ROUTES[1].center.lat, lon: SEED_ROUTES[1].center.lon, plan: {}, createdAt: now, updatedAt: now },
    { id: nextId('mr'), source: 'manual', libraryRouteId: '', title: '手动规划 · 半日轻徒步', activity: '徒步登山', summary: '手动填写条件生成的三套方案记录。', distanceKm: 8, ascentM: 320, durationHours: 4, difficulty: '新手', score: 84, lat: null, lon: null, plan: {}, createdAt: now, updatedAt: now },
  ]);
  const recSeed: Array<Partial<GearRecommendation> & { name: string; category: string; sourceType: 'ai' | 'forum' | 'builtin' }> = [
    { name: '中帮防水徒步鞋', category: '鞋靴', priceRange: [500, 1200], reason: '中帮护踝与防水膜应对湿滑碎石路段。', sourceType: 'ai', sourceUrl: 'https://example.com/trail-shoes', sourceTitle: 'example.com', uncertainty: 'AI 联网检索摘要，未核实价格与库存，请以商家页面为准。' },
    { name: '轻量硬壳冲锋衣', category: '服装', priceRange: [600, 2000], reason: '山区天气变化快，防风防雨最外层必备。', sourceType: 'ai', sourceUrl: 'https://example.com/hardshell', sourceTitle: 'example.com', uncertainty: 'AI 联网检索摘要，未核实价格与库存，请以商家页面为准。' },
    { name: '速干排汗徒步袜', category: '匹配袜', priceRange: [60, 160], reason: '社区山友分享：排汗快、袜底加厚不易磨脚。', sourceType: 'forum', sourcePostId: 'seed-post-1', authorName: '山友阿野', uncertainty: '来自论坛用户分享，非平台实测。' },
    { name: '头灯（含备用电池）', category: '照明', priceRange: [100, 350], reason: '社区山友分享：行程延误时解放双手。', sourceType: 'forum', sourcePostId: 'seed-post-2', authorName: '山友小林', uncertainty: '来自论坛用户分享，非平台实测。' },
    { name: '急救包与保温毯', category: '急救', priceRange: [80, 250], reason: '应对常见擦伤与失温风险的基础配置。', sourceType: 'builtin', uncertainty: '未联网 · 来自内置装备库；参考价为品类级估算。' },
    { name: '双肩徒步背包 20–35L', category: '背负', priceRange: [250, 800], reason: '带腰带与胸扣分散负重，容量按 1–2 日行程选择。', sourceType: 'builtin', uncertainty: '未联网 · 来自内置装备库；参考价为品类级估算。' },
  ];
  d.gearRecs.set(owner, recSeed.map((item) => ({
    id: nextId('rec'), name: item.name, category: item.category, priceRange: item.priceRange || [], reason: item.reason || '',
    sourceType: item.sourceType, sourceUrl: item.sourceUrl || '', sourceTitle: item.sourceTitle || '', sourcePostId: item.sourcePostId || '',
    authorName: item.authorName || '', retrievedAt: now, uncertainty: item.uncertainty || '', status: 'active', createdAt: now,
  })));

  const postsSeed: Array<{ title: string; body: string; category: 'gear' | 'route' | 'qa'; tags: string[]; gearName?: string; routeName?: string; author: string; likes: number; comments: string[] }> = [
    { title: '推荐一双防滑徒步鞋，新手够用', body: '走了一整个夏天，鞋底齿纹还很清楚，湿滑石板路也比较稳。分享给刚开始徒步的朋友参考。', category: 'gear', tags: ['鞋靴', '新手'], gearName: '轻量防滑徒步鞋', author: '山友阿野', likes: 6, comments: ['同款，尺码偏小半码', '感谢分享，准备去试试'] },
    { title: '轻量头灯实测推荐，夜路更安心', body: '续航和亮度都够用，关键是带备用电池仓。提醒大家出发前检查电量并熟悉开关。', category: 'gear', tags: ['照明'], gearName: '轻量头灯', author: '山友小林', likes: 4, comments: ['备用电池真的很重要'] },
    { title: '夏季速干袜推荐，防磨脚经验', body: '袜底加厚、排汗快，连续两天走下来脚底没起泡。记得每次回来及时清洗晾干。', category: 'gear', tags: ['匹配袜', '经验'], gearName: '速干排汗袜', author: '山友小满', likes: 3, comments: ['厚度选择也很关键'] },
    { title: '周末半日轻徒步路线分享', body: '半天时间走一条强度不高的山脊线，爬升适中，适合带朋友一起慢慢走，记得提前查天气。', category: 'route', tags: ['半日', '新手'], routeName: route.name, author: '山友清风', likes: 5, comments: ['看起来适合周末'] },
    { title: '新手上山前要准备哪些东西', body: '先看天气和开放公告，再准备饮水、头灯、急救包与保暖层。装备够用就好，不必一次买齐。', category: 'qa', tags: ['新手', '装备'], author: '山友阿野', likes: 7, comments: ['总结得很实用', '收藏了'] },
    { title: '雨天徒步的经验与教训', body: '路面湿滑要放慢速度，冲锋衣和防水袋很重要。遇到雷雨及时下撤，不要在山脊停留。', category: 'qa', tags: ['雨天', '安全'], author: '山友小林', likes: 8, comments: ['安全第一'] },
    { title: '两天一夜重装徒步的装备清单', body: '帐篷、睡袋、炉具和足够饮水都要提前称重，尽量把总重量控制在自身体能可承受范围内。', category: 'qa', tags: ['重装', '清单'], author: '山友小满', likes: 2, comments: [] },
    { title: '冬季出行保暖层经验分享', body: '分层穿衣比一件厚外套更灵活，内层排汗、中层保暖、外层防风。注意及时增减避免失温。', category: 'qa', tags: ['冬季', '保暖'], author: '山友清风', likes: 1, comments: [] },
  ];
  const nowMs = Date.now();
  postsSeed.forEach((item, index) => {
    const postId = `seed-post-${index + 1}`;
    const createdAt = new Date(nowMs - index * 3600_000).toISOString();
    d.forumPosts.push({
      id: postId, _owner: 'seed', title: item.title, body: item.body, category: item.category,
      categoryLabel: item.category === 'gear' ? '推荐装备' : item.category === 'route' ? '路线分享' : '经验问答',
      tags: item.tags, routeId: '', routeName: item.routeName || '', gearName: item.gearName || '', images: [],
      likes: item.likes, comments: item.comments.length, liked: false, authorName: item.author, createdAt, updatedAt: createdAt,
    });
    item.comments.forEach((text, ci) => {
      d.forumComments.push({ id: nextId('fc'), postId, _owner: 'seed', authorName: ['山友小满', '山友清风'][ci % 2], body: text, createdAt });
    });
  });
  d.agentMessages.set(owner, [
    { id: nextId('am'), role: 'user', content: '周末半天新手徒步，帮我挑条线', cards: {}, generatedAt: now },
    { id: nextId('am'), role: 'assistant', content: '已按「周末半日 · 新手」条件生成推荐：可在地球上查看打点，或到路线页切换「我的路线」查看收藏与规划记录。\n（本地演示数据：回复由规则引擎生成，未调用真实模型。）', cards: {}, mode: 'rule-agent', model: '', generatedAt: now },
    { id: nextId('am'), role: 'user', content: '去山里两天要带什么装备', cards: {}, generatedAt: now },
    { id: nextId('am'), role: 'assistant', content: '可到「装备 → 推荐装备库」查看 AI 联网、论坛收录与内置装备条目，并一键想买或忽略。\n（本地演示数据：回复由规则引擎生成，未调用真实模型。）', cards: {}, mode: 'rule-agent', model: '', generatedAt: now },
  ]);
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
/** v0.8：推荐/公共库品类 → 账本 10 类统一映射（护具/配件/饮水/消耗品→其他，安全→急救，背包→背负） */
export function mapToLedgerCategory(raw: unknown): string {
  const text = String(raw ?? '').trim();
  if (GEAR_CATEGORIES.includes(text)) return text;
  const map: Record<string, string> = { 背包: '背负', 安全: '急救', 护具: '其他', 配件: '其他', 饮水: '其他', 消耗品: '其他', 推荐: '其他' };
  return map[text] || text;
}

export function sanitizeGearInput(body: Record<string, unknown>, partial = false): Partial<GearRecord> {
  const out: Record<string, unknown> = {};
  if (!partial || 'name' in body) {
    const name = String(body.name ?? '').trim().slice(0, 80);
    if (!name) throw new DemoApiError(400, 'INVALID_GEAR', '装备名称不能为空');
    out.name = name;
  }
  if ('category' in body && body.category !== null && body.category !== undefined) {
    const category = mapToLedgerCategory(body.category);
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