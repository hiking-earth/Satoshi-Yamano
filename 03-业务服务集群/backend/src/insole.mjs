/**
 * 足垫数据模块（insole.mjs）
 * 职责：实现智能足垫 MVP 的特征帧协议、指标解算（步数、步频、左右平衡指数、压力分区、
 * 触地时间、落地冲击、疲劳趋势提示）与确定性模拟数据生成。
 * 说明：当前版本接收“特征帧”（每秒汇总），真实鞋垫的固件/BLE/原始波形后续接入；
 * 所有输出均为运动辅助提示，不构成医疗器械或诊断结论。
 */
export const INSOLE_PROTOCOL = 'insole-feature-frame-v1';
export const INSOLE_DISCLAIMER = '智能足垫为运动辅助与安全提示硬件，不是医疗器械，不用于疾病的诊断、治疗、监护或预防；持续疼痛或明显异常请停止运动并咨询专业人员。';
export const ZONES = ['heel', 'midfoot', 'forefoot', 'toes'];
export const ZONE_LABELS = { heel: '足跟', midfoot: '足弓', forefoot: '前掌', toes: '趾区' };
export const MAX_FRAMES = 7200;

/** 简单确定性伪随机数（保证同一 seed 下模拟数据可复现）。 */
function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const round = (value, digits = 2) => Number(value.toFixed(digits));

/**
 * 解析并校验前端/设备提交的足垫特征帧。
 * 帧结构：{ seq, ts, activity, steps, pressure:{left:[4], right:[4]}, impactG, contactMs }
 */
export function sanitizeFrames(frames) {
  if (!Array.isArray(frames) || frames.length === 0) throw new Error('frames 必须是非空数组');
  if (frames.length > MAX_FRAMES) throw new Error(`frames 数量超过上限 ${MAX_FRAMES}`);
  const clean = frames.map((frame, index) => {
    if (!frame || typeof frame !== 'object') throw new Error(`第 ${index + 1} 帧格式无效`);
    const left = frame.pressure?.left;
    const right = frame.pressure?.right;
    const isZones = (arr) => Array.isArray(arr) && arr.length === 4 && arr.every((v) => Number.isFinite(v) && v >= 0 && v <= 1000);
    if (!isZones(left) || !isZones(right)) throw new Error(`第 ${index + 1} 帧压力分区无效（需左右各 4 个非负数值）`);
    return {
      seq: Number.isFinite(frame.seq) ? frame.seq : index,
      ts: Number.isFinite(frame.ts) ? frame.ts : Date.now() + index * 1000,
      activity: ['walk', 'run', 'rest'].includes(frame.activity) ? frame.activity : 'walk',
      steps: Number.isFinite(frame.steps) && frame.steps >= 0 && frame.steps <= 10 ? frame.steps : 0,
      pressure: { left: left.map((v) => round(v, 1)), right: right.map((v) => round(v, 1)) },
      impactG: Number.isFinite(frame.impactG) && frame.impactG >= 0 && frame.impactG <= 30 ? frame.impactG : 0,
      contactMs: Number.isFinite(frame.contactMs) && frame.contactMs >= 0 && frame.contactMs <= 2000 ? frame.contactMs : 0,
    };
  });
  return clean;
}

/**
 * 计算足垫指标：平衡指数 BI = (L − R) / (L + R)，并给出趋势提示。
 * @param {Array} inputFrames 特征帧数组（每秒一帧）
 */
export function computeInsoleMetrics(inputFrames) {
  const frames = sanitizeFrames(inputFrames);
  let totalSteps = 0;
  let leftLoad = 0;
  let rightLoad = 0;
  let contactSum = 0;
  let contactCount = 0;
  let peakImpactG = 0;
  const zoneSum = { left: [0, 0, 0, 0], right: [0, 0, 0, 0] };

  for (const frame of frames) {
    totalSteps += frame.steps;
    for (let i = 0; i < 4; i += 1) {
      zoneSum.left[i] += frame.pressure.left[i];
      zoneSum.right[i] += frame.pressure.right[i];
      leftLoad += frame.pressure.left[i];
      rightLoad += frame.pressure.right[i];
    }
    if (frame.contactMs > 0) { contactSum += frame.contactMs; contactCount += 1; }
    peakImpactG = Math.max(peakImpactG, frame.impactG);
  }

  const n = frames.length;
  const durationSec = n;
  const avgCadence = round((totalSteps / durationSec) * 60, 1);
  const totalLoad = leftLoad + rightLoad;
  const balanceIndex = totalLoad > 0 ? round((leftLoad - rightLoad) / totalLoad, 3) : 0;
  const leftShare = totalLoad > 0 ? round((leftLoad / totalLoad) * 100, 1) : 50;
  const rightShare = totalLoad > 0 ? round(100 - leftShare, 1) : 50;
  const avgContactMs = contactCount ? round(contactSum / contactCount, 0) : 0;

  const pressureByZone = ZONES.map((zone, index) => ({
    zone,
    label: ZONE_LABELS[zone],
    leftAvg: round(zoneSum.left[index] / n, 1),
    rightAvg: round(zoneSum.right[index] / n, 1),
  }));

  // 疲劳趋势：对比前 1/3 与后 1/3 的平均步频变化。
  const third = Math.max(1, Math.floor(n / 3));
  const avgSteps = (slice) => slice.reduce((sum, frame) => sum + frame.steps, 0) / slice.length;
  const firstCadence = sliceCadence(frames.slice(0, third), avgSteps);
  const lastCadence = sliceCadence(frames.slice(-third), avgSteps);
  const cadenceChangePct = firstCadence > 0 ? round(((lastCadence - firstCadence) / firstCadence) * 100, 1) : 0;

  const hints = [];
  if (cadenceChangePct <= -5) {
    hints.push(`后半程步频较前半程下降约 ${Math.abs(cadenceChangePct)}%，可能有疲劳积累，建议在下一处补给点休整并补充水分与能量。`);
  }
  if (Math.abs(balanceIndex) >= 0.1) {
    hints.push(`左右负荷差异偏大（平衡指数 ${balanceIndex}），建议检查鞋垫配对、鞋带松紧与鞋底磨损；若持续不适请咨询专业人员。`);
  }
  if (peakImpactG >= 5.5) {
    hints.push(`本次峰值冲击约 ${round(peakImpactG, 1)} g 偏高，建议检查落地方式与鞋靴缓震状态，下坡注意控速。`);
  }
  if (!hints.length) hints.push('本次步态与负荷指标相对平稳，建议结合主观感受继续观察趋势。');

  return {
    protocol: INSOLE_PROTOCOL,
    durationSec,
    frames: n,
    steps: totalSteps,
    avgCadence,
    balanceIndex,
    loadShare: { left: leftShare, right: rightShare },
    pressureByZone,
    avgContactMs,
    peakImpactG: round(peakImpactG, 2),
    cadenceChangePct,
    hints,
    confidence: '演示数据（特征帧）',
    disclaimer: INSOLE_DISCLAIMER,
  };
}

function sliceCadence(slice, avgSteps) {
  return round(avgSteps(slice) * 60, 1);
}

/**
 * 生成确定性的模拟足垫特征帧，用于 MVP 演示与回归测试。
 * @param {{durationSec?: number, activity?: 'walk'|'run', seed?: number, fatigue?: boolean}} options
 */
export function simulateInsoleSession({ durationSec = 600, activity = 'walk', seed = 20261220, fatigue = true } = {}) {
  const seconds = Math.min(1800, Math.max(30, Math.floor(Number(durationSec) || 600)));
  const mode = activity === 'run' ? 'run' : 'walk';
  const rand = mulberry32(Number(seed) || 20261220);
  const base = mode === 'run'
    ? { cadence: 168, contactMs: 222, impactG: 3.7, heel: 88, midfoot: 62, forefoot: 128, toes: 40 }
    : { cadence: 108, contactMs: 272, impactG: 2.4, heel: 112, midfoot: 55, forefoot: 92, toes: 30 };
  const zoneBase = [base.heel, base.midfoot, base.forefoot, base.toes];
  const frames = [];
  let stepAccumulator = 0;
  const startTs = Date.UTC(2026, 11, 20, 1, 0, 0);

  for (let i = 0; i < seconds; i += 1) {
    const progress = i / seconds;
    const fatigueFactor = fatigue && progress > 0.66 ? (progress - 0.66) / 0.34 : 0;
    const cadenceNow = base.cadence * (1 - 0.08 * fatigueFactor) + (rand() - 0.5) * 4;
    const contactNow = base.contactMs * (1 + 0.07 * fatigueFactor) + (rand() - 0.5) * 16;
    const impactNow = base.impactG * (1 + 0.06 * fatigueFactor) + (rand() - 0.5) * 0.35;
    stepAccumulator += cadenceNow / 60;
    const steps = Math.floor(stepAccumulator);
    stepAccumulator -= steps;

    // 左右脚基础不对称：左脚略高 3%，疲劳后右侧负荷略降，用于触发趋势提示。
    const leftScale = 1.03 + (rand() - 0.5) * 0.04;
    const rightScale = 0.97 - 0.05 * fatigueFactor + (rand() - 0.5) * 0.04;
    const left = zoneBase.map((v, idx) => round(v * leftScale * (1 + (idx === 0 ? 0.06 * fatigueFactor : 0)) + (rand() - 0.5) * 4, 1));
    const right = zoneBase.map((v, idx) => round(v * rightScale * (1 + (idx === 0 ? 0.03 * fatigueFactor : 0)) + (rand() - 0.5) * 4, 1));

    frames.push({
      seq: i,
      ts: startTs + i * 1000,
      activity: mode,
      steps,
      pressure: { left, right },
      impactG: round(impactMax(impactNow) + (rand() - 0.5) * 0.2, 2),
      contactMs: Math.round(contactMax(contactNow)),
    });
  }
  return { frames, metrics: computeInsoleMetrics(frames), activity: mode };
}

const impactMax = (v) => Math.max(0.8, Math.min(8, v));
const contactMax = (v) => Math.max(140, Math.min(900, v));
