/**
 * 足垫数据视图（InsoleView.tsx）
 * 职责：展示智能足垫 MVP 的演示数据链路：调用后端模拟特征帧（协议 insole-feature-frame-v1），
 * 呈现步数、步频、左右平衡指数、压力分区、触地时间、落地冲击与趋势提示；全程强调“非医疗器械”。
 */
import { useEffect, useMemo, useState } from 'react';
import { api, post } from '../api';
import type { InsoleSession } from '../types';

export default function InsoleView() {
  const [sessions, setSessions] = useState<InsoleSession[]>([]);
  const [current, setCurrent] = useState<InsoleSession | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const load = async () => {
    try {
      const result = await api<{ items: InsoleSession[] }>('/api/insole/sessions');
      setSessions(result.items);
      if (result.items.length) setCurrent((prev) => prev ?? result.items[0]);
    } catch (e) {
      setError(e instanceof Error ? e.message : '足垫记录加载失败');
    }
  };

  useEffect(() => { void load(); }, []);

  const simulate = async (activity: 'walk' | 'run', durationSec: number) => {
    setBusy(true);
    setError('');
    try {
      const result = await post<{ session: InsoleSession }>('/api/insole/simulate', { activity, durationSec });
      setCurrent(result.session);
      setSessions((prev) => [result.session, ...prev]);
    } catch (e) {
      setError(e instanceof Error ? e.message : '模拟失败');
    } finally {
      setBusy(false);
    }
  };

  const maxZone = useMemo(() => {
    if (!current) return 1;
    return Math.max(1, ...current.metrics.pressureByZone.flatMap((z) => [z.leftAvg, z.rightAvg]));
  }, [current]);

  const metrics = current?.metrics;

  return (
    <div className="stack">
      <section className="hero">
        <h2>智能足垫 · 足部感知数据页（MVP 演示）</h2>
        <p>
          按“鞋垫采集与缓存 — BLE 传输 — 手机/ Web 端解算”的分体式思路，当前版本先打通特征帧协议
          <code style={{ margin: '0 4px' }}>insole-feature-frame-v1</code> 与指标解算：步数、步频、左右平衡指数、压力分区、触地时间、落地冲击与疲劳趋势提示。
        </p>
        <div className="notice notice-warn" style={{ marginTop: 12 }}>
          边界声明：智能足垫是运动辅助与安全提示硬件，<strong>不是医疗器械</strong>，不用于疾病的诊断、治疗、监护或预防；当前数据为确定性模拟的特征帧，用于产品演示与算法回归，不代表真实硬件实测。
        </div>
        <div className="row" style={{ marginTop: 12 }}>
          <button type="button" className="btn" disabled={busy} onClick={() => simulate('walk', 600)}>{busy ? '解算中…' : '模拟一次 10 分钟徒步'}</button>
          <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => simulate('run', 900)}>模拟一次 15 分钟越野跑</button>
          <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => simulate('walk', 1200)}>模拟一次 20 分钟长距离徒步</button>
          {error && <span className="error-text">{error}</span>}
        </div>
      </section>

      {metrics && current ? (
        <>
          <section className="card">
            <div className="card-title">
              <span className="section-title" style={{ marginBottom: 0 }}>本次记录：{current.name}</span>
              <span className="chip chip-accent">{current.activity === 'run' ? '越野跑' : '徒步'} · 特征帧 {metrics.frames} 帧 · {metrics.durationSec} 秒</span>
            </div>
            <div className="grid grid-3">
              <div className="metric"><div className="label">步数</div><div className="value">{metrics.steps}<span className="unit">步</span></div></div>
              <div className="metric"><div className="label">平均步频</div><div className="value">{metrics.avgCadence}<span className="unit">步/分</span></div></div>
              <div className="metric"><div className="label">左右平衡指数 BI</div><div className="value" style={{ color: Math.abs(metrics.balanceIndex) >= 0.1 ? 'var(--warn)' : 'var(--accent)' }}>{metrics.balanceIndex}</div></div>
              <div className="metric"><div className="label">平均触地时间</div><div className="value">{metrics.avgContactMs}<span className="unit">ms</span></div></div>
              <div className="metric"><div className="label">峰值落地冲击</div><div className="value">{metrics.peakImpactG}<span className="unit">g</span></div></div>
              <div className="metric"><div className="label">后半程步频变化</div><div className="value" style={{ color: metrics.cadenceChangePct <= -5 ? 'var(--warn)' : 'var(--accent)' }}>{metrics.cadenceChangePct}<span className="unit">%</span></div></div>
            </div>

            <div className="grid grid-2" style={{ marginTop: 14 }}>
              <div>
                <div className="section-title">左右负荷占比</div>
                <div className="balance-bar">
                  <div className="balance-left" style={{ width: `${metrics.loadShare.left}%` }} />
                  <div className="balance-right" style={{ width: `${metrics.loadShare.right}%` }} />
                </div>
                <div className="row small">
                  <span style={{ color: 'var(--accent)' }}>左 {metrics.loadShare.left}%</span>
                  <span style={{ color: 'var(--info)' }}>右 {metrics.loadShare.right}%</span>
                  <span className="muted">BI = (L − R) / (L + R)，接近 0 表示左右相对均衡；报告只呈现趋势与区间提示，不设“正常值”结论。</span>
                </div>
              </div>
              <div>
                <div className="section-title">足底压力分区（相对值，单位 kPa 级演示值）</div>
                <div className="zone-bars">
                  {metrics.pressureByZone.map((zone) => (
                    <div className="zone-row" key={zone.zone}>
                      <span>{zone.label}</span>
                      <div className="zone-bars-pair">
                        <div className="zone-bar" title={`左 ${zone.leftAvg} / 右 ${zone.rightAvg}`}>
                          <div className="l" style={{ width: `${(zone.leftAvg / maxZone) * 100}%` }} />
                          <div className="r" style={{ width: `${(zone.rightAvg / maxZone) * 100}%` }} />
                        </div>
                        <span className="tiny muted">左 {zone.leftAvg} · 右 {zone.rightAvg}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="notice notice-info" style={{ marginTop: 14 }}>
              <strong>趋势提示（提示性措辞，不作诊断）：</strong>
              <ul className="list-plain">{metrics.hints.map((hint) => <li key={hint}>{hint}</li>)}</ul>
            </div>
            <p className="tiny muted" style={{ marginTop: 8 }}>置信度：{metrics.confidence} · 协议：{metrics.protocol} · {metrics.disclaimer}</p>
          </section>

          <section className="card">
            <div className="section-title">历史记录</div>
            <div className="table-like">
              {sessions.map((session) => (
                <button type="button" key={session.id} className={`day-row ${current.id === session.id ? 'target' : ''}`} onClick={() => setCurrent(session)} style={{ textAlign: 'left', cursor: 'pointer' }}>
                  <span>{new Date(session.createdAt).toLocaleDateString('zh-CN')}</span>
                  <span>{session.name} · 步数 {session.metrics.steps} · 步频 {session.metrics.avgCadence} · BI {session.metrics.balanceIndex}</span>
                  <span className="tiny muted">{session.source === 'simulated' ? '模拟' : '帧数据'}</span>
                </button>
              ))}
            </div>
          </section>
        </>
      ) : (
        <div className="empty-box">暂无足垫记录。点击上方按钮生成一次模拟记录，或在后续版本接入真实鞋垫 BLE 特征帧。</div>
      )}
    </div>
  );
}
