/**
 * 海拔剖面图组件（ElevationChart.tsx）
 * 职责：将路线的里程—海拔折线绘制为 SVG 面积图，直观展示爬升强度与最高点，
 * 帮助用户在行前判断体能消耗与下撤位置。
 */
import type { ElevationPoint } from '../types';

interface Props {
  profile: ElevationPoint[];
  height?: number;
}

export default function ElevationChart({ profile, height = 130 }: Props) {
  if (!profile || profile.length < 2) {
    return <div className="empty-box" style={{ height }}>暂无海拔剖面数据</div>;
  }
  const width = 320;
  const pad = 18;
  const maxKm = Math.max(...profile.map((p) => p.km), 0.1);
  const elevs = profile.map((p) => p.elev);
  const minElev = Math.min(...elevs);
  const maxElev = Math.max(...elevs);
  const span = maxElev - minElev || 100;
  const coords = profile.map((p) => {
    const x = pad + (p.km / maxKm) * (width - pad * 2);
    const y = height - pad - ((p.elev - minElev) / span) * (height - pad * 2);
    return [Number(x.toFixed(1)), Number(y.toFixed(1))] as const;
  });
  const line = coords.map(([x, y]) => `${x},${y}`).join(' ');
  const area = `${pad},${height - pad} ${line} ${width - pad},${height - pad}`;
  return (
    <div className="elevation-chart">
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="路线海拔剖面图">
        <defs>
          <linearGradient id="elevFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#b8f36b" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#b8f36b" stopOpacity="0.02" />
          </linearGradient>
        </defs>
        <line x1={pad} y1={height - pad} x2={width - pad} y2={height - pad} stroke="rgba(255,255,255,0.14)" />
        <polygon points={area} fill="url(#elevFill)" />
        <polyline points={line} fill="none" stroke="#b8f36b" strokeWidth="2.2" strokeLinejoin="round" />
        {coords.map(([x, y], i) => <circle key={i} cx={x} cy={y} r="2.2" fill="#b8f36b" />)}
        <text x={pad} y={12} fill="#a7b5aa" fontSize="9">最高 {Math.round(maxElev)} m</text>
        <text x={pad} y={height - 5} fill="#a7b5aa" fontSize="9">最低 {Math.round(minElev)} m</text>
        <text x={width - pad - 38} y={height - 5} fill="#a7b5aa" fontSize="9">{maxKm} km</text>
      </svg>
    </div>
  );
}
