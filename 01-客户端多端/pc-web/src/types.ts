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
  segments?: GeoPoint[][]; trackKind?: string;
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
  catalogMatches?: CatalogRow[];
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
  /** v0.8：新增运动的示意说明（滑雪/攀岩/骑行为非步态或低步频场景，不代表真实测量） */
  scenarioNote?: string;
  activityLabel?: string;
}

export type InsoleActivity = 'walk' | 'run' | 'ski' | 'climb' | 'ride';

export interface InsoleSession {
  id: string;
  name: string;
  activity: InsoleActivity;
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
  /** v0.4：结构化推荐（仅库内路线带坐标可打点）与地图焦点 */
  recommendations?: AgentRecommendations;
  mapFocus?: AgentMapFocus;
  llmNote?: string;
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

/* ================= v0.4 / v0.5 新增契约 ================= */

export type ThemeId = 'alpine-pop' | 'trail-neon' | 'mist-mint' | 'air-white' | 'sunset-ridge' | 'acid-cargo' | 'editorial-zine' | 'clay-pop';
export type ThemeMode = 'light' | 'dark';
export type ThemeStatus = 'ready' | 'coming';

export interface GlobeThemePalette {
  oceanLight: string;
  oceanDeep: string;
  landLight: string;
  landDark: string;
  landEdge: string;
  graticule: string;
  stageBg: string;
  sun: string;
  hill1: string;
  hill2: string;
  ink: string;
  marker: string;
  markerSelected: string;
}

export interface MapThemePalette {
  background: string;
  water: string;
  park: string;
  roadMajor: string;
  roadMajorAlt: string;
  roadMinor: string;
  roadCase: string;
  label: string;
  labelHalo: string;
  poi: string;
  block: string;
}

export interface ThemeDefinition {
  id: ThemeId;
  name: string;
  enName: string;
  mode: ThemeMode;
  status: ThemeStatus;
  description: string;
  swatch: string[];
  tokens: { bg: string; panel: string; text: string; muted: string; accent: string; caution: string; border: string; radius: string };
  globe: GlobeThemePalette;
  map: MapThemePalette;
}

export interface UserRoute {
  catalogNotice?:string
  sport?:string; sportLabel?:string
  id: string;
  source: 'ai' | 'manual' | 'favorite' | string;
  libraryRouteId: string;
  title: string;
  activity: string;
  summary: string;
  distanceKm: number;
  ascentM: number;
  durationHours: number;
  difficulty: string;
  score: number;
  lat: number | null;
  lon: number | null;
  plan: Record<string, unknown>;
  createdAt: string;
  updatedAt: string;
}

export interface GearRecommendation {
  id: string;
  name: string;
  category: string;
  priceRange: number[];
  reason: string;
  sourceType: 'ai' | 'forum' | 'builtin' | string;
  sourceUrl: string;
  sourceTitle: string;
  sourcePostId: string;
  authorName: string;
  retrievedAt: string;
  uncertainty: string;
  status: 'active' | 'wishlist' | 'ignored' | 'owned' | string;
  /** v0.8：对应装备台账类别（护具/配件/饮水等映射为账本合法 10 类） */
  ledgerCategory?: string;
  createdAt: string;
}

export interface ForumPost {
  id: string;
  title: string;
  body: string;
  category: 'gear' | 'route' | 'qa' | string;
  categoryLabel: string;
  tags: string[];
  routeId: string;
  routeName: string;
  gearName: string;
  images: string[];
  likes: number;
  comments: number;
  liked: boolean;
  authorName: string;
  createdAt: string;
  updatedAt: string;
}

export interface ForumComment {
  id: string;
  postId: string;
  authorName: string;
  body: string;
  createdAt: string;
}

export interface AgentRecommendationRoute {
  routeId: string;
  name: string;
  score: number;
  reason: string;
  lat: number | null;
  lon: number | null;
  inLibrary: boolean;
  region?: string;
  distanceKm?: number;
  ascentM?: number;
  durationHours?: number;
  updatedAt?: string;
  sourceLabel?: string;
  activity?: string;
  difficulty?: string;
  /** v0.8：Agent 推荐路线已自动收录到我的路线（source=ai） */
  saved?: boolean;
  savedRouteId?: string;
  libraryRouteId?: string;
}

export interface AgentRecommendationGear {
  id?: string;
  name: string;
  category: string;
  priceRange: number[];
  reason: string;
  sourceType: 'ai' | 'builtin' | 'forum' | string;
  sourceUrl: string;
  sourceTitle: string;
  retrievedAt: string;
  uncertainty: string;
  /** v0.8：Agent 推荐装备已写入推荐装备（去重）并标记 id；ledgerCategory 供「加入我的装备」映射 */
  saved?: boolean;
  savedRecommendationId?: string;
  ledgerCategory?: string;
}

export interface AgentRecommendations {
  routes: AgentRecommendationRoute[];
  gear: AgentRecommendationGear[];
}

export interface AgentMapFocus {
  lat: number;
  lon: number;
  zoom?: number;
  routeId?: string;
}

export interface AgentMessageRecord {
  id: string;
  role: 'user' | 'assistant' | string;
  content: string;
  cards?: { routes?: AgentRecommendationRoute[]; gear?: AgentRecommendationGear[]; scan?: GearScanResult; plan?: PlanResponse } | Record<string, unknown>;
  mode?: string;
  model?: string;
  generatedAt?: string;
}

export interface GearScanItem {
  name: string;
  category: string;
  brand: string;
  model: string;
  condition: 'new' | 'good' | 'worn' | 'unknown' | string;
  confidence: number;
  estimatedPrice: number | null;
  notes: string;
}

export interface GearScanResult {
  scanId: string;
  items: GearScanItem[];
  sceneNote: string;
  uncertain: string[];
  model: string;
  provider: string;
  elapsedMs: number;
}

export interface TranscribeResult {
  text: string;
  language: string;
  durationMs: number;
  model: string;
  provider: string;
  elapsedMs: number;
}

export interface MultimodalStatus {
  vision: { enabled: boolean; available: boolean; model: string };
  asr: { enabled: boolean; available: boolean; model: string };
}


/* ================= v0.8 新增契约（季节推荐榜单 / 公共装备库） ================= */

export interface RecommendedRoute extends Route {
  sport?:string; sportLabel?:string
  rank: number;
  recommendScore: number;
  reasons: string[];
  season: string;
}

export interface RecommendedRoutesResponse {
  version: string;
  season: '春' | '夏' | '秋' | '冬' | string;
  generatedAt: string;
  rule: string;
  items: RecommendedRoute[];
}

export interface GearLibraryItem {
  id: string;
  name: string;
  category: string;
  activities: string[];
  priceRange: number[];
  reason: string;
  source: string;
  updatedAt: string;
  uncertainty: string;
  ledgerCategory: string;
}

export interface GearLibraryResponse {
  version: string;
  items: GearLibraryItem[];
  total: number;
  source: string;
  updatedAt: string;
  categories: string[];
  activities: string[];
}

/** 目录资料与评分路线分开，空值不视为零。 */
export interface SportCount {sport:string;label:string;count:number;kinds:string[]}
export interface CatalogPage {
  total:number;mapTotal:number;page:number;limit:number;sports:SportCount[];items:CatalogRow[]
  options:{hours:boolean;distance:boolean;difficulty:string[];region:string[]}
}
export interface CatalogRow {
  batch?:string
  sport:string;sportLabel:string;sourceType:string;duplicateName:boolean;location?:string
  altitudeM?:number;ascentM?:number;depthMinM?:number;depthMaxM?:number;entryType?:string;difficulty?:string
  id:string; name:string; alias?:string; region:string; kind:string; category:string; type:string
  status:string; coordinateStatus:string; coordinateRole:string; riskStatus:string; reviewedAt?:string
  mapEligible:boolean; plannerEligible:boolean; center:RouteCenter|null; trackKind:string
  distanceKm:number|null; durationHours:number|null; durationEstimated:boolean; durationDays:number|null
  reasons:string[]
}
export interface CatalogDetail extends CatalogRow {
  visibilityMinM?:number;visibilityMaxM?:number;waterTempMinC?:number;waterTempMaxC?:number
  current?:string;bestMonths?:number[];marineLife?:string[]
  summary?:string; segments:GeoPoint[][]; flags:string[]
  sources:{label:string;url:string;collectedAt?:string;recordId?:string}[]
  evidence:Record<string,{url:string;method:string;license:string;checkedAt:string;objectId?:number;version?:number}>
}
export interface CatalogPoint {lat:number;lon:number;members:{id:string;name:string;region:string}[]}
