/**
 * 装备账本视图（GearView.tsx）
 * 职责：管理个人装备档案（鞋靴、鞋垫、匹配袜等），自动计算次均成本、每公里成本，
 * 并依据累计里程/使用次数/洗涤次数给出“良好 / 关注 / 建议更换”的分级提示与依据。
 */
import { useEffect, useState } from 'react';
import { api, del, post } from '../api';
import type { GearRecord } from '../types';

const CATEGORIES = ['鞋靴', '鞋垫', '匹配袜', '背负', '服装', '照明', '导航', '急救', '露营', '其他'];
const EMPTY_FORM = {
  name: '', category: '鞋靴', brand: '', size: '', purchaseDate: '',
  purchasePrice: '', uses: '', distanceKm: '', washCount: '', notes: '',
};

export default function GearView() {
  const [items, setItems] = useState<GearRecord[]>([]);
  const [summary, setSummary] = useState({ count: 0, totalCost: 0, attention: 0 });
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  const load = async () => {
    try {
      const result = await api<{ items: GearRecord[]; summary: { count: number; totalCost: number; attention: number } }>('/api/gear');
      setItems(result.items);
      setSummary(result.summary);
    } catch (e) {
      setError(e instanceof Error ? e.message : '装备账本加载失败');
    }
  };

  useEffect(() => { void load(); }, []);

  const submit = async () => {
    setError('');
    setMessage('');
    if (!form.name.trim()) { setError('请填写装备名称'); return; }
    setBusy(true);
    try {
      await post('/api/gear', {
        ...form,
        purchasePrice: Number(form.purchasePrice) || 0,
        uses: Number(form.uses) || 0,
        distanceKm: Number(form.distanceKm) || 0,
        washCount: Number(form.washCount) || 0,
      });
      setForm(EMPTY_FORM);
      setMessage('已登记到装备账本。');
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : '保存失败');
    } finally {
      setBusy(false);
    }
  };

  const remove = async (id: string) => {
    if (!window.confirm('确定删除这条装备记录吗？删除后无法恢复。')) return;
    try {
      await del(`/api/gear/${id}`);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : '删除失败');
    }
  };

  const set = (key: keyof typeof EMPTY_FORM, value: string) => setForm((prev) => ({ ...prev, [key]: value }));

  return (
    <div className="stack">
      <section className="hero">
        <h2>装备账本 · 从“买什么”管到“用多久、何时换”</h2>
        <p>记录购入价格、使用次数、累计里程与洗涤次数，自动计算次均成本与每公里成本，并给出检查/更换提示；配合规划页的装备清单使用，避免重复购买与过度携带。</p>
      </section>

      <div className="grid grid-3">
        <div className="metric"><div className="label">已登记装备</div><div className="value">{summary.count}<span className="unit">件</span></div></div>
        <div className="metric"><div className="label">累计投入</div><div className="value">¥{summary.totalCost}<span className="unit">元</span></div></div>
        <div className="metric"><div className="label">需要关注 / 更换</div><div className="value" style={{ color: summary.attention ? 'var(--warn)' : 'var(--accent)' }}>{summary.attention}<span className="unit">件</span></div></div>
      </div>

      <section className="card">
        <div className="section-title">登记一件装备</div>
        <div className="grid grid-3">
          <div className="field"><label>名称 *</label><input className="input" value={form.name} onChange={(e) => set('name', e.target.value)} placeholder="如：某品牌徒步鞋" maxLength={80} /></div>
          <div className="field"><label>类别</label><select className="input" value={form.category} onChange={(e) => set('category', e.target.value)}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select></div>
          <div className="field"><label>品牌 / 型号</label><input className="input" value={form.brand} onChange={(e) => set('brand', e.target.value)} placeholder="可选" maxLength={60} /></div>
          <div className="field"><label>尺码</label><input className="input" value={form.size} onChange={(e) => set('size', e.target.value)} placeholder="如 42 / M" maxLength={30} /></div>
          <div className="field"><label>购入日期</label><input className="input" type="date" value={form.purchaseDate} onChange={(e) => set('purchaseDate', e.target.value)} /></div>
          <div className="field"><label>购入价格（元）</label><input className="input" type="number" min="0" value={form.purchasePrice} onChange={(e) => set('purchasePrice', e.target.value)} placeholder="0" /></div>
          <div className="field"><label>使用次数</label><input className="input" type="number" min="0" value={form.uses} onChange={(e) => set('uses', e.target.value)} placeholder="0" /></div>
          <div className="field"><label>累计里程（km，鞋靴类适用）</label><input className="input" type="number" min="0" value={form.distanceKm} onChange={(e) => set('distanceKm', e.target.value)} placeholder="0" /></div>
          <div className="field"><label>洗涤次数（匹配袜适用）</label><input className="input" type="number" min="0" value={form.washCount} onChange={(e) => set('washCount', e.target.value)} placeholder="0" /></div>
        </div>
        <div className="field" style={{ marginTop: 10 }}>
          <label>备注</label>
          <input className="input" value={form.notes} onChange={(e) => set('notes', e.target.value)} placeholder="如：用于周末轻装徒步，鞋底已轻微磨损" maxLength={300} />
        </div>
        <div className="row" style={{ marginTop: 12 }}>
          <button type="button" className="btn" disabled={busy} onClick={submit}>{busy ? '保存中…' : '登记装备'}</button>
          {error && <span className="error-text">{error}</span>}
          {message && <span className="success-text">{message}</span>}
        </div>
      </section>

      <section className="card">
        <div className="section-title">我的装备</div>
        {!items.length ? (
          <div className="empty-box">还没有装备记录。登记鞋靴、鞋垫或匹配袜后，这里会显示成本与更换提示。</div>
        ) : (
          <div className="grid grid-2">
            {items.map((item) => (
              <article key={item.id} className="metric" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                <div className="row">
                  <span className="chip chip-accent">{item.category}</span>
                  <strong style={{ fontSize: 15 }}>{item.name}</strong>
                  <span className={`chip ${item.health.level === '建议更换' ? 'chip-danger' : item.health.level === '关注' ? 'chip-warn' : 'chip-accent'}`}>{item.health.level}</span>
                  <span className="spacer" />
                  <button type="button" className="btn btn-danger btn-sm" onClick={() => remove(item.id)}>删除</button>
                </div>
                <div className="tiny muted">
                  {[item.brand, item.size ? `尺码 ${item.size}` : '', item.purchaseDate ? `购入 ${item.purchaseDate}` : ''].filter(Boolean).join(' · ') || '未填写品牌与尺码'}
                </div>
                <div className="grid grid-3">
                  <div><div className="label tiny muted">次均成本</div><strong>{item.metrics.costPerUse === null ? '—' : `¥${item.metrics.costPerUse}`}</strong></div>
                  <div><div className="label tiny muted">每公里成本</div><strong>{item.metrics.costPerKm === null ? '—' : `¥${item.metrics.costPerKm}`}</strong></div>
                  <div><div className="label tiny muted">使用 / 里程 / 洗涤</div><strong style={{ fontSize: 13 }}>{item.uses} 次 · {item.distanceKm} km · {item.washCount} 洗</strong></div>
                </div>
                <p className="small" style={{ color: '#d7e2d8' }}>{item.health.text}</p>
                {item.notes && <p className="tiny muted">备注：{item.notes}</p>}
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
