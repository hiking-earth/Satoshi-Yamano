"""足垫数据解算（insole.py）

职责：实现智能足垫 MVP 的特征帧协议（insole-feature-frame-v1）、指标解算
（步数、步频、平衡指数 BI、压力四区、触地时间、落地冲击、后程疲劳趋势）与确定性模拟数据。
说明：当前接收每秒汇总的特征帧；真实鞋垫的 BLE/原始波形/标定参数后续接入。
所有输出为运动辅助提示，不构成医疗器械或诊断结论。
"""
from __future__ import annotations

import random
from datetime import datetime, timezone
from typing import Any

INSOLE_PROTOCOL = "insole-feature-frame-v1"
INSOLE_DISCLAIMER = "智能足垫为运动辅助与安全提示硬件，不是医疗器械，不用于疾病的诊断、治疗、监护或预防；持续疼痛或明显异常请停止运动并咨询专业人员。"
# v0.8：运动类型扩展（滑雪/攀岩/骑行为非步态或低步频场景的示意模拟，不代表真实测量）
INSULE_ACTIVITIES = ("walk", "run", "ski", "climb", "ride")
ACTIVITY_LABELS = {"walk": "徒步", "run": "越野跑", "ski": "滑雪", "climb": "攀岩", "ride": "骑行"}
SCENARIO_NOTES = {
    "walk": "",
    "run": "",
    "ski": "滑雪为非步态低频大步幅场景的示意模拟，不代表真实测量。",
    "climb": "攀岩为极低步频静态受力场景的示意模拟，不代表真实测量。",
    "ride": "骑行为非步态场景的示意模拟（步频/触地不适用，仅作低值示意），不代表真实测量。",
}
# 各运动确定性模拟预设：walk/run 与旧版取值完全一致（同 seed 输出不回归）；新增三项为低频示意参数
ACTIVITY_PRESETS: dict[str, dict[str, Any]] = {
    "walk": {"base": {"cadence": 108.0, "contactMs": 272.0, "impactG": 2.4, "zones": [112.0, 55.0, 92.0, 30.0]},
             "leftBase": 1.03, "rightBase": 0.97, "rightFatigue": -0.05, "cadenceDrop": 0.08, "contactRise": 0.07,
             "impactRise": 0.06, "leftZoneFatigue": 0.06, "rightZoneFatigue": 0.03},
    "run": {"base": {"cadence": 168.0, "contactMs": 222.0, "impactG": 3.7, "zones": [88.0, 62.0, 128.0, 40.0]},
            "leftBase": 1.03, "rightBase": 0.97, "rightFatigue": -0.05, "cadenceDrop": 0.08, "contactRise": 0.07,
            "impactRise": 0.06, "leftZoneFatigue": 0.06, "rightZoneFatigue": 0.03},
    # 滑雪：低频大步幅、冲击峰值偏高、前后受力更明显、左右略不对称（示意）
    "ski": {"base": {"cadence": 76.0, "contactMs": 340.0, "impactG": 5.6, "zones": [122.0, 46.0, 116.0, 44.0]},
            "leftBase": 1.10, "rightBase": 0.90, "rightFatigue": -0.04, "cadenceDrop": 0.05, "contactRise": 0.05,
            "impactRise": 0.05, "leftZoneFatigue": 0.04, "rightZoneFatigue": 0.02},
    # 攀岩：极低步频近静态受力、前掌与趾区压力偏高、冲击低、左右不对称更明显（示意）
    "climb": {"base": {"cadence": 26.0, "contactMs": 620.0, "impactG": 1.4, "zones": [58.0, 86.0, 150.0, 112.0]},
              "leftBase": 1.13, "rightBase": 0.87, "rightFatigue": -0.02, "cadenceDrop": 0.03, "contactRise": 0.04,
              "impactRise": 0.02, "leftZoneFatigue": 0.02, "rightZoneFatigue": 0.02},
    # 骑行：非步态场景（步频/触地不适用，仅低值示意）、低冲击、坐姿受力、左右基本对称（示意）
    "ride": {"base": {"cadence": 18.0, "contactMs": 180.0, "impactG": 1.1, "zones": [108.0, 86.0, 46.0, 14.0]},
             "leftBase": 1.015, "rightBase": 0.985, "rightFatigue": -0.01, "cadenceDrop": 0.02, "contactRise": 0.02,
             "impactRise": 0.02, "leftZoneFatigue": 0.01, "rightZoneFatigue": 0.01},
}
ZONES = ["heel", "midfoot", "forefoot", "toes"]
ZONE_LABELS = {"heel": "足跟", "midfoot": "足弓", "forefoot": "前掌", "toes": "趾区"}
MAX_FRAMES = 7200


def _round(value: float, digits: int = 2) -> float:
    return round(float(value), digits)


def sanitize_frames(frames: Any) -> list[dict[str, Any]]:
    if not isinstance(frames, list) or not frames:
        raise ValueError("frames 必须是非空数组")
    if len(frames) > MAX_FRAMES:
        raise ValueError(f"frames 数量超过上限 {MAX_FRAMES}")
    clean: list[dict[str, Any]] = []
    for index, frame in enumerate(frames):
        if not isinstance(frame, dict):
            raise ValueError(f"第 {index + 1} 帧格式无效")
        pressure = frame.get("pressure") or {}
        left, right = pressure.get("left"), pressure.get("right")
        for arr in (left, right):
            if not (isinstance(arr, list) and len(arr) == 4 and all(isinstance(v, (int, float)) and 0 <= v <= 1000 for v in arr)):
                raise ValueError(f"第 {index + 1} 帧压力分区无效（需左右各 4 个非负数值）")
        steps = frame.get("steps", 0)
        steps = steps if isinstance(steps, (int, float)) and 0 <= steps <= 10 else 0
        impact = frame.get("impactG", 0)
        impact = impact if isinstance(impact, (int, float)) and 0 <= impact <= 30 else 0
        contact = frame.get("contactMs", 0)
        contact = contact if isinstance(contact, (int, float)) and 0 <= contact <= 2000 else 0
        clean.append({
            "seq": int(frame.get("seq", index)) if isinstance(frame.get("seq", index), (int, float)) else index,
            "ts": int(frame.get("ts", 0)) if isinstance(frame.get("ts", 0), (int, float)) else index * 1000,
            "activity": frame.get("activity") if frame.get("activity") in ("walk", "run", "ski", "climb", "ride", "rest") else "walk",
            "steps": steps,
            "pressure": {"left": [_round(v, 1) for v in left], "right": [_round(v, 1) for v in right]},
            "impactG": float(impact),
            "contactMs": float(contact),
        })
    return clean


def compute_insole_metrics(input_frames: Any) -> dict[str, Any]:
    """计算 BI=(L−R)/(L+R)、步频、四区压力均值、触地时间、峰值冲击与疲劳提示。"""
    frames = sanitize_frames(input_frames)
    steps_total = 0.0
    left_load = right_load = 0.0
    contact_sum = 0.0
    contact_count = 0
    peak_impact = 0.0
    zone_sum = {"left": [0.0] * 4, "right": [0.0] * 4}
    for frame in frames:
        steps_total += frame["steps"]
        for index in range(4):
            lv = frame["pressure"]["left"][index]
            rv = frame["pressure"]["right"][index]
            zone_sum["left"][index] += lv
            zone_sum["right"][index] += rv
            left_load += lv
            right_load += rv
        if frame["contactMs"] > 0:
            contact_sum += frame["contactMs"]
            contact_count += 1
        peak_impact = max(peak_impact, frame["impactG"])

    count = len(frames)
    total_load = left_load + right_load
    balance_index = _round((left_load - right_load) / total_load, 3) if total_load > 0 else 0.0
    left_share = _round((left_load / total_load) * 100, 1) if total_load > 0 else 50.0
    right_share = _round(100 - left_share, 1)
    avg_contact = _round(contact_sum / contact_count, 0) if contact_count else 0
    pressure_by_zone = [
        {"zone": zone, "label": ZONE_LABELS[zone], "leftAvg": _round(zone_sum["left"][i] / count, 1), "rightAvg": _round(zone_sum["right"][i] / count, 1)}
        for i, zone in enumerate(ZONES)
    ]

    third = max(1, count // 3)
    first = frames[:third]
    last = frames[-third:]
    first_cadence = (sum(f["steps"] for f in first) / len(first)) * 60
    last_cadence = (sum(f["steps"] for f in last) / len(last)) * 60
    cadence_change = _round(((last_cadence - first_cadence) / first_cadence) * 100, 1) if first_cadence > 0 else 0.0

    hints: list[str] = []
    if cadence_change <= -5:
        hints.append(f"后半程步频较前半程下降约 {abs(cadence_change)}%，可能有疲劳积累，建议在下一处补给点休整并补充水分与能量。")
    if abs(balance_index) >= 0.1:
        hints.append(f"左右负荷差异偏大（平衡指数 {balance_index}），建议检查鞋垫配对、鞋带松紧与鞋底磨损；若持续不适请咨询专业人员。")
    if peak_impact >= 5.5:
        hints.append(f"本次峰值冲击约 {_round(peak_impact, 1)} g 偏高，建议检查落地方式与鞋靴缓震状态，下坡注意控速。")
    if not hints:
        hints.append("本次步态与负荷指标相对平稳，建议结合主观感受继续观察趋势。")

    return {
        "protocol": INSOLE_PROTOCOL,
        "durationSec": count,
        "frames": count,
        "steps": steps_total,
        "avgCadence": _round((steps_total / count) * 60, 1),
        "balanceIndex": balance_index,
        "loadShare": {"left": left_share, "right": right_share},
        "pressureByZone": pressure_by_zone,
        "avgContactMs": avg_contact,
        "peakImpactG": _round(peak_impact, 2),
        "cadenceChangePct": cadence_change,
        "hints": hints,
        "confidence": "演示数据（特征帧）",
        "disclaimer": INSOLE_DISCLAIMER,
    }


def simulate_insole_session(duration_sec: int = 600, activity: str = "walk", seed: int = 20261220, fatigue: bool = True) -> dict[str, Any]:
    """生成确定性模拟特征帧（同一 seed 结果可复现）；用于演示与算法回归测试。"""
    seconds = min(1800, max(30, int(duration_sec or 600)))
    mode = activity if activity in ACTIVITY_PRESETS else "walk"
    rng = random.Random(int(seed or 20261220))
    preset = ACTIVITY_PRESETS[mode]
    base = preset["base"]
    frames: list[dict[str, Any]] = []
    step_acc = 0.0
    start_ms = 1766192400000
    for i in range(seconds):
        progress = i / seconds
        fatigue_factor = ((progress - 0.66) / 0.34) if (fatigue and progress > 0.66) else 0.0
        cadence = base["cadence"] * (1 - preset["cadenceDrop"] * fatigue_factor) + (rng.random() - 0.5) * 4
        contact = base["contactMs"] * (1 + preset["contactRise"] * fatigue_factor) + (rng.random() - 0.5) * 16
        impact = base["impactG"] * (1 + preset["impactRise"] * fatigue_factor) + (rng.random() - 0.5) * 0.35
        step_acc += cadence / 60
        steps = int(step_acc)
        step_acc -= steps
        left_scale = preset["leftBase"] + (rng.random() - 0.5) * 0.04
        right_scale = preset["rightBase"] + preset["rightFatigue"] * fatigue_factor + (rng.random() - 0.5) * 0.04
        left = [
            _round(base["zones"][j] * left_scale * (1 + (preset["leftZoneFatigue"] * fatigue_factor if j == 0 else 0)) + (rng.random() - 0.5) * 4, 1)
            for j in range(4)
        ]
        right = [
            _round(base["zones"][j] * right_scale * (1 + (preset["rightZoneFatigue"] * fatigue_factor if j == 0 else 0)) + (rng.random() - 0.5) * 4, 1)
            for j in range(4)
        ]
        frames.append({
            "seq": i,
            "ts": start_ms + i * 1000,
            "activity": mode,
            "steps": steps,
            "pressure": {"left": left, "right": right},
            "impactG": _round(max(0.8, min(8.0, impact)) + (rng.random() - 0.5) * 0.2, 2),
            "contactMs": round(max(140.0, min(900.0, contact))),
        })
    metrics = compute_insole_metrics(frames)
    # 模拟器每秒一帧。按实际步数聚合，末窗使用实际长度。
    if mode in ("walk", "run"):
        series = []
        for offset in range(0, seconds, 15):
            window = frames[offset:offset+15]
            series.append({"elapsedSec": offset + len(window),
                           "stepsPerMinute": round(60 * sum(f["steps"] for f in window) / len(window), 1)})
        metrics["cadenceSeries"] = series
    # v0.8：非步态/低步频场景附加示意说明，随会话指标持久化，前端在指标卡下方展示
    metrics["activityLabel"] = ACTIVITY_LABELS.get(mode, "徒步")
    metrics["scenarioNote"] = SCENARIO_NOTES.get(mode, "")
    return {"frames": frames, "metrics": metrics, "activity": mode}
