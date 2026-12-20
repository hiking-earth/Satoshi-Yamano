/**
 * 行程与报告视图（TripsView.tsx）
 * 职责：管理由规划页保存的行程，支持补充实际里程/爬升/耗时与主观反馈，生成“计划 vs 实际”的出行复盘报告；
 * 报告仅作个人复盘参考，不构成安全承诺或医疗建议。
 */
import { useEffect, useState } from 'react';
import { api, del, patch } from '../api';
import type { Trip } from '../types';

interface EditState {
  actualDistanceKm: string;
  actualAscentM: string;
  actualDurationHours: string;
  comfort: string;
  issue: string;
}

export default function TripsView({ refreshKey }: { refreshKey: number }) {
  const [trips, setTrips] = useState<Trip[]>([]);
  const [current, setCurrent] = useState<Trip | null>(null);
  const [edit, setEdit] = useState<EditState>({ actualDistanceKm: '', actualAscentM: '', actualDurationHours: '', comfort: '4', issue: '' });
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  const load = async (keepId?: string) => {
    try {
      const result = await api<{ items: Trip[] }>('/api/trips');
      setTrips(result.items);
      const target = result.items.find((t) => t.id === keepId) || result.items[0] || null;
      selectTrip(target);
    } catch (e) {
      setError(e instanceof Error ? e.message : '行程加载失败');
    }
  };

  const selectTrip = (trip: Trip | null) => {
    setCurrent(trip);
    setMessage('');
    if (trip) {
      setEdit({
        actualDistanceKm: String(trip.actual?.distanceKm || trip.plan?.distanceKm || ''),
        actualAscentM: String(trip.actual?.ascentM || trip.plan?.ascentM || ''),
        actualDurationHours: String(trip.actual?.durationHours || trip.plan?.durationHours || ''),
        comfort: String(trip.feedback?.comfort || 4),
        issue: trip.feedback?.issue || '',
      });
    }
  };

  useEffect(() => { void load(); }, [refreshKey]);

  const save = async (status: 'planned' | 'completed') => {
    if (!current) return;
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const result = await patch<{ trip: Trip }>(`/api/trips/${current.id}`, {
        status,
        actual: {
          distanceKm: Number(edit.actualDistanceKm) || 0,
          ascentM: Number(edit.actualAscentM) || 0,
          durationHours: Number(edit.actualDurationHours) || 0,
        },
        feedback: { comfort: Number(edit.comfort) || 3, issue: edit.issue.trim() },
      });
      setMessage(status === 'completed' ? '已保存实际数据并生成复盘报告。' : '已保存行程。');
      await load(result.trip.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : '保存失败');
    } finally {
      setBusy(false);
    }
  };

  const remove = async (id: string) => {
    if (!window.confirm('确定删除这条行程记录吗？')) return;
    try {
      await del(`/api/trips/${id}`);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : '删除失败');
    }
  };

  return (
    <div className="stack">
      <section className="hero">
        <h2>行程与出行复盘</h2>
        <p>出发前在规划页“保存为行程”，回来后补充实际里程、爬升、耗时与足部/装备感受，系统自动对比计划与实际并给出下次改进建议。</p>
      </section>

      {error && <div className="notice notice-danger">{error}</div>}

      {!trips.length ? (
        <div className="empty-box">还没有保存的行程。请先到「规划」页生成方案并点击「保存为行程」。</div>
      ) : (
        <div className="grid grid-2">
          <div className="stack">
            {trips.map((trip) => (
              <button type="button" key={trip.id} className={`route-card ${current?.id === trip.id ? 'selected' : ''}`} onClick={() => selectTrip(trip)}>
                <div className="row">
                  <span className={`chip ${trip.status === 'completed' ? 'chip-accent' : 'chip-warn'}`}>{trip.status === 'completed' ? '已完成' : '计划中'}</span>
                  {trip.role && <span className="chip">{trip.role}</span>}
                  <span className="tiny muted">{trip.date || '日期待定'}</span>
                </div>
                <h3>{trip.title}</h3>
                <p className="tiny muted">计划：{trip.plan?.distanceKm} km · 爬升 {trip.plan?.ascentM} m · 约 {trip.plan?.durationHours} h · {trip.plan?.difficulty}</p>
              </button>
            ))}
          </div>

          <div>
            {current && (
              <section className="card">
                <div className="card-title">
                  <span className="section-title" style={{ marginBottom: 0 }}>{current.title}</span>
                  <button type="button" className="btn btn-danger btn-sm" onClick={() => remove(current.id)}>删除</button>
                </div>
                <dl className="kv">
                  <dt>路线</dt><dd>{current.routeName || '—'}</dd>
                  <dt>计划</dt><dd>{current.plan?.distanceKm} km / 爬升 {current.plan?.ascentM} m / 约 {current.plan?.durationHours} h / {current.plan?.difficulty}</dd>
                  <dt>出发日期</dt><dd>{current.date || '待定'}</dd>
                </dl>

                <div className="section-title" style={{ marginTop: 14 }}>补充实际数据</div>
                <div className="grid grid-3">
                  <div className="field"><label>实际里程（km）</label><input className="input" type="number" min="0" step="0.1" value={edit.actualDistanceKm} onChange={(e) => setEdit((p) => ({ ...p, actualDistanceKm: e.target.value }))} /></div>
                  <div className="field"><label>实际爬升（m）</label><input className="input" type="number" min="0" value={edit.actualAscentM} onChange={(e) => setEdit((p) => ({ ...p, actualAscentM: e.target.value }))} /></div>
                  <div className="field"><label>实际耗时（h）</label><input className="input" type="number" min="0" step="0.1" value={edit.actualDurationHours} onChange={(e) => setEdit((p) => ({ ...p, actualDurationHours: e.target.value }))} /></div>
                </div>
                <div className="grid grid-2" style={{ marginTop: 10 }}>
                  <div className="field">
                    <label>足部 / 装备舒适度（1–5）</label>
                    <select className="input" value={edit.comfort} onChange={(e) => setEdit((p) => ({ ...p, comfort: e.target.value }))}>
                      {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n} 分{n === 1 ? '（很不适）' : n === 2 ? '（不适）' : n === 3 ? '（一般）' : n === 4 ? '（良好）' : '（很好）'}</option>)}
                    </select>
                  </div>
                  <div className="field"><label>本次问题或备注</label><input className="input" value={edit.issue} onChange={(e) => setEdit((p) => ({ ...p, issue: e.target.value }))} placeholder="如：补给不足、鞋底打滑" maxLength={200} /></div>
                </div>
                <div className="row" style={{ marginTop: 12 }}>
                  <button type="button" className="btn" disabled={busy} onClick={() => save('completed')}>{busy ? '保存中…' : '完成行程并生成复盘'}</button>
                  <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => save('planned')}>仅保存计划</button>
                  {message && <span className="success-text">{message}</span>}
                </div>

                {current.report && (
                  <div className="notice notice-info" style={{ marginTop: 14 }}>
                    <strong>出行复盘报告</strong>
                    <ul className="list-plain" style={{ marginTop: 6 }}>
                      {current.report.lines.map((line) => <li key={line}>{line}</li>)}
                    </ul>
                    <div className="small" style={{ marginTop: 8, color: '#dcf7bd' }}>
                      <strong>下次改进建议：</strong>
                      <ul className="list-plain">{current.report.suggestions.map((s) => <li key={s}>{s}</li>)}</ul>
                    </div>
                    <p className="tiny muted" style={{ marginTop: 6 }}>{current.report.boundary}</p>
                  </div>
                )}
              </section>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
