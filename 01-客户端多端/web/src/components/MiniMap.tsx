/**
 * 路线轨迹示意组件（MiniMap.tsx）
 * 职责：把路线坐标点归一化为 SVG 折线，展示起终点与走向示意；
 * 明确标注“非导航”，不加载外部地图瓦片，保证离线可渲染与隐私合规。
 */
import type { GeoPoint } from '../types';

interface Props {
  track: GeoPoint[];
  height?: number;
}

export default function MiniMap({ track, height = 150 }: Props) {
  if (!track || track.length < 2) {
    return <div className="empty-box" style={{ height }}>暂无可展示的轨迹示意</div>;
  }
  const lats = track.map((p) => p.lat);
  const lons = track.map((p) => p.lon);
  const minLat = Math.min(...lats);
  const maxLat = Math.max(...lats);
  const minLon = Math.min(...lons);
  const maxLon = Math.max(...lons);
  const spanLat = maxLat - minLat || 0.01;
  const spanLon = maxLon - minLon || 0.01;
  const pad = 14;
  const width = 320;
  const innerH = height;
  const points = track.map((p) => {
    const x = pad + ((p.lon - minLon) / spanLon) * (width - pad * 2);
    const y = innerH - pad - ((p.lat - minLat) / spanLat) * (innerH - pad * 2);
    return [Number(x.toFixed(1)), Number(y.toFixed(1))] as const;
  });
  const line = points.map(([x, y]) => `${x},${y}`).join(' ');
  const first = points[0];
  const last = points[points.length - 1];
  return (
    <div className="minimap">
      <svg viewBox={`0 0 ${width} ${innerH}`} role="img" aria-label="路线轨迹走向示意（非导航）">
        <defs>
          <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
            <path d="M32 0H0V32" fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="1" />
          </pattern>
        </defs>
        <rect width={width} height={innerH} rx="12" fill="#07110f" />
        <rect width={width} height={innerH} rx="12" fill="url(#grid)" />
        <polyline points={line} fill="none" stroke="#b8f36b" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" opacity="0.9" />
        <circle cx={first[0]} cy={first[1]} r="4.5" fill="#b8f36b" stroke="#061006" strokeWidth="1.5" />
        <circle cx={last[0]} cy={last[1]} r="4.5" fill="#ffd166" stroke="#221500" strokeWidth="1.5" />
        <text x={first[0] + 8} y={first[1] + 4} fill="#d7e2d8" fontSize="10">起点</text>
        <text x={last[0] - 32} y={last[1] - 8} fill="#ffe8ae" fontSize="10">终点</text>
      </svg>
      <span className="map-caption">轨迹走向示意 · 非导航轨迹</span>
    </div>
  );
}
