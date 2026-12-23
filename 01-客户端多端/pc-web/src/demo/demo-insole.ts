/**
 * 演示足垫模拟（demo/demo-insole.ts）
 * 职责：移植 backend/app/services/insole.py 的确定性模拟与指标解算（仅 DEV 演示层使用）：
 * mulberry32 PRNG 替代 Python random（同 seed 结果完全一致）；walk/run 基线、疲劳因子（progress>0.66）、
 * 左右负荷 scale、四区压力、BI=(L−R)/(L+R)、后半程步频变化；hints 阈值照抄后端
 * （cadenceChangePct≤−5 / |BI|≥0.1 / peakImpactG≥5.5，ux-spec R3）。
 * 告警演示样本：seed=888888 → run 1800s + 疲劳加剧参数（步频降幅×2.2、右负荷恒定 −12%、冲击×1.6），
 * 保证三项阈值全部触发，用于演示危险色 + 三档预警。
 */
import type { InsoleActivity, InsoleMetrics, InsoleZone } from '@/types';

export const INSOLE_PROTOCOL = 'insole-feature-frame-v1';
export const INSOLE_DISCLAIMER = '智能足垫为运动辅助与安全提示硬件，不是医疗器械，不用于疾病的诊断、治疗、监护或预防；持续疼痛或明显异常请停止运动并咨询专业人员。';
const ZONES = ['heel', 'midfoot', 'forefoot', 'toes'] as const;
const ZONE_LABELS: Record<string, string> = { heel: '足跟', midfoot: '足弓', forefoot: '前掌', toes: '趾区' };

/** mulberry32：确定性 PRNG（同 seed 序列完全一致，替代 Python random.Random） */
export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function round(value: number, digits = 2): number {
  const factor = 10 ** digits;
  return Math.round(value * factor) / factor;
}

interface DemoFrame {
  seq: number;
  ts: number;
  activity: InsoleActivity;
  steps: number;
  pressure: { left: number[]; right: number[] };
  impactG: number;
  contactMs: number;
}

/** 对应 insole.compute_insole_metrics：指标解算与三档 hints（阈值/文案照抄后端） */
export function computeInsoleMetrics(frames: DemoFrame[]): InsoleMetrics {
  let stepsTotal = 0;
  let leftLoad = 0;
  let rightLoad = 0;
  let contactSum = 0;
  let contactCount = 0;
  let peakImpact = 0;
  const zoneSum = { left: [0, 0, 0, 0], right: [0, 0, 0, 0] };
  for (const frame of frames) {
    stepsTotal += frame.steps;
    for (let i = 0; i < 4; i++) {
      const lv = frame.pressure.left[i];
      const rv = frame.pressure.right[i];
      zoneSum.left[i] += lv;
      zoneSum.right[i] += rv;
      leftLoad += lv;
      rightLoad += rv;
    }
    if (frame.contactMs > 0) {
      contactSum += frame.contactMs;
      contactCount += 1;
    }
    peakImpact = Math.max(peakImpact, frame.impactG);
  }
  const count = frames.length;
  const totalLoad = leftLoad + rightLoad;
  const balanceIndex = totalLoad > 0 ? round((leftLoad - rightLoad) / totalLoad, 3) : 0;
  const leftShare = totalLoad > 0 ? round((leftLoad / totalLoad) * 100, 1) : 50;
  const rightShare = round(100 - leftShare, 1);
  const avgContact = contactCount ? round(contactSum / contactCount, 0) : 0;
  const pressureByZone: InsoleZone[] = ZONES.map((zone, i) => ({
    zone,
    label: ZONE_LABELS[zone],
    leftAvg: round(zoneSum.left[i] / count, 1),
    rightAvg: round(zoneSum.right[i] / count, 1),
  }));

  const third = Math.max(1, Math.floor(count / 3));
  const first = frames.slice(0, third);
  const last = frames.slice(-third);
  const firstCadence = (first.reduce((s, f) => s + f.steps, 0) / first.length) * 60;
  const lastCadence = (last.reduce((s, f) => s + f.steps, 0) / last.length) * 60;
  const cadenceChange = firstCadence > 0 ? round(((lastCadence - firstCadence) / firstCadence) * 100, 1) : 0;

  const hints: string[] = [];
  if (cadenceChange <= -5) {
    hints.push(`后半程步频较前半程下降约 ${Math.abs(cadenceChange)}%，可能有疲劳积累，建议在下一处补给点休整并补充水分与能量。`);
  }
  if (Math.abs(balanceIndex) >= 0.1) {
    hints.push(`左右负荷差异偏大（平衡指数 ${balanceIndex}），建议检查鞋垫配对、鞋带松紧与鞋底磨损；若持续不适请咨询专业人员。`);
  }
  if (peakImpact >= 5.5) {
    hints.push(`本次峰值冲击约 ${round(peakImpact, 1)} g 偏高，建议检查落地方式与鞋靴缓震状态，下坡注意控速。`);
  }
  if (!hints.length) {
    hints.push('本次步态与负荷指标相对平稳，建议结合主观感受继续观察趋势。');
  }

  return {
    protocol: INSOLE_PROTOCOL,
    durationSec: count,
    frames: count,
    steps: stepsTotal,
    avgCadence: round((stepsTotal / count) * 60, 1),
    balanceIndex,
    loadShare: { left: leftShare, right: rightShare },
    pressureByZone,
    avgContactMs: avgContact,
    peakImpactG: round(peakImpact, 2),
    cadenceChangePct: cadenceChange,
    hints,
    confidence: '演示数据（特征帧）',
    disclaimer: INSOLE_DISCLAIMER,
  };
}

/** 告警演示样本约定 seed（ux-spec §2.9） */
export const ALERT_SEED = 888888;

/** v0.8 各运动确定性预设（walk/run 与旧版完全一致，新运动为低频/非步态示意参数） */
const DEMO_PRESETS: Record<InsoleActivity, {
  cadence: number; contactMs: number; impactG: number; zones: number[];
  leftBase: number; rightBase: number; rightFatigue: number; cadenceDrop: number; contactRise: number; impactRise: number;
  leftZoneFatigue: number; rightZoneFatigue: number;
}> = {
  walk: { cadence: 108, contactMs: 272, impactG: 2.4, zones: [112, 55, 92, 30], leftBase: 1.03, rightBase: 0.97, rightFatigue: -0.05, cadenceDrop: 0.08, contactRise: 0.07, impactRise: 0.06, leftZoneFatigue: 0.06, rightZoneFatigue: 0.03 },
  run: { cadence: 168, contactMs: 222, impactG: 3.7, zones: [88, 62, 128, 40], leftBase: 1.03, rightBase: 0.97, rightFatigue: -0.05, cadenceDrop: 0.08, contactRise: 0.07, impactRise: 0.06, leftZoneFatigue: 0.06, rightZoneFatigue: 0.03 },
  ski: { cadence: 76, contactMs: 340, impactG: 5.6, zones: [122, 46, 116, 44], leftBase: 1.10, rightBase: 0.90, rightFatigue: -0.04, cadenceDrop: 0.05, contactRise: 0.05, impactRise: 0.05, leftZoneFatigue: 0.04, rightZoneFatigue: 0.02 },
  climb: { cadence: 26, contactMs: 620, impactG: 1.4, zones: [58, 86, 150, 112], leftBase: 1.13, rightBase: 0.87, rightFatigue: -0.02, cadenceDrop: 0.03, contactRise: 0.04, impactRise: 0.02, leftZoneFatigue: 0.02, rightZoneFatigue: 0.02 },
  ride: { cadence: 18, contactMs: 180, impactG: 1.1, zones: [108, 86, 46, 14], leftBase: 1.015, rightBase: 0.985, rightFatigue: -0.01, cadenceDrop: 0.02, contactRise: 0.02, impactRise: 0.02, leftZoneFatigue: 0.01, rightZoneFatigue: 0.01 },
};
export const ACTIVITY_LABELS: Record<InsoleActivity, string> = { walk: '徒步', run: '越野跑', ski: '滑雪', climb: '攀岩', ride: '骑行' };
export const SCENARIO_NOTES: Record<InsoleActivity, string> = {
  walk: '', run: '',
  ski: '滑雪为非步态低频大步幅场景的示意模拟，不代表真实测量。',
  climb: '攀岩为极低步频静态受力场景的示意模拟，不代表真实测量。',
  ride: '骑行为非步态场景的示意模拟（步频/触地不适用，仅作低值示意），不代表真实测量。',
};

/**
 * 对应 insole.simulate_insole_session：逐秒生成特征帧后解算。
 * 为什么用固定起始时间戳：保证同 seed 的帧序列与指标完全可复现（步骤 2 断言）。
 * v0.8：支持 walk / run / ski / climb / ride（非步态或低步频场景为示意模拟）；seed=ALERT_SEED 仍强制 run 告警样本。
 */
export function simulateInsoleSession(durationSec = 600, activity: InsoleActivity = 'walk', seed = 20261220): { metrics: InsoleMetrics; activity: InsoleActivity; frameCount: number } {
  const alert = seed === ALERT_SEED;
  // 告警样本强制 run 1800s（三项阈值全部触发）
  const seconds = alert ? 1800 : Math.min(1800, Math.max(30, Math.trunc(durationSec || 600)));
  const mode: InsoleActivity = alert ? 'run' : (activity in DEMO_PRESETS ? activity : 'walk');
  const rng = mulberry32(Math.trunc(seed || 20261220));
  const preset = DEMO_PRESETS[mode];
  const base = { cadence: preset.cadence, contactMs: preset.contactMs, impactG: preset.impactG, zones: preset.zones };
  // 告警加剧参数：步频降幅×2.2、右负荷恒定 −12%（叠加疲劳 −5%）、冲击×1.6
  const cadenceDrop = alert ? 0.08 * 2.2 : preset.cadenceDrop;
  const rightBias = alert ? 0.12 : 0;
  const impactMul = alert ? 1.6 : 1;

  const frames: DemoFrame[] = [];
  let stepAcc = 0;
  const startMs = 1766192400000;
  for (let i = 0; i < seconds; i++) {
    const progress = i / seconds;
    const fatigueFactor = progress > 0.66 ? (progress - 0.66) / 0.34 : 0;
    const cadence = base.cadence * (1 - cadenceDrop * fatigueFactor) + (rng() - 0.5) * 4;
    const contact = base.contactMs * (1 + preset.contactRise * fatigueFactor) + (rng() - 0.5) * 16;
    const impact = base.impactG * impactMul * (1 + preset.impactRise * fatigueFactor) + (rng() - 0.5) * 0.35;
    stepAcc += cadence / 60;
    const steps = Math.trunc(stepAcc);
    stepAcc -= steps;
    const leftScale = preset.leftBase + (rng() - 0.5) * 0.04;
    const rightScale = preset.rightBase - rightBias + preset.rightFatigue * fatigueFactor + (rng() - 0.5) * 0.04;
    const left = base.zones.map((z, j) => round(z * leftScale * (1 + (j === 0 ? preset.leftZoneFatigue * fatigueFactor : 0)) + (rng() - 0.5) * 4, 1));
    const right = base.zones.map((z, j) => round(z * rightScale * (1 + (j === 0 ? preset.rightZoneFatigue * fatigueFactor : 0)) + (rng() - 0.5) * 4, 1));
    frames.push({
      seq: i,
      ts: startMs + i * 1000,
      activity: mode,
      steps,
      pressure: { left, right },
      impactG: round(Math.max(0.8, Math.min(8, impact)) + (rng() - 0.5) * 0.2, 2),
      contactMs: Math.round(Math.max(140, Math.min(900, contact))),
    });
  }
  const metrics = computeInsoleMetrics(frames);
  metrics.activityLabel = ACTIVITY_LABELS[mode];
  metrics.scenarioNote = SCENARIO_NOTES[mode];
  return { metrics, activity: mode, frameCount: frames.length };
}
