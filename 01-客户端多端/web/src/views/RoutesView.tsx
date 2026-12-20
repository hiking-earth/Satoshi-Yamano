/**
 * 路线库视图（RoutesView.tsx）
 * 职责：浏览与筛选七类运动的种子路线库，查看单条路线的海拔剖面、轨迹示意、难点、补给/撤离线与数据来源，
 * 帮助用户理解规划引擎所依赖的路线数据及其不确定项。
 */
import { useEffect, useMemo, useState } from 'react';
import { api } from '../api';
import MiniMap from '../components/MiniMap';
import ElevationChart from '../components/ElevationChart';
import type { Route } from '../types';

const TYPES = ['全部', '徒步登山', '越野跑', '骑行', '滑雪', '自驾', '攀岩', '水上'];

export default function RoutesView() {
  const [routes, setRoutes] = useState<Route[]>([]);
  const [filter, setFilter] = useState('全部');
  const [selectedId, setSelectedId] = useState('');
  const [detail, setDetail] = useState<Route | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api<{ routes: Route[] }>('/api/routes')
      .then((res) => {
        setRoutes(res.routes);
        if (res.routes.length) setSelectedId(res.routes[0].id);
      })
      .catch((e: unknown) => setError(e instanceof Error ? e.message : '路线库加载失败'));
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    api<{ route: Route }>(`/api/routes/${selectedId}`)
      .then((res) => setDetail(res.route))
      .catch((e: unknown) => setError(e instanceof Error ? e.message : '路线详情加载失败'));
  }, [selectedId]);

  const filtered = useMemo(
    () => routes.filter((route) => filter === '全部' || route.type === filter),
    [routes, filter],
  );

  return (
    <div className="stack">
      <section className="hero">
        <h2>路线库 · 七类运动的示例档案</h2>
        <p>每条路线都带有难度、风险等级、最佳季节、补给与撤离线、来源与更新时间。示例数据用于 MVP 演示，真实出行前请以属地管理方与气象部门公告复核。</p>
        <div className="row" style={{ marginTop: 12 }}>
          {TYPES.map((type) => (
            <button type="button" key={type} className={`choice ${filter === type ? 'on' : ''}`} onClick={() => setFilter(type)}>{type}</button>
          ))}
        </div>
      </section>

      {error && <div className="notice notice-danger">{error}</div>}

      <div className="grid grid-2">
        <div className="stack">
          {filtered.map((route) => (
            <button type="button" key={route.id} className={`route-card ${selectedId === route.id ? 'selected' : ''}`} onClick={() => setSelectedId(route.id)}>
              <div className="row">
                <span className="chip chip-accent">{route.type}</span>
                <span className="chip">{route.region}</span>
                <span className={`chip ${route.riskLevel === '高' ? 'chip-danger' : route.riskLevel === '中' ? 'chip-warn' : ''}`}>风险 {route.riskLevel}</span>
              </div>
              <h3>{route.name}</h3>
              <p className="small muted">{route.summary}</p>
              <div className="row" style={{ marginTop: 8 }}>
                <span className="tiny muted">{route.distanceKm} km · 爬升 {route.ascentM} m · 约 {route.durationHours} h · {route.difficulty} · 最佳季节 {route.bestSeasons.join('/')}</span>
              </div>
            </button>
          ))}
          {!filtered.length && !error && <div className="empty-box">该类型暂无路线数据</div>}
        </div>

        <div>
          {detail ? (
            <section className="card" style={{ position: 'sticky', top: 12 }}>
              <div className="card-title">
                <span className="section-title" style={{ marginBottom: 0 }}>{detail.name}</span>
                <span className="chip chip-accent">{detail.type}</span>
              </div>
              <p className="small" style={{ color: '#d7e2d8' }}>{detail.summary}</p>
              <div className="grid grid-2" style={{ marginTop: 10 }}>
                <MiniMap track={detail.track} height={140} />
                <ElevationChart profile={detail.elevationProfile} height={140} />
              </div>
              <div className="grid grid-2" style={{ marginTop: 8 }}>
                <div className="metric"><div className="label">里程 / 爬升</div><div className="value" style={{ fontSize: 17 }}>{detail.distanceKm} km / {detail.ascentM} m</div></div>
                <div className="metric"><div className="label">预计耗时 / 负重</div><div className="value" style={{ fontSize: 17 }}>{detail.durationHours} h / {detail.packStyle}</div></div>
              </div>
              <dl className="kv" style={{ marginTop: 12 }}>
                <dt>难度 / 风险</dt><dd>{detail.difficulty} / {detail.riskLevel}</dd>
                <dt>准入核验</dt><dd>{detail.permit}</dd>
                <dt>信号覆盖</dt><dd>{detail.signal}</dd>
                <dt>补给点</dt><dd>{detail.supplies.join('；')}</dd>
                <dt>撤离线</dt><dd>{detail.exits.join('；')}</dd>
                <dt>最近救援</dt><dd>{detail.rescue.name} · {detail.rescue.phone}</dd>
              </dl>
              <div className="notice notice-warn" style={{ marginTop: 10 }}>
                <strong>风险点：</strong>{detail.riskPoints.join('；')}
              </div>
              <div className="notice" style={{ marginTop: 8 }}>
                <strong>装备需求提示：</strong>{detail.gearNeeds.join('、')}
              </div>
              <div className="notice notice-info" style={{ marginTop: 8 }}>
                <strong>数据来源：</strong>{detail.source.label}{detail.source.url ? `（${detail.source.url}）` : ''} · 核验日期 {detail.source.checkedAt} · 更新 {detail.updatedAt} · 置信度 {detail.confidence}
                {detail.uncertainty.length > 0 && <div className="tiny" style={{ marginTop: 4 }}>不确定项：{detail.uncertainty.join('；')}</div>}
              </div>
            </section>
          ) : (
            <div className="empty-box">请选择左侧路线查看详情</div>
          )}
        </div>
      </div>
    </div>
  );
}
