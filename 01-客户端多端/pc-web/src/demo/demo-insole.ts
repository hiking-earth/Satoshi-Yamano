/**
 * 演示足垫模拟（demo/demo-insole.ts）
 * 职责：移植 backend/app/services/insole.py 的确定性模拟与指标解算（仅 DEV 演示层使用）：
 * mulberry32 PRNG 替代 Python random（同 seed 结果完全一致）；walk/run 基线、疲劳因子（progress>0.66）、
 * 左右负荷 scale、四区压力、BI=(L−R)/(L+R)、后半程步频变化；hints 阈值照抄后端
 * （cadenceChangePct≤−5 / |BI|≥0.1 / peakImpactG≥5.5，ux-spec R3）。
 * 告警演示样本：seed=888888 → run 1800s + 疲劳加剧参数（步频降幅×2.2、右负荷恒定 −12%、冲击×1.6），
 * 保证三项阈值全部触发，用于演示危险色 + 三档预警。
 */
import type { InsoleMetrics, InsoleZone } from '@/types';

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
  activity: 'walk' | 'run';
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

/**
 * 对应 insole.simulate_insole_session：逐秒生成特征帧后解算。
 * 为什么用固定起始时间戳：保证同 seed 的帧序列与指标完全可复现（步骤 2 断言）。
 */
export function simulateInsoleSession(durationSec = 600, activity = 'walk', seed = 20261220): { metrics: InsoleMetrics; activity: 'walk' | 'run'; frameCount: number } {
  const alert = seed === ALERT_SEED;
  // 告警样本强制 run 1800s（三项阈值全部触发）
  const seconds = alert ? 1800 : Math.min(1800, Math.max(30, Math.trunc(durationSec || 600)));
  const mode: 'walk' | 'run' = alert || activity === 'run' ? 'run' : 'walk';
  const rng = mulberry32(Math.trunc(seed || 20261220));
  const base = mode === 'run'
    ? { cadence: 168, contactMs: 222, impactG: 3.7, zones: [88, 62, 128, 40] }
    : { cadence: 108, contactMs: 272, impactG: 2.4, zones: [112, 55, 92, 30] };
  // 告警加剧参数：步频降幅×2.2、右负荷恒定 −12%（叠加疲劳 −5%）、冲击×1.6
  const cadenceDrop = alert ? 0.08 * 2.2 : 0.08;
  const rightBias = alert ? 0.12 : 0;
  const impactMul = alert ? 1.6 : 1;

  const frames: DemoFrame[] = [];
  let stepAcc = 0;
  const startMs = 1766192400000;
  for (let i = 0; i < seconds; i++) {
    const progress = i / seconds;
    const fatigueFactor = progress > 0.66 ? (progress - 0.66) / 0.34 : 0;
    const cadence = base.cadence * (1 - cadenceDrop * fatigueFactor) + (rng() - 0.5) * 4;
    const contact = base.contactMs * (1 + 0.07 * fatigueFactor) + (rng() - 0.5) * 16;
    const impact = base.impactG * impactMul * (1 + 0.06 * fatigueFactor) + (rng() - 0.5) * 0.35;
    stepAcc += cadence / 60;
    const steps = Math.trunc(stepAcc);
    stepAcc -= steps;
    const leftScale = 1.03 + (rng() - 0.5) * 0.04;
    const rightScale = 0.97 - rightBias - 0.05 * fatigueFactor + (rng() - 0.5) * 0.04;
    const left = base.zones.map((z, j) => round(z * leftScale * (1 + (j === 0 ? 0.06 * fatigueFactor : 0)) + (rng() - 0.5) * 4, 1));
    const right = base.zones.map((z, j) => round(z * rightScale * (1 + (j === 0 ? 0.03 * fatigueFactor : 0)) + (rng() - 0.5) * 4, 1));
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
  return { metrics: computeInsoleMetrics(frames), activity: mode, frameCount: frames.length };
}