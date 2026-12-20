/**
 * 规划工作台（PlannerView.tsx）
 * 职责：完成“追问式需求建模 → 三套可解释路线方案 → 装备清单/检查单/应急卡/天气窗口 → 保存为行程”的主流程；
 * 交互上支持自然语言识别与结构化字段互补，所有结论展示依据、不确定项与数据来源。
 */
import { useMemo, useState } from 'react';
import { post } from '../api';
import MiniMap from '../components/MiniMap';
import ElevationChart from '../components/ElevationChart';
import type { PlanResponse, Trip } from '../types';

const ACTIVITIES = ['不限', '徒步登山', '越野跑', '骑行', '滑雪', '自驾', '攀岩', '水上'];
const FITNESS = ['新手', '进阶', '挑战'];
const PARTIES = ['独行', '朋友', '家庭', '团队'];
const RISK_TOLERANCE = ['保守', '均衡', '进取'];
const OWNED_OPTIONS = [
  ['鞋靴', '鞋靴'], ['背包', '背包'], ['防雨', '防雨层'], ['照明', '头灯'], ['急救', '急救包'],
  ['导航', '离线地图'], ['保暖', '保暖层'], ['饮水', '水具'], ['露营', '露营装备'], ['骑行头盔', '骑行头盔'],
  ['雪具', '雪具'], ['雪镜', '雪镜'], ['绳索', '攀岩装备'], ['防晒', '防晒'], ['修车', '修车工具'],
  ['车载', '车载应急'], ['通信', '通信冗余'], ['水上', '水上浮具'],
] as const;

interface FormState {
  query: string;
  activity: string;
  hours: string;
  fitness: string;
  date: string;
  party: string;
  budget: string;
  riskTolerance: string;
  ownedGear: string[];
  emergencyContact: string;
}

const INITIAL: FormState = {
  query: '', activity: '不限', hours: '6', fitness: '进阶', date: '', party: '朋友',
  budget: '', riskTolerance: '均衡', ownedGear: [], emergencyContact: '',
};

const BREAKDOWN_LABELS: [keyof PlanResponse['options'][number]['breakdown'], string, number][] = [
  ['fitness', '体能', 25], ['time', '时间', 25], ['season', '季节', 15], ['risk', '风险', 20], ['support', '补给', 15],
];

export default function PlannerView({ onTripsChanged }: { onTripsChanged: (trip: Trip) => void }) {
  const [form, setForm] = useState<FormState>(INITIAL);
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [selected, setSelected] = useState(0);
  const [loading, setLoading] = useState(false);
  const [parsing, setParsing] = useState(false);
  const [error, setError] = useState('');
  const [hints, setHints] = useState<string[]>([]);
  const [checked, setChecked] = useState<Record<string, boolean>>({});
  const [saveMessage, setSaveMessage] = useState('');
  const [copied, setCopied] = useState(false);

  const set = <K extends keyof FormState>(key: K, value: FormState[K]) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  };
  const toggleOwned = (tag: string) => {
    setForm((prev) => ({
      ...prev,
      ownedGear: prev.ownedGear.includes(tag) ? prev.ownedGear.filter((x) => x !== tag) : [...prev.ownedGear, tag],
    }));
  };

  const parseQuery = async () => {
    if (!form.query.trim()) return;
    setParsing(true);
    setError('');
    try {
      const result = await post<{ brief: { activity: string; hours: number | null; fitness: string; party: string; date: string; budget: number | null }; hints: string[] }>(
        '/api/brief/parse', { text: form.query },
      );
      setForm((prev) => ({
        ...prev,
        activity: result.brief.activity || prev.activity,
        hours: result.brief.hours ? String(result.brief.hours) : prev.hours,
        fitness: result.brief.fitness || prev.fitness,
        party: result.brief.party || prev.party,
        date: result.brief.date || prev.date,
        budget: result.brief.budget ? String(result.brief.budget) : prev.budget,
      }));
      setHints(result.hints);
    } catch (e) {
      setError(e instanceof Error ? e.message : '自然语言识别失败');
    } finally {
      setParsing(false);
    }
  };

  const generate = async () => {
    setLoading(true);
    setError('');
    setSaveMessage('');
    try {
      const payload = {
        query: form.query,
        activity: form.activity,
        hours: form.hours ? Number(form.hours) : null,
        fitness: form.fitness,
        date: form.date,
        party: form.party,
        budget: form.budget ? Number(form.budget) : null,
        riskTolerance: form.riskTolerance,
        ownedGear: form.ownedGear,
        emergencyContact: form.emergencyContact,
      };
      const result = await post<PlanResponse>('/api/plan', payload);
      setPlan(result);
      setSelected(0);
      setChecked({});
      setCopied(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : '生成方案失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  const option = plan?.options[selected] ?? null;
  const checkedCount = useMemo(
    () => (option ? option.checklist.filter((item) => checked[`${selected}:${item.id}`]).length : 0),
    [option, checked, selected],
  );

  const applyFollowUp = (field: string, value: string) => {
    if (field === 'hours' || field === 'activity' || field === 'fitness' || field === 'party' || field === 'date') {
      set(field, value);
    }
  };

  const copyCard = async () => {
    if (!option) return;
    const card = option.emergencyCard;
    const content = [
      `【山野智途应急卡】${card.routeName}（${card.region}）`,
      `行程：${card.planSummary}`,
      `紧急联系人：${card.contact}`,
      `集合与返程：${card.meetingPoint}`,
      `最近救援：${card.nearestRescue.name} / ${card.nearestRescue.phone}`,
      `撤离线：${card.exits.join('；')}`,
      `提示：${card.boundary}`,
    ].join('\n');
    try {
      await navigator.clipboard.writeText(content);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setError('当前浏览器不支持一键复制，请手动选择文字复制。');
    }
  };

  const saveTrip = async () => {
    if (!plan || !option) return;
    setSaveMessage('');
    setError('');
    try {
      const result = await post<{ trip: Trip }>('/api/trips', {
        title: `${option.route.name}（${form.date || '日期待定'}）`,
        routeId: option.route.id,
        routeName: option.route.name,
        date: form.date || '',
        role: option.role,
        plan: {
          distanceKm: option.route.distanceKm,
          ascentM: option.route.ascentM,
          durationHours: option.route.durationHours,
          difficulty: option.route.difficulty,
        },
        gearUsed: [],
        status: 'planned',
      });
      onTripsChanged(result.trip);
      setSaveMessage('已保存到「行程与报告」，出发前可按检查单逐项核对，回来后补充实际数据生成复盘。');
    } catch (e) {
      setError(e instanceof Error ? e.message : '保存行程失败');
    }
  };

  return (
    <div className="stack">
      <section className="hero">
        <h2>把体能、时间、天气与同行者，变成可解释的路线与装备方案</h2>
        <p>
          先用一句话或几个条件告诉我们这次出行，系统会给出「稳妥 / 挑战 / 保底撤退」三套路线、对应装备缺口、
          出发检查单与应急卡，并标明每一条结论的依据与不确定项。
        </p>
        <div className="hero-chips">
          <span className="chip chip-accent">规则引擎可解释</span>
          <span className="chip">三套方案对比</span>
          <span className="chip">装备清单与缺口</span>
          <span className="chip">天气窗口降级提示</span>
          <span className="chip chip-warn">行前参考 · 非导航/非医疗</span>
        </div>
      </section>

      <section className="card">
        <div className="section-title">第一步 · 问清楚这次出行</div>
        <div className="field">
          <label htmlFor="query">用一句话描述（可选，自动识别条件）</label>
          <div className="row" style={{ alignItems: 'stretch' }}>
            <textarea
              id="query" className="input" style={{ flex: '1 1 320px' }}
              placeholder="例如：周末想去嵩山徒步，我是新手，和朋友一起，预算 500"
              value={form.query}
              onChange={(e) => set('query', e.target.value)}
            />
            <button type="button" className="btn btn-ghost" disabled={parsing || !form.query.trim()} onClick={parseQuery} style={{ alignSelf: 'flex-start' }}>
              {parsing ? '识别中…' : '识别条件'}
            </button>
          </div>
          {hints.length > 0 && <div className="row" style={{ marginTop: 6 }}>{hints.map((h) => <span key={h} className="chip chip-info">{h}</span>)}</div>}
        </div>

        <div className="grid grid-3" style={{ marginTop: 14 }}>
          <div className="field"><label>运动类型</label><select className="input" value={form.activity} onChange={(e) => set('activity', e.target.value)}>{ACTIVITIES.map((a) => <option key={a}>{a}</option>)}</select></div>
          <div className="field"><label>可支配时长（小时）</label><input className="input" type="number" min="1" max="72" step="0.5" value={form.hours} onChange={(e) => set('hours', e.target.value)} placeholder="如 6" /></div>
          <div className="field"><label>出发日期（用于季节与天气）</label><input className="input" type="date" value={form.date} onChange={(e) => set('date', e.target.value)} /></div>
        </div>

        <div className="grid grid-2" style={{ marginTop: 12 }}>
          <div className="field">
            <label>体能自评</label>
            <div className="choice-row">{FITNESS.map((f) => <button type="button" key={f} className={`choice ${form.fitness === f ? 'on' : ''}`} onClick={() => set('fitness', f)}>{f}</button>)}</div>
          </div>
          <div className="field">
            <label>同行情况</label>
            <div className="choice-row">{PARTIES.map((p) => <button type="button" key={p} className={`choice ${form.party === p ? 'on' : ''}`} onClick={() => set('party', p)}>{p}</button>)}</div>
          </div>
        </div>

        <div className="grid grid-3" style={{ marginTop: 12 }}>
          <div className="field">
            <label>风险偏好</label>
            <div className="choice-row">{RISK_TOLERANCE.map((r) => <button type="button" key={r} className={`choice ${form.riskTolerance === r ? 'on' : ''}`} onClick={() => set('riskTolerance', r)}>{r}</button>)}</div>
          </div>
          <div className="field"><label>装备预算（元，可选）</label><input className="input" type="number" min="0" value={form.budget} onChange={(e) => set('budget', e.target.value)} placeholder="用于评估缺口预算" /></div>
          <div className="field"><label>紧急联系人（可选，仅保存在应急卡）</label><input className="input" value={form.emergencyContact} onChange={(e) => set('emergencyContact', e.target.value)} placeholder="姓名与电话" maxLength={100} /></div>
        </div>

        <div className="field" style={{ marginTop: 12 }}>
          <label>已有装备（勾选后自动标记可复用项，减少重复购买）</label>
          <div className="choice-row">
            {OWNED_OPTIONS.map(([tag, label]) => (
              <button type="button" key={tag} className={`choice ${form.ownedGear.includes(tag) ? 'on' : ''}`} onClick={() => toggleOwned(tag)}>{label}</button>
            ))}
          </div>
        </div>

        <div className="row" style={{ marginTop: 16 }}>
          <button type="button" className="btn" disabled={loading} onClick={generate}>{loading ? '正在匹配路线与装备…' : '生成可解释方案'}</button>
          <button type="button" className="btn btn-ghost" onClick={() => { setForm(INITIAL); setPlan(null); setHints([]); setError(''); setSaveMessage(''); }}>重置</button>
          {error && <span className="error-text">{error}</span>}
        </div>
      </section>

      {plan && (
        <>
          <section className="card">
            <div className="card-title">
              <span className="section-title" style={{ marginBottom: 0 }}>{plan.summary.headline}</span>
              <span className="chip chip-accent">{plan.version} · AI 模式：{plan.ai.enabled ? 'LLM + 规则校验' : '规则引擎（可解释）'}</span>
            </div>
            <p style={{ fontSize: 14, color: '#d7e2d8' }}>{plan.summary.text}</p>
            {plan.ai.summary && <div className="notice notice-info" style={{ marginTop: 10 }}>AI 摘要（不替代规则校验）：{plan.ai.summary}</div>}
            {!plan.ai.enabled && plan.ai.note && <p className="tiny muted" style={{ marginTop: 6 }}>{plan.ai.note}</p>}
            <div className="row" style={{ marginTop: 12 }}>
              {plan.conditions.map((c) => <span key={c.key} className="chip">{c.label}：{c.value}</span>)}
            </div>
            {plan.preliminary && (
              <div className="notice notice-warn" style={{ marginTop: 12 }}>
                当前为初步方案：部分条件未填写，置信度会降低。补充以下信息可提升方案可信度：
                <div className="row" style={{ marginTop: 8 }}>
                  {plan.followUps.map((q) => (
                    <div key={q.field} style={{ width: '100%' }}>
                      <span className="small" style={{ color: '#ffe8ae' }}>{q.question}</span>
                      <div className="choice-row" style={{ marginTop: 4 }}>
                        {q.options.length > 0
                          ? q.options.map((opt) => <button type="button" key={opt} className="choice" onClick={() => applyFollowUp(q.field, opt)}>{opt}</button>)
                          : <span className="tiny muted">请在左上方表单中填写后重新生成</span>}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {plan.note && <div className="notice" style={{ marginTop: 10 }}>{plan.note}</div>}
          </section>

          <section>
            <div className="row" style={{ marginBottom: 10 }}>
              <h3 style={{ fontSize: 16 }}>第二步 · 对比 {plan.options.length} 套方案</h3>
              <span className="tiny muted">点击卡片切换下方详情；匹配分满分 100，由规则引擎逐项计算</span>
            </div>
            <div className="grid grid-3">
              {plan.options.map((item, index) => (
                <button type="button" key={`${item.roleKey}-${item.route.id}`} className={`option-card ${index === selected ? 'selected' : ''}`} onClick={() => setSelected(index)}>
                  <div className="option-top">
                    <span className={`option-role role-${item.roleKey}`}>{item.role}</span>
                    <span className="option-score">{item.score}<small>匹配分 / 100</small></span>
                  </div>
                  <div className="option-name">{item.route.name}</div>
                  <div className="option-meta">{item.route.region} · {item.route.type} · {item.route.difficulty} · 风险{item.route.riskLevel}</div>
                  <div className="row" style={{ marginBottom: 8 }}>
                    <span className="chip">{item.route.distanceKm} km</span>
                    <span className="chip">爬升 {item.route.ascentM} m</span>
                    <span className="chip">约 {item.route.durationHours} h</span>
                  </div>
                  {BREAKDOWN_LABELS.map(([key, label, max]) => (
                    <div className="bar-row" key={key}>
                      <span>{label}</span>
                      <div className="bar-track"><div className="bar-fill" style={{ width: `${Math.round((item.breakdown[key] / max) * 100)}%` }} /></div>
                      <span>{item.breakdown[key]}/{max}</span>
                    </div>
                  ))}
                  {item.cautions.length > 0 && (
                    <ul className="cautions">{item.cautions.slice(0, 2).map((c) => <li key={c}>{c}</li>)}</ul>
                  )}
                  <div className="row" style={{ marginTop: 8 }}>
                    <span className="tiny muted">来源：{item.source.label} · {item.updatedAt} · 置信度 {item.confidence}</span>
                  </div>
                </button>
              ))}
            </div>
          </section>

          {option && (
            <>
              <section className="card">
                <div className="card-title">
                  <span className="section-title" style={{ marginBottom: 0 }}>第三步 · 方案详情：{option.route.name}</span>
                  <span className={`chip ${option.roleKey === 'challenge' ? 'chip-warn' : option.roleKey === 'bailout' ? 'chip-info' : 'chip-accent'}`}>{option.role}</span>
                </div>
                <p style={{ fontSize: 14, color: '#d7e2d8' }}>{option.route.summary}</p>
                <div className="grid grid-2" style={{ marginTop: 12 }}>
                  <div>
                    <MiniMap track={option.route.track} />
                    <ElevationChart profile={option.route.elevationProfile} />
                  </div>
                  <div className="stack">
                    <div className="grid grid-2">
                      <div className="metric"><div className="label">里程</div><div className="value">{option.route.distanceKm}<span className="unit">km</span></div></div>
                      <div className="metric"><div className="label">累计爬升</div><div className="value">{option.route.ascentM}<span className="unit">m</span></div></div>
                      <div className="metric"><div className="label">预计耗时</div><div className="value">{option.route.durationHours}<span className="unit">h</span></div></div>
                      <div className="metric"><div className="label">最佳季节</div><div className="value" style={{ fontSize: 16 }}>{option.route.bestSeasons.join(' / ')}</div></div>
                    </div>
                    <div className="kv">
                      <dt>难度 / 风险</dt><dd>{option.route.difficulty} / {option.route.riskLevel}</dd>
                      <dt>负重方式</dt><dd>{option.route.packStyle}</dd>
                      <dt>信号覆盖</dt><dd>{option.route.signal}</dd>
                      <dt>准入核验</dt><dd>{option.route.permit}</dd>
                      <dt>补给点</dt><dd>{option.route.supplies.join('；')}</dd>
                      <dt>撤离线</dt><dd>{option.route.exits.join('；')}</dd>
                    </div>
                    <div className="notice notice-warn">
                      <strong>风险点：</strong>{option.route.riskPoints.join('；')}
                    </div>
                  </div>
                </div>
                <div className="grid grid-2" style={{ marginTop: 14 }}>
                  <div>
                    <div className="section-title">为什么推荐它</div>
                    <ul className="reasons">{option.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
                  </div>
                  <div>
                    <div className="section-title">需要注意与不确定项</div>
                    <ul className="cautions">
                      {option.cautions.map((c) => <li key={c}>{c}</li>)}
                      {option.uncertainties.map((u) => <li key={u}>不确定：{u}</li>)}
                    </ul>
                    <p className="tiny muted" style={{ marginTop: 6 }}>
                      数据来源：{option.source.label}{option.source.url ? `（${option.source.url}）` : ''} · 核验日期 {option.source.checkedAt} · 更新 {option.updatedAt} · 置信度 {option.confidence}
                    </p>
                  </div>
                </div>
              </section>

              <div className="grid grid-2">
                <section className="card">
                  <div className="section-title">天气窗口与阈值提示</div>
                  {!plan.weather ? (
                    <div className="empty-box">暂无天气数据</div>
                  ) : !plan.weather.available ? (
                    <div className="notice notice-warn">
                      天气暂不可用（{plan.weather.reason}）：{plan.weather.uncertainty}
                      <div className="tiny" style={{ marginTop: 6 }}>来源：{plan.weather.source} · 获取时间 {plan.weather.fetchedAt}</div>
                    </div>
                  ) : (
                    <>
                      <p className="small muted" style={{ marginBottom: 8 }}>
                        目的地：{plan.weather.targetRouteName} · 来源 {plan.weather.source} · 获取时间 {plan.weather.fetchedAt}
                      </p>
                      {plan.weather.target && (
                        <div className="table-like" style={{ marginBottom: 8 }}>
                          <div className="day-row target">
                            <strong>{plan.weather.target.date}</strong>
                            <span>{plan.weather.target.weather} · {plan.weather.target.tempMinC}~{plan.weather.target.tempMaxC}℃ · 降水 {plan.weather.target.precipitationMm}mm · 风 {plan.weather.target.windMaxKmh}km/h</span>
                            <span className="tiny muted">出发日</span>
                          </div>
                        </div>
                      )}
                      <div className="table-like">
                        {(plan.weather.window || []).map((day) => (
                          <div key={day.date} className={`day-row ${plan.weather?.targetDate === day.date ? 'target' : ''}`}>
                            <span>{day.date}</span>
                            <span>{day.weather} · {day.tempMinC}~{day.tempMaxC}℃ · 降水 {day.precipitationMm}mm · 风 {day.windMaxKmh}km/h</span>
                            <span className="tiny" style={{ color: day.risks.length ? 'var(--warn)' : 'var(--muted)' }}>{day.risks.length ? `${day.risks.length} 项风险` : '平稳'}</span>
                          </div>
                        ))}
                      </div>
                      {(plan.weather.warnings || []).length > 0 && (
                        <div className="notice notice-warn" style={{ marginTop: 10 }}>
                          {plan.weather.warnings?.map((w) => <div key={w}>· {w}</div>)}
                        </div>
                      )}
                      <p className="tiny muted" style={{ marginTop: 8 }}>{plan.weather.note}</p>
                    </>
                  )}
                </section>

                <section className="card">
                  <div className="section-title">行前边界与数据声明</div>
                  <ul className="list-plain">{plan.boundaries.map((b) => <li key={b}>{b}</li>)}</ul>
                  <p className="tiny muted" style={{ marginTop: 8 }}>方案生成时间：{new Date(plan.generatedAt).toLocaleString('zh-CN')}</p>
                </section>
              </div>

              <section className="card">
                <div className="card-title">
                  <span className="section-title" style={{ marginBottom: 0 }}>装备清单与缺口</span>
                  <div className="row">
                    <span className="chip">共 {option.gear.summary.total} 项</span>
                    <span className="chip chip-accent">已有 {option.gear.summary.owned} 项</span>
                    <span className={`chip ${option.gear.summary.missingRequired > 0 ? 'chip-warn' : 'chip-accent'}`}>必备缺口 {option.gear.summary.missingRequired} 项</span>
                    <span className="chip">缺口预估 {option.gear.summary.estimatedCost.low}–{option.gear.summary.estimatedCost.high} 元</span>
                  </div>
                </div>
                {(['必备', '建议', '可选'] as const).map((level) => {
                  const items = option.gear.items.filter((item) => item.necessity === level);
                  if (!items.length) return null;
                  return (
                    <div key={level} style={{ marginTop: 10 }}>
                      <div className="row" style={{ marginBottom: 4 }}>
                        <span className={`chip ${level === '必备' ? 'chip-warn' : level === '建议' ? 'chip-info' : ''}`}>{level}</span>
                        <span className="tiny muted">{items.length} 项</span>
                      </div>
                      {items.map((item) => (
                        <div className="gear-row" key={item.id}>
                          <div className={`gear-check ${item.owned ? 'owned' : ''}`}>{item.owned ? '✓' : ''}</div>
                          <div style={{ flex: 1 }}>
                            <div className="row" style={{ gap: 8 }}>
                              <span className="gear-name">{item.name}</span>
                              <span className="tiny muted">{item.category}</span>
                              {item.owned ? <span className="chip chip-accent tiny">已有</span> : <span className="chip chip-warn tiny">缺口 · 优先级 {item.priority}</span>}
                              {item.canRent && <span className="chip chip-info tiny">可租赁/借用</span>}
                              <span className="tiny muted">参考价 {item.priceRange[0]}–{item.priceRange[1]} 元</span>
                            </div>
                            <div className="gear-why">{item.why}</div>
                            <div className="gear-alt">替代方案：{item.alt}</div>
                          </div>
                        </div>
                      ))}
                    </div>
                  );
                })}
                <ul className="list-plain" style={{ marginTop: 10 }}>{option.gear.notes.map((n) => <li key={n}>{n}</li>)}</ul>
              </section>

              <div className="grid grid-2">
                <section className="card">
                  <div className="card-title">
                    <span className="section-title" style={{ marginBottom: 0 }}>出发前检查单</span>
                    <span className="chip">{checkedCount}/{option.checklist.length} 已完成</span>
                  </div>
                  <div className="check-list">
                    {option.checklist.map((item) => {
                      const key = `${selected}:${item.id}`;
                      const done = Boolean(checked[key]);
                      return (
                        <label key={item.id} className={`check-item ${done ? 'done' : ''}`}>
                          <input type="checkbox" checked={done} onChange={() => setChecked((prev) => ({ ...prev, [key]: !prev[key] }))} style={{ display: 'none' }} />
                          <span className="check-box">{done ? '✓' : ''}</span>
                          <span>
                            <span style={{ fontSize: 13, fontWeight: 600 }}>{item.label}</span>
                            <span className="gear-why" style={{ display: 'block' }}>{item.detail}</span>
                          </span>
                        </label>
                      );
                    })}
                  </div>
                </section>

                <section className="card">
                  <div className="card-title">
                    <span className="section-title" style={{ marginBottom: 0 }}>应急卡片</span>
                    <button type="button" className="btn btn-ghost btn-sm" onClick={copyCard}>{copied ? '已复制' : '复制应急卡'}</button>
                  </div>
                  <div className="emergency-card">
                    <h4>当次出行应急卡（请截图或写进纸质卡）</h4>
                    <dl className="kv">
                      <dt>路线</dt><dd>{option.emergencyCard.routeName}（{option.emergencyCard.region}）</dd>
                      <dt>行程概要</dt><dd>{option.emergencyCard.planSummary}</dd>
                      <dt>紧急联系人</dt><dd>{option.emergencyCard.contact}</dd>
                      <dt>集合与返程</dt><dd>{option.emergencyCard.meetingPoint}</dd>
                      <dt>最近救援</dt><dd>{option.emergencyCard.nearestRescue.name} · {option.emergencyCard.nearestRescue.phone}</dd>
                      <dt>撤离线</dt><dd>{option.emergencyCard.exits.join('；')}</dd>
                    </dl>
                    <p className="tiny" style={{ marginTop: 10, color: '#ffe8ae' }}>{option.emergencyCard.boundary}</p>
                  </div>
                  <div className="row" style={{ marginTop: 12 }}>
                    <button type="button" className="btn" onClick={saveTrip}>保存为行程</button>
                    {saveMessage && <span className="success-text">{saveMessage}</span>}
                  </div>
                </section>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
