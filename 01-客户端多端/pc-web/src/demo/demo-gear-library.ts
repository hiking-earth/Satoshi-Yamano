/**
 * 演示层公共装备库（demo/demo-gear-library.ts）
 * 职责：与后端 app/services/gear_library.py 同步的 20 条内置装备条目（DEV 演示层，VITE_DEMO=0 时不走此路径）。
 * 红线：不含具体品牌/型号与购买链接；priceRange 为品类级参考价（非实时价格）；uncertainty 明确说明。
 */
import type { GearLibraryItem } from '@/types';

const UPDATED_AT = '2026-12-20';
const SOURCE = '内置装备库';
const UNCERTAINTY = '品类级参考价，非实时价格；不含具体品牌型号与购买链接，请以商家页面与自身需求为准。';

const RAW: Array<Omit<GearLibraryItem, 'source' | 'updatedAt' | 'uncertainty' | 'ledgerCategory'>> = [
  { id: 'gl-hiking-boots', name: '中帮防水徒步鞋', category: '鞋靴', activities: ['徒步登山', '越野跑', '自驾', '攀岩'], priceRange: [500, 1200], reason: '中帮护踝、防水膜应对湿滑与碎石路段，是单日山野徒步的核心装备。' },
  { id: 'gl-trail-shoes', name: '轻量越野跑鞋（抓地大底）', category: '鞋靴', activities: ['越野跑', '徒步登山'], priceRange: [400, 1000], reason: '深齿大底提升湿滑土路抓地力，鞋面透气排汗适合中短距离跑山。' },
  { id: 'gl-hiking-socks', name: '美利奴羊毛徒步袜', category: '其他', activities: ['徒步登山', '越野跑', '滑雪', '攀岩'], priceRange: [60, 180], reason: '羊毛混纺减少水泡与异味，中高筒包覆脚踝并搭配鞋垫使用。' },
  { id: 'gl-insole', name: '缓震运动鞋垫', category: '其他', activities: ['徒步登山', '越野跑', '骑行', '滑雪'], priceRange: [50, 200], reason: '替换原装薄垫提升缓冲与贴合，需按鞋码裁剪并定期检查磨损。' },
  { id: 'gl-daypack', name: '双肩徒步背包 20–35L', category: '背包', activities: ['徒步登山', '自驾', '攀岩'], priceRange: [250, 800], reason: '带腰带与胸扣分散负重，容量按 1 日到 2 日行程选择。' },
  { id: 'gl-trail-vest', name: '越野跑水袋背心 5–10L', category: '背包', activities: ['越野跑'], priceRange: [300, 900], reason: '贴合跑动不晃动，前置软水壶便于补给。' },
  { id: 'gl-base-layer', name: '速干排汗内层衣', category: '服装', activities: ['徒步登山', '越野跑', '骑行', '滑雪', '攀岩'], priceRange: [150, 400], reason: '贴身排汗避免棉质吸汗后失温，按季节选择薄厚。' },
  { id: 'gl-shell', name: '轻量硬壳冲锋衣', category: '服装', activities: ['徒步登山', '越野跑', '骑行', '滑雪', '自驾', '攀岩'], priceRange: [600, 2000], reason: '防风防雨的最外层保险，山区天气变化快时必备。' },
  { id: 'gl-insulation', name: '轻量抓绒/羽绒中层', category: '服装', activities: ['徒步登山', '滑雪', '自驾', '攀岩'], priceRange: [200, 800], reason: '休息与高海拔时保温，按温度选择抓绒或羽绒。' },
  { id: 'gl-headlamp', name: '头灯（含备用电池）', category: '照明', activities: ['徒步登山', '越野跑', '滑雪', '自驾', '攀岩'], priceRange: [100, 350], reason: '行程延误或天黑时解放双手，比手机照明更可靠。' },
  { id: 'gl-poles', name: '登山杖（一对）', category: '配件', activities: ['徒步登山', '攀岩'], priceRange: [120, 500], reason: '长下坡减少膝部负担，湿滑路面提升平衡。' },
  { id: 'gl-bottle', name: '保温水壶 / 软水壶', category: '饮水', activities: ['徒步登山', '越野跑', '骑行', '滑雪', '自驾', '攀岩', '水上'], priceRange: [80, 300], reason: '按行程时长与补给点规划饮水，冬季优先保温壶。' },
  { id: 'gl-firstaid', name: '急救包与保温毯', category: '安全', activities: ['徒步登山', '越野跑', '骑行', '滑雪', '自驾', '攀岩', '水上'], priceRange: [80, 250], reason: '创可贴、弹性绷带、消毒片与保温毯应对常见擦伤与失温风险。' },
  { id: 'gl-helmet-climb', name: '攀岩头盔与安全带', category: '护具', activities: ['攀岩'], priceRange: [600, 1600], reason: '落石防护与坠落制动的基础个人防护装备，需按规范检查。' },
  { id: 'gl-goggle', name: '滑雪护目镜与面罩', category: '护具', activities: ['滑雪'], priceRange: [200, 900], reason: '雪面强反光与寒风环境下保护眼睛和面部。' },
  { id: 'gl-bike-helmet', name: '骑行头盔与手套', category: '护具', activities: ['骑行'], priceRange: [200, 800], reason: '头盔是骑行必需护具，手套缓解长途握把麻木。' },
  { id: 'gl-lifejacket', name: '救生衣（合格浮力等级）', category: '护具', activities: ['水上'], priceRange: [150, 500], reason: '水上活动必备浮力装备，须选择合格产品并正确穿戴。' },
  { id: 'gl-car-kit', name: '车载充气泵与拖车绳', category: '配件', activities: ['自驾'], priceRange: [150, 500], reason: '非铺装路面胎压调整与脱困应急使用。' },
  { id: 'gl-sun-care', name: '防晒与驱蚊用品', category: '消耗品', activities: ['徒步登山', '越野跑', '骑行', '自驾', '攀岩', '水上'], priceRange: [40, 150], reason: '高海拔与林区紫外线、蚊虫防护。' },
  { id: 'gl-drybag', name: '防水袋 / 电子产品防水套', category: '配件', activities: ['水上', '徒步登山', '骑行', '滑雪'], priceRange: [30, 150], reason: '保护手机、证件与备用衣物免受雨水或浸水影响。' },
];

const LEDGER_MAP: Record<string, string> = { 背包: '背负', 安全: '急救', 护具: '其他', 配件: '其他', 饮水: '其他', 消耗品: '其他', 推荐: '其他' };

export function ledgerCategoryOf(category: string): string {
  return LEDGER_MAP[category] || category;
}

export function allDemoLibrary(): GearLibraryItem[] {
  return RAW.map((item) => ({
    ...item,
    source: SOURCE,
    updatedAt: UPDATED_AT,
    uncertainty: UNCERTAINTY,
    ledgerCategory: ledgerCategoryOf(item.category),
  }));
}

export function filterDemoLibrary(query: Record<string, string>): { items: GearLibraryItem[]; categories: string[]; activities: string[] } {
  const all = allDemoLibrary();
  let items = all;
  if (query.category) items = items.filter((item) => item.category === query.category);
  if (query.activity) items = items.filter((item) => item.activities.includes(query.activity));
  if (query.q) {
    const keyword = query.q.trim().toLowerCase();
    items = items.filter((item) => `${item.name} ${item.category} ${item.reason} ${item.activities.join(' ')}`.toLowerCase().includes(keyword));
  }
  return {
    items,
    categories: Array.from(new Set(all.map((item) => item.category))),
    activities: Array.from(new Set(all.flatMap((item) => item.activities))),
  };
}

/** 演示层季节推荐榜：照抄后端 planner.rank_recommended 的权重与稳定排序 */
export function rankDemoRecommended(routes: Array<Record<string, unknown>>, season: string, limit = 6): Array<Record<string, unknown>> {
  const adjacent: Record<string, string[]> = { 春: ['夏', '冬'], 夏: ['春', '秋'], 秋: ['夏', '冬'], 冬: ['秋', '春'] };
  const scored = (routes as Array<Record<string, unknown> & { id: string }>).map((route) => {
    let score = 0;
    const reasons: string[] = [];
    const best = (route.bestSeasons as string[]) || [];
    if (best.includes(season)) { score += 60; reasons.push(`最佳季节匹配（${best.join('/')}）`); }
    else if (adjacent[season].some((item) => best.includes(item))) { score += 15; reasons.push(`季节相近可考虑（最佳 ${best.join('/')}）`); }
    const risk = String(route.riskLevel || '');
    if (risk === '低') { score += 15; reasons.push('风险等级低，适合稳健出行'); }
    else if (risk === '中') { score += 6; reasons.push('风险中等，需关注天气与路段提示'); }
    const difficulty = String(route.difficulty || '');
    if (difficulty === '新手') { score += 10; reasons.push('难度新手，适合作为入门选择'); }
    else if (difficulty === '进阶') { score += 5; reasons.push('难度进阶，适合有一定经验者'); }
    else if (difficulty === '挑战') { score += 2; reasons.push('难度挑战，需充分准备与评估体能'); }
    const distance = Number(route.distanceKm) || 0;
    const hours = Number(route.durationHours) || 0;
    if (distance <= 12 && hours <= 8) { score += 10; reasons.push('半日/一日里程友好'); }
    else if (distance <= 20 && hours <= 12) { score += 4; reasons.push('一日行程可安排'); }
    else if (distance > 20 || hours > 12) score -= 5;
    if (((route.supplies as string[]) || []).length >= 2 || ((route.exits as string[]) || []).length >= 3) { score += 5; reasons.push('补给与下撤点相对完善'); }
    return { ...route, recommendScore: Math.max(0, Math.min(100, Math.round(score))), reasons, season };
  });
  scored.sort((a, b) => (b.recommendScore - a.recommendScore) || String(a.id).localeCompare(String(b.id)));
  return scored.slice(0, Math.max(1, Math.min(20, limit))).map((item, index) => ({ ...item, rank: index + 1 })) as Array<Record<string, unknown>>;
}
