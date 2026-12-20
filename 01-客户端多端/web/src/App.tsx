/**
 * 应用根组件（App.tsx）
 * 职责：加载 /api/meta 获取统一版本号与平台边界声明，组合顶栏、五个功能视图
 * （规划 / 路线 / 装备 / 足垫 / 行程）与页脚免责声明。
 */
import { useEffect, useState } from 'react';
import { api } from './api';
import PlannerView from './views/PlannerView';
import RoutesView from './views/RoutesView';
import GearView from './views/GearView';
import InsoleView from './views/InsoleView';
import TripsView from './views/TripsView';
import type { Meta, Trip } from './types';

type TabKey = 'plan' | 'routes' | 'gear' | 'insole' | 'trips';
const TABS: { key: TabKey; label: string }[] = [
  { key: 'plan', label: '规划' },
  { key: 'routes', label: '路线库' },
  { key: 'gear', label: '装备账本' },
  { key: 'insole', label: '足垫数据' },
  { key: 'trips', label: '行程与报告' },
];

export default function App() {
  const [tab, setTab] = useState<TabKey>('plan');
  const [meta, setMeta] = useState<Meta | null>(null);
  const [tripRefresh, setTripRefresh] = useState(0);

  useEffect(() => {
    api<Meta>('/api/meta').then(setMeta).catch(() => setMeta(null));
  }, []);

  const onTripsChanged = (_trip: Trip) => {
    setTripRefresh((n) => n + 1);
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M3 19L9 8l4 6 2.5-3.5L21 19H3z" />
              <circle cx="17" cy="6" r="1.8" />
            </svg>
          </div>
          <div>
            <h1>山野智途</h1>
            <small>AI 驱动的户外路线规划与装备匹配平台 · 最小 MVP</small>
          </div>
        </div>
        <div className="topbar-right">
          <span className="version-pill">{meta?.version || 'v0.0.1'}</span>
          <span className="stage-pill">{meta?.stage === 'test' ? '测试版' : meta?.stage || '测试版'}</span>
        </div>
      </header>

      <nav className="nav-tabs" aria-label="功能导航">
        {TABS.map((item) => (
          <button type="button" key={item.key} className={`nav-tab ${tab === item.key ? 'active' : ''}`} onClick={() => setTab(item.key)}>
            {item.label}
          </button>
        ))}
      </nav>

      <main>
        {tab === 'plan' && <PlannerView onTripsChanged={onTripsChanged} />}
        {tab === 'routes' && <RoutesView />}
        {tab === 'gear' && <GearView />}
        {tab === 'insole' && <InsoleView />}
        {tab === 'trips' && <TripsView refreshKey={tripRefresh} />}
      </main>

      <footer className="footer">
        <div>
          <strong>边界声明：</strong>山野智途是出行规划与安全辅助工具，不是导航、专业向导或救援机构；智能足垫是运动辅助与安全提示硬件，不是医疗器械。
          路线开放状态、预约、天气与高风险信息请出发前向属地管理方、景区和气象部门复核；遇险请第一时间拨打当地救援电话并向同行者求助。
        </div>
        <div>
          版本号规则：主版本（正式版）.预发布版本.测试版本；当前为测试版 {meta?.version || 'v0.0.1'}。仓库：hiking-earth/Satoshi-Yamano（唯一 main 分支）。
        </div>
        {meta && <div className="tiny">{meta.boundaries[1]}</div>}
      </footer>
    </div>
  );
}
