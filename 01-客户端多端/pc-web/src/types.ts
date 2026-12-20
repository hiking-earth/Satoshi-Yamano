/**
 * 前端类型契约（types.ts）
 * 职责：与 FastAPI 的 camelCase JSON 响应/请求一一对应（见 02-接入与安全层/contracts/openapi-v0.3.yaml），
 * 覆盖路线、规划、装备、行程、足垫、账号多端、平台矩阵与 Agent 响应。
 */
export type PlatformKey = 'h5' | 'desktop' | 'app' | 'mp-weixin';

export interface PlatformInfo {
  key: PlatformKey | string;
  label: string;
  globe: string;
  status: 'ready' | 'planned' | string;
  features: string[];
  notes: string;
}

export interface RouteSource {
  label: string;
  url?: string;
  checkedAt?: string;
}

export interface ElevationPoint {
  km: number;
  elev: number;
}

export interface GeoPoint {
  lat: number;
  lon: number;
}

export interface RouteCenter {
  lat: number;
  lon: number;
}

export interface Route {
  id: string;
  name: string;
  type: string;
  region: string;
  center: RouteCenter;
  distanceKm: number;
  ascentM: number;
  durationHours: number;
  difficulty: string;
  riskLevel: string;
  packStyle: string;
  bestSeasons: string[];
  signal: string;
  permit: string;
  supplies: string[];
  exits: string[];
  rescue: { name: string; phone: string };
  riskPoints: string[];
  highlights: string[];
  elevationProfile?: ElevationPoint[];
  track?: GeoPoint[];
  gearNeeds: string[];
  source: RouteSource;
  updatedAt: string;
  confidence: string;
  uncertainty: string[];
  summary: string;
}

export interface PlanBrief {
  query: string;
  parsedHints: string[];
  activity: string;
  hours: number | null;
  fitness: string;
  date: string;
  party: string;
  budget: number | null;
  riskTolerance: string;
  ownedGear: string[];
  emergencyContact: string;
  placeHints: string[];
}

export interface GearItem {
  id: string;
  name: string;
  category: string;
  necessity: '必备' | '建议' | '可选';
  ownedTag: string;
  why: string;
  canRent: boolean;
  alt: string;
  priceRange: number[];
  quantity: number;
  owned: boolean;
  priority?: number;
}

export interface GearList {
  items: GearItem[];
  gaps: GearItem[];
  summary: {
    total: number;
    owned: number;
    missingRequired: number;
    estimatedCost: { low: number; high: number };
  };
  notes: string[];
}

export interface ChecklistItem {
  id: string;
  label: string;
  detail: string;
  done: boolean;
}

export interface EmergencyCard {
  contact: string;
  meetingPoint: string;
  routeName: string;
  region: string;
  planSummary: string;
  nearestRescue: { name: string; phone: string };
  exits: string[];
  boundary: string;
}

export interface PlanOption {
  roleKey: 'steady' | 'challenge' | 'bailout';
  role: string;
  route: Route;
  score: number;
  breakdown: { fitness: number; time: number; season: number; risk: number; support: number };
  reasons: string[];
  cautions: string[];
  uncertainties: string[];
  confidence: string;
  source: RouteSource;
  updatedAt: string;
  gear: GearList;
  checklist: ChecklistItem[];
  emergencyCard: EmergencyCard;
}

export interface WeatherDay {
  date: string;
  weatherCode: number;
  weather: string;
  tempMaxC: number;
  tempMinC: number;
  precipitationMm: number;
  windMaxKmh: number;
  risks: string[];
}

export interface WeatherWindow {
  available: boolean;
  source: string;
  fetchedAt?: string;
  reason?: string;
  uncertainty?: string;
  targetDate?: string | null;
  target?: WeatherDay | null;
  window?: WeatherDay[];
  warnings?: string[];
  note?: string;
  targetRouteId?: string;
  targetRouteName?: string;
}

export interface AiInfo {
  mode: string;
  enabled: boolean;
  note?: string;
  summary?: string;
  model?: string;
}

export interface PlanResponse {
  version?: string;
  brief: PlanBrief;
  conditions: { key: string; label: string; value: string }[];
  followUps: { field: string; question: string; options: string[] }[];
  preliminary: boolean;
  note: string;
  options: PlanOption[];
  summary: { headline: string; text: string; basis: string[] };
  boundaries: string[];
  generatedAt: string;
  weather?: WeatherWindow;
  ai?: AiInfo;
}

export interface GearRecord {
  id: string;
  name: string;
  category: string;
  brand: string;
  size: string;
  purchaseDate: string;
  purchasePrice: number;
  uses: number;
  distanceKm: number;
  washCount: number;
  notes: string;
  metrics: { costPerUse: number | null; costPerKm: number | null; totalCost: number };
  health: { level: string; text: string };
  createdAt: string;
  updatedAt: string;
}

export interface Trip {
  id: string;
  title: string;
  routeId: string;
  routeName: string;
  date: string;
  status: 'planned' | 'completed';
  role: string;
  plan: { distanceKm: number; ascentM: number; durationHours: number; difficulty: string };
  actual: { distanceKm: number; ascentM: number; durationHours: number; weatherNote?: string };
  gearUsed: string[];
  feedback: { difficulty?: number; comfort?: number; issue?: string; highlight?: string };
  report: { generatedAt: string; lines: string[]; suggestions: string[]; boundary: string };
  createdAt: string;
  updatedAt: string;
}

export interface InsoleZone {
  zone: string;
  label: string;
  leftAvg: number;
  rightAvg: number;
}

export interface InsoleMetrics {
  protocol: string;
  durationSec: number;
  frames: number;
  steps: number;
  avgCadence: number;
  balanceIndex: number;
  loadShare: { left: number; right: number };
  pressureByZone: InsoleZone[];
  avgContactMs: number;
  peakImpactG: number;
  cadenceChangePct: number;
  hints: string[];
  confidence: string;
  disclaimer: string;
}

export interface InsoleSession {
  id: string;
  name: string;
  activity: 'walk' | 'run';
  source: string;
  metrics: InsoleMetrics;
  createdAt: string;
}

export interface User {
  id: string;
  email: string;
  nickname: string;
  emailVerified: boolean;
  createdAt: string;
}

export interface SessionInfo {
  id: string;
  platform: string;
  clientId: string;
  userAgent: string;
  createdAt: number;
  expiresAt: number;
  current?: boolean;
}

export interface AuthResponse {
  token: string;
  expiresAt: number;
  user: User;
  session: SessionInfo;
  platforms?: Record<string, PlatformInfo>;
}

export interface VerificationCodeResponse {
  sent: boolean;
  purpose: string;
  expiresIn: number;
  resendAfter: number;
  message: string;
  devCode?: string;
}

export interface AgentTraceItem {
  tool: string;
  args: Record<string, unknown>;
  summary: string;
}

export interface AgentResponse {
  reply: string;
  mode: string;
  model?: string;
  trace: AgentTraceItem[];
  generatedAt: string;
  plan?: PlanResponse;
}

export interface Meta {
  name: string;
  version: string;
  stage: string;
  versionScheme: string;
  technology: { frontend: string; backend: string; agent?: string; desktop?: string };
  activities: string[];
  gearCategories: string[];
  insoleProtocol: string;
  insoleDisclaimer: string;
  boundaries: string[];
  routeCount: number;
  platforms: Record<string, PlatformInfo>;
  auth: {
    emailVerification: boolean;
    smtpConfigured: boolean;
    devMode: boolean;
    codeTtlSeconds: number;
    tokenTtlHours: number;
    providers: string[];
  };
  agent: Record<string, unknown>;
}


export interface LLMConfigView {
  mode: 'default' | 'custom';
  baseUrl: string;
  model: string;
  apiKeyMasked: string;
  apiKeySet: boolean;
  updatedAt: string;
}

export interface LLMConfigDefaults {
  engine: string;
  model: string;
  dsh: {
    engine: string;
    sdkVersion?: string;
    enabled: boolean;
    available: boolean;
    model: string;
    deepseekConfigured: boolean;
  };
  sampleBaseUrl: string;
  sampleModel: string;
}

export interface LLMConfigResponse {
  config: LLMConfigView;
  defaults: LLMConfigDefaults;
  message?: string;
}

export interface LLMTestResponse {
  ok: boolean;
  model: string;
  reply: string;
  latencyMs: number;
}
