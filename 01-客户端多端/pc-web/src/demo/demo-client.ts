/**
 * 演示请求分发（demo/demo-client.ts）
 * 职责：演示层唯一入口 demoRequest()——由 api/http.ts 在 DEV 且 demoEnabled() 时拦截调用；
 * 按 method+path 分发到内存实现，覆盖 api/index.ts 全部接口（含 R5 新增 PUT /api/gear/{id}、
 * GET /api/insole/sessions/{id}、simulate 带 seed）；固定延迟表（ux-spec §2.0.2，无随机抖动）；
 * 失败 reject DemoApiError（code/status/retryAfter），message 中文；
 * 天气固定窗口（§2.5）、Agent 规则回复 + trace（§2.6，R6 不做任何真实/伪装 LLM 调用）、
 * LLM 配置校验链与掩码（§2.11，Key 绝不入 console/响应）。
 * 生产构建下本模块仅被 DEV 分支引用，随摇树移除；模块顶层无副作用。
 */
import type {
  AgentResponse, AgentTraceItem, GearRecord, InsoleSession, LLMConfigResponse, Meta,
  PlanResponse, PlatformInfo, Route, Trip, WeatherDay, WeatherWindow,
} from '@/types';
import { DemoApiError } from './demo-error';
import {
  buildTripReport, enrichGear, ensureSeeded, getDb, nextId, ownerOf, requireAuth,
  resolveSession, sanitizeGearInput, type DemoContext, type DemoLlmConfig,
} from './demo-db';
import {
  ACTIVITIES, BOUNDARY_NOTES, GEAR_CATEGORIES, SEED_ROUTES, buildFollowUps, buildGearList, buildPlan,
  filterRoutes, normalizeBrief, nowIso, parseBriefText,
} from './demo-planner';
import { INSOLE_DISCLAIMER, INSOLE_PROTOCOL, mulberry32, simulateInsoleSession, ALERT_SEED } from './demo-insole';
import * as demoAuth from './demo-auth';
import { consumeFailNext, panelState } from './demo-panel';

export { DemoApiError } from './demo-error';
export type { DemoContext } from './demo-db';

const VERSION = 'v0.0.3';

/* ============ 多端矩阵（照抄 backend/app/services/platforms.py 语义） ============ */

const BASE_PLATFORMS: Record<string, PlatformInfo> = {
  h5: { key: 'h5', label: 'H5 / PC Web', globe: '3d-canvas-hd', status: 'ready', features: ['globe3d', 'planner', 'routes', 'gear', 'insole', 'trips', 'account', 'emailAuth', 'agent'], notes: '主入口：3D 地球、完整规划与账号体系；桌面端与移动端共用同一套代码。' },
  desktop: { key: 'desktop', label: '桌面端（Tauri 壳 / H5）', globe: '3d-canvas-hd', status: 'planned', features: ['globe3d', 'planner', 'routes', 'gear', 'insole', 'trips', 'account', 'emailAuth', 'agent'], notes: '后续使用 Tauri 包裹 uni-app H5 产物；预留离线缓存与本地文件导出。' },
  app: { key: 'app', label: '移动 App（Android / iOS）', globe: '3d-canvas-hd', status: 'planned', features: ['globe3d', 'planner', 'routes', 'gear', 'insole', 'trips', 'account', 'emailAuth', 'agent', 'bleInsole'], notes: 'uni-app App 端构建；后续接入鞋垫 BLE 特征帧/事件帧与本地缓存。' },
  'mp-weixin': { key: 'mp-weixin', label: '微信小程序', globe: '3d-canvas-lite', status: 'planned', features: ['globe3d', 'planner', 'routes', 'gear', 'insole', 'trips', 'account', 'emailAuth', 'agent'], notes: '3D 地球使用 256px 自适应画布；账号支持邮箱验证码登录，BLE 硬件接入待后续版本。' },
};

/** 当前运行端标 ready（ux-spec §2.1） */
function platformMatrix(current: string): Record<string, PlatformInfo> {
  const matrix: Record<string, PlatformInfo> = {};
  for (const key of Object.keys(BASE_PLATFORMS)) {
    matrix[key] = { ...BASE_PLATFORMS[key], status: key === current ? 'ready' : BASE_PLATFORMS[key].status };
  }
  return matrix;
}

/* ============ 天气固定窗口（ux-spec §2.5） ============ */

const WEATHER_TEXT: Record<number, string> = {
  0: '晴', 1: '少云', 2: '多云', 3: '阴', 45: '雾', 48: '雾凇',
  51: '小毛毛雨', 53: '毛毛雨', 55: '强毛毛雨', 61: '小雨', 63: '中雨', 65: '大雨',
  71: '小雪', 73: '中雪', 75: '大雪', 80: '阵雨', 81: '中等阵雨', 82: '强阵雨',
  95: '雷暴', 96: '雷暴伴冰雹', 99: '强雷暴伴冰雹',
};
const WEATHER_CODES = [0, 1, 2, 3, 61, 80];
const DEMO_WEATHER_SOURCE = '本地演示固定窗口（非实时，未连接 Open-Meteo）';

/** 对应 weather.evaluate_day_risk：阈值照抄（code≥95 / 降水≥20 / 风≥38 / 高温≥35 / 严寒≤−5） */
function evaluateDayRisk(day: WeatherDay): string[] {
  const warnings: string[] = [];
  if (day.weatherCode >= 95) warnings.push('雷暴天气：避免山脊、裸露高地与水上活动');
  if (day.precipitationMm >= 20) warnings.push('强降水：注意山洪、落石与湿滑，必要时改线或取消');
  if (day.windMaxKmh >= 38) warnings.push('大风：山脊与高处风险高，注意保暖与行进稳定');
  if (day.tempMaxC >= 35) warnings.push('高温：减少正午活动，备足饮水与防暑');
  if (day.tempMinC <= -5) warnings.push('严寒：注意分层保暖与防冻伤');
  return warnings;
}

function hashStr(value: string): number {
  let h = 2166136261;
  for (let i = 0; i < value.length; i++) {
    h ^= value.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function round1(value: number): number {
  return Math.round(value * 10) / 10;
}

function fmtDate(d: Date): string {
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${d.getFullYear()}-${m}-${day}`;
}

/**
 * 演示天气：以运行当日为第 1 天生成 7 天确定性数据（日期+坐标做种子，同一天内结果稳定）。
 * 温度按季节基线 ±3℃，正常数据不触发风险阈值；面板可注入「天气不可用 / 恶劣天气日」。
 */
function buildWeather(latRaw: unknown, lonRaw: unknown, date: string): WeatherWindow {
  const fetchedAt = nowIso();
  const unavailable = (reason: string): WeatherWindow => ({
    available: false,
    source: DEMO_WEATHER_SOURCE,
    reason,
    fetchedAt,
    uncertainty: '天气数据暂不可用或已过期；请以当地气象部门与现场信息为准。',
  });
  const lat = Number(latRaw);
  const lon = Number(lonRaw);
  if (latRaw === '' || lonRaw === '' || latRaw === null || latRaw === undefined || !Number.isFinite(lat) || !Number.isFinite(lon)) {
    return unavailable('缺少有效坐标');
  }
  if (Math.abs(lat) > 90 || Math.abs(lon) > 180) return unavailable('坐标超出范围');
  if (panelState.weatherDown) return unavailable('演示模式：天气服务未连接');

  const today = new Date();
  const days: WeatherDay[] = [];
  for (let i = 0; i < 7; i++) {
    const d = new Date(today.getFullYear(), today.getMonth(), today.getDate() + i);
    const dateStr = fmtDate(d);
    const rng = mulberry32(hashStr(`${dateStr}|${lat.toFixed(2)},${lon.toFixed(2)}`));
    const month = d.getMonth() + 1;
    // 季节基线（演示正常范围不触发风险阈值：夏 max<35、冬 min>−5）
    const base = month >= 3 && month <= 5 ? { max: 20, min: 9 }
      : month >= 6 && month <= 8 ? { max: 30, min: 21 }
      : month >= 9 && month <= 11 ? { max: 19, min: 9 }
      : { max: 8, min: 0 };
    const code = WEATHER_CODES[i % WEATHER_CODES.length];
    const day: WeatherDay = {
      date: dateStr,
      weatherCode: code,
      weather: WEATHER_TEXT[code] || '未知天气',
      tempMaxC: round1(base.max + (rng() - 0.5) * 6),
      tempMinC: round1(base.min + (rng() - 0.5) * 6),
      precipitationMm: round1(rng() * 12),
      windMaxKmh: round1(8 + rng() * 18),
      risks: [],
    };
    if (panelState.severeWeather && i === 1) {
      // 面板注入「恶劣天气日」：第 2 天雷暴 + 强降水，用于演示预警条
      day.weatherCode = 95;
      day.weather = WEATHER_TEXT[95];
      day.precipitationMm = 25;
    }
    day.risks = evaluateDayRisk(day);
    days.push(day);
  }
  const target = date ? days.find((day) => day.date === date) || null : null;
  const warnings = target
    ? [...target.risks]
    : days.slice(0, 3).flatMap((day) => day.risks.map((risk) => `${day.date}：${risk}`));
  return {
    available: true,
    source: DEMO_WEATHER_SOURCE,
    fetchedAt,
    targetDate: date || null,
    target,
    window: days,
    warnings: [...new Set(warnings)].slice(0, 6),
    note: date && !target
      ? `出发日期 ${date} 不在未来 7 天预报窗口内，临近出发时请重新查看天气。`
      : '天气为演示固定数据，存在不确定性；出行前请复核官方预警。',
  };
}

/* ============ 规划（附天气与 AI 标注，R6） ============ */

function buildDemoPlan(raw: Record<string, unknown>): PlanResponse {
  const plan = buildPlan(raw, panelState.emptyPlan ? [] : SEED_ROUTES);
  if (plan.options.length) {
    const top = plan.options[0];
    const center = top.route.center;
    plan.weather = {
      ...buildWeather(center.lat, center.lon, plan.brief.date || ''),
      targetRouteId: top.route.id,
      targetRouteName: top.route.name,
    };
  }
  plan.ai = {
    mode: 'rule-engine',
    enabled: false,
    note: '演示模式：未接入 LLM 摘要，结论由可解释规则引擎生成（接后端后自动启用摘要）。',
  };
  return { version: VERSION, ...plan };
}

/* ============ Agent 规则层（照抄 agent.py 意图路由与文案，R6 不调用 LLM） ============ */

const INTENTS: Record<string, string[]> = {
  insole: ['足垫', '步态', '步频', '平衡', '触地', '冲击', '压力分区', '疲劳', '鞋垫数据'],
  weather: ['天气', '气温', '降雨', '降水', '预报', '风力', '温度', '天气窗口'],
  gear: ['装备账本', '我的装备', '鞋袜', '成本', '次均', '每公里', '更换', '账本', '装备清单', '带什么'],
  account: ['账号', '登录', '注册', '邮箱', '验证码', '设备', '多端'],
};

function detectIntent(message: string): string {
  for (const [intent, words] of Object.entries(INTENTS)) {
    if (words.some((word) => message.includes(word))) return intent;
  }
  return 'plan';
}

/** 对应 agent._find_route：路线名/地区 → 短词 → 类型 */
function findRoute(message: string): Route | undefined {
  for (const route of SEED_ROUTES) {
    if (message.includes(route.name) || message.includes(route.region)) return route;
  }
  for (const word of ['嵩山', '武功山', '莫干山', '香山', '麦理浩径', '千岛湖', '崇礼', '折多山', '阳朔', '日月湾']) {
    if (message.includes(word)) {
      const found = SEED_ROUTES.find((r) => `${r.name}${r.region}${r.summary}`.includes(word));
      if (found) return found;
    }
  }
  return SEED_ROUTES.find((route) => message.includes(route.type));
}

function agentChatDemo(body: Record<string, unknown>, ctx: DemoContext): AgentResponse {
  const message = String(body.message ?? '').trim();
  if (!message || message.length > 500) {
    throw new DemoApiError(400, 'INVALID_MESSAGE', '请输入 1–500 字的问题');
  }
  const intent = detectIntent(message);
  const trace: AgentTraceItem[] = [{ tool: 'intent_router', args: { message: message.slice(0, 80) }, summary: `识别意图：${intent}` }];
  let reply = '';
  let plan: PlanResponse | undefined;

  if (intent === 'insole') {
    const result = simulateInsoleSession(300, /跑|越野/.test(message) ? 'run' : 'walk');
    const m = result.metrics;
    trace.push({ tool: 'insole_simulate', args: { activity: result.activity, durationSec: 300 }, summary: `模拟 5 分钟特征帧，BI=${m.balanceIndex}，步频=${m.avgCadence}` });
    reply = [
      `已生成一次模拟足垫记录：步数 ${m.steps}，平均步频 ${m.avgCadence} 步/分，左右平衡指数 BI ${m.balanceIndex}（左 ${m.loadShare.left}% / 右 ${m.loadShare.right}%）。`,
      `峰值冲击 ${m.peakImpactG} g，平均触地 ${m.avgContactMs} ms，后半程步频变化 ${m.cadenceChangePct}%。`,
      `提示：${m.hints.join(' ')}`,
      `说明：当前为确定性模拟特征帧，用于演示与算法回归；${INSOLE_DISCLAIMER}`,
    ].join('\n');
  } else if (intent === 'weather') {
    const route = findRoute(message);
    if (!route) {
      reply = '请告诉我目的地路线（例如嵩山、武功山、千岛湖、折多山），我再查询对应坐标的天气窗口。演示天气为本地固定数据，仅供参考，请以当地气象部门预警为准。';
    } else {
      const date = parseBriefText(message).draft.date || '';
      const w = buildWeather(route.center.lat, route.center.lon, date);
      trace.push({ tool: 'fetch_weather', args: { route: route.name, date }, summary: w.available ? '可用' : `不可用：${w.reason}` });
      if (!w.available) {
        reply = `${route.name} 的天气暂不可用（${w.reason}）。${w.uncertainty}`;
      } else {
        const lines = [`${route.name} 未来天气窗口（来源 ${w.source}，获取时间 ${w.fetchedAt}）：`];
        for (const day of w.window || []) {
          lines.push(`· ${day.date}：${day.weather}，${day.tempMinC}~${day.tempMaxC}℃，降水 ${day.precipitationMm}mm，风 ${day.windMaxKmh}km/h${day.risks.length ? `；风险：${day.risks.join('；')}` : ''}`);
        }
        if ((w.warnings || []).length) lines.push(`预警提示：${(w.warnings || []).join('；')}`);
        lines.push('天气为演示固定数据，存在不确定性；出发前请复核当地气象部门最新预警。');
        reply = lines.join('\n');
      }
    }
  } else if (intent === 'gear') {
    const owner = ownerOf(ctx);
    ensureSeeded(owner, ctx);
    const gearItems = getDb().gear.get(owner) || [];
    const route = findRoute(message);
    const raw = { activity: route ? route.type : '徒步登山', hours: 8, fitness: '进阶' };
    const target = route || SEED_ROUTES[0];
    const advice = buildGearList(target, normalizeBrief(raw));
    trace.push({ tool: 'gear_ledger', args: { owner }, summary: `账本 ${gearItems.length} 件装备` });
    trace.push({ tool: 'gear_advice', args: { route: target.name }, summary: `清单 ${advice.summary.total} 项，必备缺口 ${advice.summary.missingRequired}` });
    const lines: string[] = [];
    if (gearItems.length) {
      const attention = gearItems.filter((item) => item.health.level !== '良好');
      const totalCost = gearItems.reduce((sum, item) => sum + item.metrics.totalCost, 0);
      lines.push(`你已登记 ${gearItems.length} 件装备，累计投入 ¥${totalCost.toFixed(0)}，${attention.length} 件需要关注/更换。`);
      for (const item of attention.slice(0, 3)) {
        lines.push(`· ${item.name}（${item.category}）：${item.health.level} —— ${item.health.text}`);
      }
    } else {
      lines.push('装备账本暂无记录，登记鞋靴/鞋垫/匹配袜后可自动计算次均成本与更换提示。');
    }
    lines.push(`以「${target.name}」为例的装备清单共 ${advice.summary.total} 项，必备缺口 ${advice.summary.missingRequired} 项，缺口预算约 ${advice.summary.estimatedCost.low}–${advice.summary.estimatedCost.high} 元。`);
    lines.push('清单为通用规则参考，不替代属地管理方或专业向导要求。');
    reply = lines.join('\n');
  } else if (intent === 'account') {
    reply = '账号体系已迁移到本平台：支持邮箱验证码注册/登录、密码登录、重置密码、多端设备会话管理与账号注销。'
      + '登录后在「我的」页可查看当前登录设备，跨端使用同一邮箱账号同步装备账本、行程与足垫记录；'
      + '未登录时数据按浏览器匿名标识隔离。';
  } else {
    // plan 意图：完整规则链路 + trace（照抄 agent._plan_tools）
    const raw: Record<string, unknown> = { ...((body.brief as Record<string, unknown>) || {}) };
    raw.query = raw.query || message;
    const brief = normalizeBrief(raw);
    trace.push({ tool: 'parse_brief', args: { text: raw.query }, summary: `运动类型=${brief.activity}，时长=${brief.hours}h，体能=${brief.fitness || '未填写'}` });
    const filtered = filterRoutes(SEED_ROUTES, brief);
    trace.push({ tool: 'search_routes', args: { activity: brief.activity, placeHints: brief.placeHints }, summary: `匹配候选 ${filtered.candidates.length} 条${filtered.note ? `；${filtered.note}` : ''}` });
    plan = buildDemoPlan(raw);
    trace.push({ tool: 'build_plan', args: { options: plan.options.length }, summary: `生成 ${plan.options.length} 套方案，首选 ${plan.options[0] ? plan.options[0].route.name : '无'}` });
    if (plan.options.length) {
      const top = plan.options[0];
      const w = plan.weather as WeatherWindow;
      trace.push({ tool: 'fetch_weather', args: { route: top.route.name, date: plan.brief.date || '' }, summary: w.available ? `天气可用：${w.target ? w.target.weather : ''}` : `天气不可用（${w.reason}），已明确降级` });
      const gear = top.gear.summary;
      trace.push({ tool: 'gear_advice', args: { route: top.route.name }, summary: `装备 ${gear.total} 项，必备缺口 ${gear.missingRequired} 项` });
      trace.push({ tool: 'build_checklist', args: { route: top.route.name }, summary: '生成 10 项出发前检查单与应急卡' });
      const lines = [`首选「${top.role}」：${top.route.name}（匹配分 ${top.score}/100，风险${top.route.riskLevel}，最佳季节 ${top.route.bestSeasons.join('/')}）。`];
      for (const option of plan.options.slice(1)) {
        lines.push(`备选「${option.role}」：${option.route.name}（匹配分 ${option.score}）。`);
      }
      lines.push(`装备缺口：必备 ${gear.missingRequired} 项，缺口预估 ${gear.estimatedCost.low}–${gear.estimatedCost.high} 元。`);
      if (w.available) {
        lines.push(`天气：${w.target ? w.target.weather : ''}；${(w.warnings || []).join('；')}`);
      } else {
        lines.push(`天气暂不可用（${w.reason}），请以当地气象部门为准。`);
      }
      if (top.cautions.length) lines.push(`注意：${top.cautions.join('；')}。`);
      if (top.uncertainties.length) lines.push(`不确定项：${top.uncertainties.slice(0, 2).join('；')}。`);
      lines.push('以上为行前参考，出发前请核对官方开放状态、天气与预约信息；平台不是导航或救援机构。');
      reply = lines.join('\n');
    } else {
      reply = '当前条件不足或过严，暂时无法给出方案，请补充运动类型、可支配时长、体能自评和出发日期后重试。';
    }
  }

  // 收尾 trace：恒追加 llm_summarize（只出现掩码，绝不出现完整 Key）
  const resolved = resolveSession(ctx.token);
  const cfg = resolved ? getDb().llmConfigs.get(resolved.user.id) : undefined;
  trace.push({
    tool: 'llm_summarize',
    args: { fallback: 'rule-agent' },
    summary: cfg && cfg.mode === 'custom' && cfg.last4
      ? `检测到你的模型配置（sk-…${cfg.last4}），演示模式不发起真实调用，已回退规则 Agent`
      : '演示模式：未接入真实 LLM 摘要，已回退规则 Agent',
  });
  reply += '\n（本地演示数据：回复由规则引擎生成，未调用真实模型。）';
  const result: AgentResponse = { reply, mode: 'rule-agent', model: '', trace, generatedAt: nowIso() };
  if (plan) result.plan = plan;
  return result;
}

/* ============ 自定义 LLM 配置（校验链照抄 llm_config.py，§2.11） ============ */

const MODEL_RE = /^[A-Za-z0-9][A-Za-z0-9._:/-]{0,79}$/;
const BLOCKED_SUFFIXES = ['.local', '.internal', '.localhost', '.home.arpa'];

/** 内网/保留 IPv4 段判断（演示层用正则替代 DNS 解析，语义一致） */
function isPrivateIp(host: string): boolean {
  const m = host.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/);
  if (!m) return false;
  const [a, b] = [Number(m[1]), Number(m[2])];
  if (a === 0 || a === 10 || a === 127) return true;
  if (a === 172 && b >= 16 && b <= 31) return true;
  if (a === 192 && b === 168) return true;
  if (a === 169 && b === 254) return true;
  if (a === 100 && b >= 64 && b <= 127) return true;
  return false;
}

function validateBaseUrl(raw: unknown): string {
  const value = String(raw ?? '').trim().replace(/\/+$/, '');
  if (!value) throw new DemoApiError(400, 'LLM_BASE_URL_REQUIRED', '请填写 OpenAI 兼容接口地址（例如 https://api.openai.com/v1）');
  const m = value.match(/^(https?):\/\/([^/?#]+)/);
  if (!m) throw new DemoApiError(400, 'LLM_BASE_URL_INVALID', '接口地址需为 http(s):// 开头的完整 URL');
  const scheme = m[1];
  const authority = m[2];
  if (authority.includes('@')) throw new DemoApiError(400, 'LLM_BASE_URL_INVALID', '接口地址不能包含账号密码');
  if (value.includes('?') || value.includes('#')) throw new DemoApiError(400, 'LLM_BASE_URL_INVALID', '接口地址不能包含查询参数或片段');
  const host = authority.replace(/^\[|\]$/g, '').split(':')[0].toLowerCase();
  if (!host) throw new DemoApiError(400, 'LLM_BASE_URL_INVALID', '接口地址需为 http(s):// 开头的完整 URL');
  if (scheme === 'http') throw new DemoApiError(400, 'LLM_BASE_URL_INSECURE', '自定义接口必须使用 HTTPS（本机联调例外）');
  if (['localhost', '0.0.0.0', '::', '::1'].includes(host) || BLOCKED_SUFFIXES.some((suffix) => host.endsWith(suffix))) {
    throw new DemoApiError(400, 'LLM_BASE_URL_BLOCKED', '不允许配置本机或内网地址');
  }
  if (isPrivateIp(host)) throw new DemoApiError(400, 'LLM_BASE_URL_BLOCKED', '不允许配置内网或保留地址');
  return value;
}

function validateModel(raw: unknown): string {
  const model = String(raw ?? '').trim();
  if (!model || !MODEL_RE.test(model)) {
    throw new DemoApiError(400, 'LLM_MODEL_INVALID', '模型名称格式无效（仅支持字母、数字、点、冒号、斜杠、横线、下划线）');
  }
  return model;
}

function llmView(cfg: DemoLlmConfig | undefined): LLMConfigResponse['config'] {
  if (!cfg) return { mode: 'default', baseUrl: '', model: '', apiKeyMasked: '', apiKeySet: false, updatedAt: '' };
  return {
    mode: cfg.mode,
    baseUrl: cfg.baseUrl,
    model: cfg.model,
    apiKeyMasked: cfg.last4 ? `sk-…${cfg.last4}` : '',
    apiKeySet: Boolean(cfg.apiKey),
    updatedAt: cfg.updatedAt,
  };
}

function llmPayload(userId: string, message?: string): LLMConfigResponse {
  const payload: LLMConfigResponse = {
    config: llmView(getDb().llmConfigs.get(userId)),
    defaults: {
      engine: 'rule-agent',
      model: 'deepseek-flash',
      dsh: { engine: 'DeepSeek Harness Python SDK', enabled: false, available: false, model: 'deepseek-flash', deepseekConfigured: false },
      sampleBaseUrl: 'https://api.openai.com/v1',
      sampleModel: 'gpt-4o-mini',
    },
  };
  if (message) payload.message = message;
  return payload;
}

function saveLlmConfig(body: Record<string, unknown>, ctx: DemoContext): LLMConfigResponse {
  const { user } = requireAuth(ctx);
  const d = getDb();
  const mode = String(body.mode ?? '');
  if (mode === 'default') {
    d.llmConfigs.delete(user.id);
    return llmPayload(user.id, '已恢复平台默认模型');
  }
  if (mode !== 'custom') throw new DemoApiError(400, 'LLM_MODE_INVALID', '配置模式仅支持 default 或 custom');
  const baseUrl = validateBaseUrl(body.baseUrl);
  const model = validateModel(body.model);
  const existing = d.llmConfigs.get(user.id);
  const rawKey = String(body.apiKey ?? '').trim();
  let apiKey: string;
  let last4: string;
  if (rawKey) {
    if (rawKey.length < 8 || rawKey.length > 256 || /\s/.test(rawKey)) {
      throw new DemoApiError(400, 'LLM_API_KEY_INVALID', 'API Key 格式无效（8–256 位，不含空白字符）');
    }
    apiKey = rawKey;
    last4 = rawKey.slice(-4);
  } else if (existing && existing.apiKey && existing.mode === 'custom') {
    apiKey = existing.apiKey;
    last4 = existing.last4;
  } else {
    throw new DemoApiError(400, 'LLM_API_KEY_REQUIRED', '首次启用自定义模型时必须填写 API Key');
  }
  // 只存内存；响应任何位置只出现掩码（N25/N60），绝不写入日志/console
  d.llmConfigs.set(user.id, { mode: 'custom', baseUrl, model, apiKey, last4, updatedAt: nowIso() });
  return llmPayload(user.id, '模型配置已保存');
}

/* ============ 系统 meta ============ */

function buildMeta(ctx: DemoContext): Meta {
  return {
    name: '山野智途',
    version: VERSION,
    stage: 'test',
    versionScheme: '主版本.预发布版本.测试版本',
    technology: {
      frontend: 'uni-app + Vue 3 + TypeScript + Vite',
      backend: 'FastAPI + Pydantic + SQLite',
      agent: 'DeepSeek Harness (DSH) Python SDK',
      desktop: 'Tauri 2 (wrapper for uni-app H5)',
    },
    activities: [...ACTIVITIES],
    gearCategories: [...GEAR_CATEGORIES],
    insoleProtocol: INSOLE_PROTOCOL,
    insoleDisclaimer: INSOLE_DISCLAIMER,
    boundaries: [...BOUNDARY_NOTES],
    routeCount: SEED_ROUTES.length,
    platforms: platformMatrix(ctx.platform),
    auth: {
      emailVerification: true,
      smtpConfigured: false,
      devMode: true,
      codeTtlSeconds: 600,
      tokenTtlHours: 168,
      providers: ['email-code', 'password'],
    },
    agent: {
      mode: 'demo-rule-fallback',
      enabled: false,
      available: false,
      model: 'deepseek-flash',
      deepseekConfigured: false,
      customLlm: true,
      sdk: ['dsh-sdk', 'custom-openai-sdk', 'dashscope-sdk', 'openai-sdk'],
      fallback: 'rule-agent',
      note: '演示模式：未接入真实 LLM，摘要由规则引擎生成',
    },
  };
}

/* ============ 装备 / 行程 / 足垫 CRUD ============ */

function listGearDemo(ctx: DemoContext) {
  const owner = ownerOf(ctx);
  ensureSeeded(owner, ctx);
  const items = (getDb().gear.get(owner) || []).map(enrichGear);
  const totalCost = Math.round(items.reduce((sum, item) => sum + item.metrics.totalCost, 0) * 100) / 100;
  const attention = items.filter((item) => item.health.level !== '良好').length;
  return { items, summary: { count: items.length, totalCost, attention } };
}

function createGearDemo(body: Record<string, unknown>, ctx: DemoContext) {
  const owner = ownerOf(ctx);
  ensureSeeded(owner, ctx);
  const data = sanitizeGearInput(body);
  const now = nowIso();
  const record: GearRecord = {
    id: nextId('g'),
    name: '', category: '其他', brand: '', size: '', purchaseDate: '', notes: '',
    purchasePrice: 0, uses: 0, distanceKm: 0, washCount: 0,
    metrics: { costPerUse: null, costPerKm: null, totalCost: 0 },
    health: { level: '良好', text: '' },
    createdAt: now, updatedAt: now,
    ...data,
  } as GearRecord;
  const d = getDb();
  const list = d.gear.get(owner) || [];
  list.unshift(record);
  d.gear.set(owner, list);
  return { item: enrichGear(record) };
}

function updateGearDemo(id: string, body: Record<string, unknown>, ctx: DemoContext) {
  const owner = ownerOf(ctx);
  const list = getDb().gear.get(owner) || [];
  const index = list.findIndex((item) => item.id === id);
  if (index < 0) throw new DemoApiError(404, 'GEAR_NOT_FOUND', '装备记录不存在');
  const patch = sanitizeGearInput(body, true);
  const updated: GearRecord = { ...list[index], ...patch, updatedAt: nowIso() };
  list[index] = updated;
  return { item: enrichGear(updated) };
}

function deleteGearDemo(id: string, ctx: DemoContext) {
  const owner = ownerOf(ctx);
  const list = getDb().gear.get(owner) || [];
  const index = list.findIndex((item) => item.id === id);
  if (index < 0) throw new DemoApiError(404, 'GEAR_NOT_FOUND', '装备记录不存在');
  list.splice(index, 1);
  return { ok: true };
}

function createTripDemo(body: Record<string, unknown>, ctx: DemoContext) {
  const owner = ownerOf(ctx);
  ensureSeeded(owner, ctx);
  const title = String(body.title ?? body.routeName ?? '').trim().slice(0, 100);
  if (!title) throw new DemoApiError(400, 'INVALID_TRIP', '行程标题不能为空');
  const planRaw = (body.plan as Record<string, unknown>) || {};
  const now = nowIso();
  const trip: Trip = {
    id: nextId('t'),
    title,
    routeId: String(body.routeId ?? '').slice(0, 80),
    routeName: String(body.routeName ?? '').slice(0, 100),
    date: String(body.date ?? '').slice(0, 10),
    status: body.status === 'completed' ? 'completed' : 'planned',
    role: String(body.role ?? '').slice(0, 20),
    plan: {
      distanceKm: Number(planRaw.distanceKm) || 0,
      ascentM: Number(planRaw.ascentM) || 0,
      durationHours: Number(planRaw.durationHours) || 0,
      difficulty: String(planRaw.difficulty ?? '').slice(0, 20),
    },
    actual: { distanceKm: 0, ascentM: 0, durationHours: 0, ...((body.actual as Partial<Trip['actual']>) || {}) },
    gearUsed: (Array.isArray(body.gearUsed) ? (body.gearUsed as string[]) : []).slice(0, 50),
    feedback: (body.feedback as Trip['feedback']) || {},
    report: { generatedAt: now, lines: [], suggestions: [], boundary: '' },
    createdAt: now,
    updatedAt: now,
  };
  trip.report = buildTripReport(trip);
  const d = getDb();
  const list = d.trips.get(owner) || [];
  list.unshift(trip);
  d.trips.set(owner, list);
  return { trip };
}

function updateTripDemo(id: string, body: Record<string, unknown>, ctx: DemoContext) {
  const owner = ownerOf(ctx);
  const list = getDb().trips.get(owner) || [];
  const index = list.findIndex((item) => item.id === id);
  if (index < 0) throw new DemoApiError(404, 'TRIP_NOT_FOUND', '行程不存在');
  const existing = list[index];
  const merged: Trip = { ...existing };
  if (body.title !== undefined && body.title !== null) merged.title = String(body.title).trim().slice(0, 100);
  if (body.status === 'planned' || body.status === 'completed') merged.status = body.status;
  if (body.actual && typeof body.actual === 'object') {
    const incoming = body.actual as Record<string, unknown>;
    const old = existing.actual || { distanceKm: 0, ascentM: 0, durationHours: 0 };
    const numOr = (key: 'distanceKm' | 'ascentM' | 'durationHours'): number => {
      const value = key in incoming ? Number(incoming[key]) : Number(old[key]);
      return Number.isFinite(value) ? value : Number(old[key]) || 0;
    };
    merged.actual = {
      distanceKm: numOr('distanceKm'),
      ascentM: numOr('ascentM'),
      durationHours: numOr('durationHours'),
      weatherNote: String(incoming.weatherNote ?? old.weatherNote ?? '').slice(0, 200),
    };
  }
  if (body.feedback && typeof body.feedback === 'object') {
    merged.feedback = { ...(existing.feedback || {}), ...(body.feedback as Trip['feedback']) };
  }
  if (Array.isArray(body.gearUsed)) {
    merged.gearUsed = (body.gearUsed as unknown[]).slice(0, 50).map((item) => String(item).slice(0, 80));
  }
  merged.updatedAt = nowIso();
  // 每次更新后重算报告（后端语义，前端不重复计算）
  merged.report = buildTripReport(merged);
  list[index] = merged;
  return { trip: merged };
}

function deleteTripDemo(id: string, ctx: DemoContext) {
  const owner = ownerOf(ctx);
  const list = getDb().trips.get(owner) || [];
  const index = list.findIndex((item) => item.id === id);
  if (index < 0) throw new DemoApiError(404, 'TRIP_NOT_FOUND', '行程不存在');
  list.splice(index, 1);
  return { ok: true };
}

function simulateInsoleDemo(body: Record<string, unknown>, ctx: DemoContext) {
  const owner = ownerOf(ctx);
  ensureSeeded(owner, ctx);
  const activityRaw = String(body.activity ?? 'walk');
  if (activityRaw !== 'walk' && activityRaw !== 'run') {
    throw new DemoApiError(400, 'INVALID_ACTIVITY', '活动类型仅支持 walk 或 run');
  }
  const durationRaw = Number(body.durationSec ?? 600);
  const durationSec = Math.min(1800, Math.max(30, Number.isFinite(durationRaw) ? Math.trunc(durationRaw) : 600));
  const seedRaw = Number(body.seed);
  const seed = Number.isFinite(seedRaw) && body.seed !== undefined && body.seed !== null && body.seed !== '' ? Math.trunc(seedRaw) : 20261220;
  const result = simulateInsoleSession(durationSec, activityRaw, seed);
  const minutes = Math.max(1, Math.round(durationSec / 60));
  const session: InsoleSession & { frameCount: number } = {
    id: nextId('i'),
    name: seed === ALERT_SEED
      ? '模拟越野跑 30 分钟（告警演示）'
      : `模拟${result.activity === 'run' ? '越野跑' : '徒步'} ${minutes} 分钟`,
    activity: result.activity,
    source: 'simulated',
    metrics: result.metrics,
    createdAt: nowIso(),
    frameCount: result.frameCount,
  };
  const d = getDb();
  const list = d.insole.get(owner) || [];
  list.unshift(session);
  d.insole.set(owner, list);
  return { session };
}

/* ============ 分发与延迟 ============ */

function parseQuery(queryStr: string): Record<string, string> {
  const query: Record<string, string> = {};
  if (!queryStr) return query;
  for (const pair of queryStr.split('&')) {
    const eq = pair.indexOf('=');
    if (eq < 0) continue;
    try {
      query[decodeURIComponent(pair.slice(0, eq))] = decodeURIComponent(pair.slice(eq + 1));
    } catch {
      query[pair.slice(0, eq)] = pair.slice(eq + 1);
    }
  }
  return query;
}

/** 固定延迟表（ux-spec §2.0.2；不引入随机抖动，便于请求计数断言） */
function delayFor(method: string, pathname: string): number {
  if (pathname === '/api/meta' || pathname === '/api/health' || pathname.startsWith('/api/platforms/')) return 120;
  if (pathname === '/api/routes') return 250;
  if (pathname.startsWith('/api/routes/')) return 200;
  if (pathname === '/api/brief/parse') return 220;
  if (pathname === '/api/plan') return 700;
  if (pathname === '/api/weather') return 300;
  if (pathname === '/api/agent/chat') return 900;
  if (pathname === '/api/insole/simulate') return 600;
  if (pathname === '/api/account/verification-code' || pathname === '/api/account/register' || pathname === '/api/account/login' || pathname === '/api/account/password/reset') return 300;
  if (pathname === '/api/account/llm/test') return 800;
  if (method !== 'GET') return 250;
  return 200;
}

function dispatch(method: string, pathname: string, query: Record<string, string>, data: unknown, ctx: DemoContext): unknown {
  const body: Record<string, unknown> = (data && typeof data === 'object' ? data : {}) as Record<string, unknown>;

  /* —— 系统 —— */
  if (method === 'GET' && pathname === '/api/health') {
    return { status: 'ok', name: '山野智途', version: VERSION, stage: 'test', time: nowIso() };
  }
  if (method === 'GET' && pathname === '/api/meta') return buildMeta(ctx);
  if (method === 'GET' && pathname.startsWith('/api/platforms/')) {
    const key = pathname.slice('/api/platforms/'.length);
    const matrix = platformMatrix(ctx.platform);
    if (!matrix[key]) throw new DemoApiError(404, 'PLATFORM_NOT_FOUND', '未知的客户端平台');
    return { platform: matrix[key], all: Object.keys(matrix) };
  }

  /* —— 路线（列表按后端语义剥离 elevationProfile/track） —— */
  if (method === 'GET' && pathname === '/api/routes') {
    const routes = SEED_ROUTES.map((route) => {
      const { elevationProfile, track, ...summary } = route;
      void elevationProfile;
      void track;
      return summary;
    });
    return { version: VERSION, routes };
  }
  if (method === 'GET' && pathname.startsWith('/api/routes/')) {
    const id = pathname.slice('/api/routes/'.length);
    const route = SEED_ROUTES.find((r) => r.id === id);
    if (!route) throw new DemoApiError(404, 'ROUTE_NOT_FOUND', '路线不存在或已下线');
    return { route };
  }

  /* —— 需求解析与规划 —— */
  if (method === 'POST' && pathname === '/api/brief/parse') {
    const brief = normalizeBrief({ query: String(body.text ?? '') });
    return { brief, hints: brief.parsedHints, followUps: buildFollowUps(brief) };
  }
  if (method === 'POST' && pathname === '/api/plan') return buildDemoPlan(body);
  if (method === 'GET' && pathname === '/api/weather') {
    return buildWeather(query.lat ?? '', query.lon ?? '', query.date || '');
  }

  /* —— Agent —— */
  if (method === 'POST' && pathname === '/api/agent/chat') return agentChatDemo(body, ctx);

  /* —— 装备 —— */
  if (pathname === '/api/gear') {
    if (method === 'GET') return listGearDemo(ctx);
    if (method === 'POST') return createGearDemo(body, ctx);
  }
  if (pathname.startsWith('/api/gear/')) {
    const id = pathname.slice('/api/gear/'.length);
    if (method === 'PUT') return updateGearDemo(id, body, ctx);
    if (method === 'DELETE') return deleteGearDemo(id, ctx);
  }

  /* —— 行程 —— */
  if (pathname === '/api/trips') {
    if (method === 'GET') {
      const owner = ownerOf(ctx);
      ensureSeeded(owner, ctx);
      return { items: getDb().trips.get(owner) || [] };
    }
    if (method === 'POST') return createTripDemo(body, ctx);
  }
  if (pathname.startsWith('/api/trips/')) {
    const id = pathname.slice('/api/trips/'.length);
    if (method === 'GET') {
      const owner = ownerOf(ctx);
      const trip = (getDb().trips.get(owner) || []).find((item) => item.id === id);
      if (!trip) throw new DemoApiError(404, 'TRIP_NOT_FOUND', '行程不存在');
      return { trip };
    }
    if (method === 'PUT') return updateTripDemo(id, body, ctx);
    if (method === 'DELETE') return deleteTripDemo(id, ctx);
  }

  /* —— 足垫 —— */
  if (method === 'GET' && pathname === '/api/insole/sessions') {
    const owner = ownerOf(ctx);
    ensureSeeded(owner, ctx);
    return { items: getDb().insole.get(owner) || [] };
  }
  if (method === 'POST' && pathname === '/api/insole/sessions') {
    throw new DemoApiError(501, 'NOT_IMPLEMENTED', '演示模式不支持真实特征帧上传');
  }
  if (method === 'POST' && pathname === '/api/insole/simulate') return simulateInsoleDemo(body, ctx);
  if (method === 'GET' && pathname.startsWith('/api/insole/sessions/')) {
    const id = pathname.slice('/api/insole/sessions/'.length);
    const owner = ownerOf(ctx);
    const session = (getDb().insole.get(owner) || []).find((item) => item.id === id);
    if (!session) throw new DemoApiError(404, 'INSOLE_NOT_FOUND', '足垫记录不存在');
    return { session };
  }

  /* —— 账号 —— */
  if (method === 'POST' && pathname === '/api/account/verification-code') {
    return demoAuth.requestCode(body.email, body.purpose);
  }
  if (method === 'POST' && pathname === '/api/account/register') {
    return { ...demoAuth.register(body, ctx), platforms: platformMatrix(ctx.platform) };
  }
  if (method === 'POST' && pathname === '/api/account/login') {
    return { ...demoAuth.login(body, ctx), platforms: platformMatrix(ctx.platform) };
  }
  if (method === 'POST' && pathname === '/api/account/logout') return demoAuth.logout(ctx);
  if (pathname === '/api/account/me') {
    if (method === 'GET') return { ...demoAuth.getMe(ctx), platforms: platformMatrix(ctx.platform) };
    if (method === 'PUT') return demoAuth.updateMe(body.nickname, ctx);
  }
  if (method === 'GET' && pathname === '/api/account/devices') return demoAuth.listDevices(ctx);
  if (method === 'DELETE' && pathname.startsWith('/api/account/devices/')) {
    return demoAuth.revokeDevice(pathname.slice('/api/account/devices/'.length), ctx);
  }
  if (method === 'POST' && pathname === '/api/account/password/reset') return demoAuth.resetPassword(body);
  if (method === 'DELETE' && pathname === '/api/account') return demoAuth.deleteAccount(body.password, ctx);

  /* —— 自定义 LLM —— */
  if (pathname === '/api/account/llm') {
    const { user } = requireAuth(ctx);
    if (method === 'GET') return llmPayload(user.id);
    if (method === 'PUT') return saveLlmConfig(body, ctx);
    if (method === 'DELETE') {
      getDb().llmConfigs.delete(user.id);
      return llmPayload(user.id, '已清除自定义模型配置');
    }
  }
  if (method === 'POST' && pathname === '/api/account/llm/test') {
    const { user } = requireAuth(ctx);
    const cfg = getDb().llmConfigs.get(user.id);
    if (!cfg || cfg.mode !== 'custom' || !cfg.apiKey) {
      throw new DemoApiError(400, 'LLM_NOT_CONFIGURED', '请先保存自定义模型配置后再测试');
    }
    // 演示响应：不发起真实请求、不改动已保存配置
    return { ok: true, model: cfg.model, reply: '连接成功（演示模拟，未发起真实请求）', latencyMs: 800 };
  }

  throw new DemoApiError(404, 'NOT_FOUND', '接口不存在（演示模式）');
}

/**
 * 演示请求入口：行为与真实 request 一致（成功 resolve payload；失败 reject Error(message)，
 * 错误对象附 code/status/retryAfter）。401 清 token 由 http.ts 统一处理。
 */
export function demoRequest<T>(path: string, options: { method?: string; data?: unknown }, ctx: DemoContext): Promise<T> {
  demoAuth.cleanupStaleDemoToken();
  const method = options.method || 'GET';
  const qIndex = path.indexOf('?');
  const pathname = qIndex >= 0 ? path.slice(0, qIndex) : path;
  const query = parseQuery(qIndex >= 0 ? path.slice(qIndex + 1) : '');
  const delay = delayFor(method, pathname) * (panelState.slowMo ? 3 : 1);
  return new Promise<T>((resolve, reject) => {
    setTimeout(() => {
      try {
        if (consumeFailNext()) {
          if (pathname === '/api/account/llm/test') {
            throw new DemoApiError(502, 'LLM_TEST_FAILED', '模型接口调用失败（演示注入），请检查地址、密钥与模型名');
          }
          throw new DemoApiError(0, 'NETWORK_ERROR', '网络开小差了，请检查连接后重试');
        }
        resolve(dispatch(method, pathname, query, options.data, ctx) as T);
      } catch (error) {
        reject(error instanceof Error ? error : new Error(String(error)));
      }
    }, delay);
  });
}