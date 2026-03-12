import { useState, useEffect } from 'react';
import axios from 'axios';

const API = 'http://127.0.0.1:8000';

// ── Fallback mock data ────────────────────────────────────────
const MOCK_STATS = {
  overview: { total_reports: 47, complete_reports: 27, incomplete_reports: 19, completion_rate_pct: 57.4 },
  severity_distribution: { Mild: 18, Moderate: 1, Severe: 28, Critical: 3 },
  top_5_drugs: [
    { drug: 'Amoxicillin', count: 26 },
    { drug: 'Ibuprofen',   count: 14 },
    { drug: 'Aspirin',     count: 4  },
    { drug: 'Metformin',   count: 2  },
    { drug: 'Warfarin',    count: 1  },
  ],
  followup_stats: { total_followups: 4, completed: 3, pending: 1, completion_rate_pct: 75.0 },
  signal_risk_distribution: { High: 2, Medium: 0, Low: 4 },
};

const MOCK_BY_DRUG = [
  { drug_name:'Amoxicillin', total_cases:26, complete_count:26, incomplete_count:0,  severe_count:24, mild_count:2,  moderate_count:0, critical_count:0 },
  { drug_name:'Ibuprofen',   total_cases:14, complete_count:0,  incomplete_count:14, severe_count:2,  mild_count:12, moderate_count:0, critical_count:0 },
  { drug_name:'Aspirin',     total_cases:4,  complete_count:0,  incomplete_count:4,  severe_count:0,  mild_count:4,  moderate_count:0, critical_count:0 },
  { drug_name:'Metformin',   total_cases:2,  complete_count:1,  incomplete_count:1,  severe_count:2,  mild_count:0,  moderate_count:0, critical_count:0 },
  { drug_name:'Warfarin',    total_cases:1,  complete_count:1,  incomplete_count:0,  severe_count:0,  mild_count:0,  moderate_count:1, critical_count:0 },
];

const MOCK_SIGNALS = [
  { drug:'Amoxicillin', reaction:'Severe Rash',     cases:26, risk_level:'High',   detected_at:'2026-03-11' },
  { drug:'Ibuprofen',   reaction:'Nausea',           cases:14, risk_level:'High',   detected_at:'2026-03-11' },
  { drug:'Aspirin',     reaction:'Headache',          cases:4,  risk_level:'Low',    detected_at:'2026-03-11' },
  { drug:'Metformin',   reaction:'Lactic Acidosis',  cases:2,  risk_level:'Low',    detected_at:'2026-03-11' },
];

const MOCK_INCOMPLETE = [
  { report_id:'r001', drug_name:'Ibuprofen', reaction:'Nausea',   severity:'Mild',   missing_fields:['dosage','treatment_duration','outcome'] },
  { report_id:'r002', drug_name:'Aspirin',   reaction:'Headache', severity:'Mild',   missing_fields:['dosage','outcome'] },
  { report_id:'r003', drug_name:'Metformin', reaction:'Fatigue',  severity:'Moderate', missing_fields:['treatment_duration'] },
];

// ── Helpers ───────────────────────────────────────────────────
const riskColor = (r) => ({ High:'#dc2626', Medium:'#ca8a04', Low:'#16a34a' }[r] || '#64748b');
const riskBadge = (r) => ({ High:'badge-severe', Medium:'badge-incomplete', Low:'badge-complete' }[r] || '');
const sevColor  = (s) => ({ Mild:'#16a34a', Moderate:'#ca8a04', Severe:'#dc2626', Critical:'#b91c1c' }[s] || '#64748b');

// ── CSS-only horizontal bar ───────────────────────────────────
function HBar({ label, value, max, color, sub }) {
  const pct = max ? Math.round((value / max) * 100) : 0;
  return (
    <div style={{ marginBottom: 14 }}>
      <div style={{ display:'flex', justifyContent:'space-between', marginBottom:5, fontSize:'0.83rem' }}>
        <span style={{ fontWeight:600, color:'#1e293b' }}>{label}</span>
        <span style={{ color:'#64748b' }}>{value} {sub && <span style={{ color:'#94a3b8', fontSize:'0.75rem' }}>({sub})</span>}</span>
      </div>
      <div className="progress">
        <div className="progress-bar" style={{ width:`${pct}%`, background: color }} />
      </div>
    </div>
  );
}

// ── Stacked bar for drug severity ─────────────────────────────
function StackedBar({ row, max }) {
  const segs = [
    { key:'mild_count',     color:'#16a34a', label:'Mild'     },
    { key:'moderate_count', color:'#ca8a04', label:'Moderate' },
    { key:'severe_count',   color:'#dc2626', label:'Severe'   },
    { key:'critical_count', color:'#b91c1c', label:'Critical' },
  ].filter(s => row[s.key] > 0);

  return (
    <div style={{ display:'flex', gap:2, height:20, borderRadius:4, overflow:'hidden', flex:1 }}>
      {segs.map(s => (
        <div
          key={s.key}
          title={`${s.label}: ${row[s.key]}`}
          style={{
            flex: row[s.key],
            background: s.color,
            minWidth: 4,
          }}
        />
      ))}
      {segs.length === 0 && <div style={{ flex:1, background:'#e2e8f0', borderRadius:4 }} />}
    </div>
  );
}

// ── KPI card ──────────────────────────────────────────────────
function KPI({ label, value, sub, icon, accent }) {
  return (
    <div className="stat-card">
      <div className="stat-card-top">
        <span className="stat-label">{label}</span>
        <div className="stat-icon" style={{ background: accent + '15', fontSize:'1.1rem' }}>{icon}</div>
      </div>
      <div className="stat-value" style={{ fontSize:'1.9rem', color: accent }}>{value}</div>
      <div className="stat-desc">{sub}</div>
    </div>
  );
}

// ── Main Component ────────────────────────────────────────────
export default function AdminAnalytics() {
  const [stats,      setStats]      = useState(MOCK_STATS);
  const [byDrug,     setByDrug]     = useState(MOCK_BY_DRUG);
  const [signals,    setSignals]    = useState(MOCK_SIGNALS);
  const [incomplete, setIncomplete] = useState(MOCK_INCOMPLETE);
  const [loading,    setLoading]    = useState(false);
  const [lastUpdated, setLastUpdated] = useState('');

  const fetchAll = async () => {
    const token = localStorage.getItem('token');
    if (!token) return;
    setLoading(true);
    try {
      const H = { headers: { Authorization: `Bearer ${token}` } };
      const [sRes, dRes, iRes, sigRes] = await Promise.allSettled([
        axios.get(`${API}/analyst/reports/statistics`, H),
        axios.get(`${API}/analyst/reports/by-drug`,    H),
        axios.get(`${API}/analyst/reports/incomplete`, H),
        axios.get(`${API}/signals/`,                   H),
      ]);
      if (sRes.status === 'fulfilled' && sRes.value.data)   setStats(sRes.value.data);
      if (dRes.status === 'fulfilled' && dRes.value.data?.reports_by_drug?.length)
        setByDrug(dRes.value.data.reports_by_drug);
      if (iRes.status === 'fulfilled' && iRes.value.data?.incomplete_reports?.length)
        setIncomplete(iRes.value.data.incomplete_reports);
      if (sigRes.status === 'fulfilled' && sigRes.value.data?.length)
        setSignals(sigRes.value.data);
      setLastUpdated(new Date().toLocaleTimeString());
    } catch { /* keep mock */ } finally { setLoading(false); }
  };

  useEffect(() => { fetchAll(); }, []);

  const ov  = stats.overview || {};
  const fus = stats.followup_stats || {};
  const sev = stats.severity_distribution || {};
  const top = stats.top_5_drugs || [];
  const sig = stats.signal_risk_distribution || {};
  const maxDrug = Math.max(...byDrug.map(d => d.total_cases), 1);

  const todayStr = new Date().toLocaleDateString('en-IN', { weekday:'long', year:'numeric', month:'long', day:'numeric' });

  return (
    <div className="page" style={{ maxWidth: 1100 }}>

      {/* ── Header ── */}
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'flex-start', marginBottom:24 }}>
        <div>
          <div className="page-title">PV Analytics Dashboard</div>
          <div className="page-sub">{todayStr}{lastUpdated && ` · Last updated: ${lastUpdated}`}</div>
        </div>
        <button
          className="btn btn-outline"
          onClick={fetchAll}
          disabled={loading}
          style={{ display:'flex', alignItems:'center', gap:6 }}
        >
          {loading ? '⟳  Refreshing…' : '⟳  Refresh Data'}
        </button>
      </div>

      {/* ── KPI row ── */}
      <div className="stats-row" style={{ gridTemplateColumns:'repeat(5,1fr)', marginBottom:24 }}>
        <KPI label="Total Reports"     value={ov.total_reports   || 0} sub="All time submissions"           icon="📋" accent="#1e40af" />
        <KPI label="Completion Rate"   value={`${ov.completion_rate_pct || 0}%`} sub={`${ov.complete_reports} complete`} icon="✓" accent="#16a34a" />
        <KPI label="Incomplete"        value={ov.incomplete_reports || 0} sub="Need follow-up"              icon="⚠" accent="#ca8a04" />
        <KPI label="Follow-Up Rate"    value={`${fus.completion_rate_pct || 0}%`} sub={`${fus.completed}/${fus.total_followups} closed`} icon="💬" accent="#7c3aed" />
        <KPI label="High-Risk Signals" value={sig.High || 0} sub="Safety signals detected"                 icon="🚨" accent="#dc2626" />
      </div>

      {/* ── Row 1: Drug breakdown + Severity distribution ── */}
      <div style={{ display:'grid', gridTemplateColumns:'3fr 2fr', gap:20, marginBottom:20 }}>

        {/* Drug breakdown table */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">📊 Reports by Drug</span>
            <span style={{ fontSize:'0.78rem', color:'#94a3b8' }}>Severity breakdown per drug</span>
          </div>
          <table className="table">
            <thead>
              <tr>
                <th>Drug Name</th>
                <th style={{ textAlign:'center' }}>Total</th>
                <th style={{ textAlign:'center' }}>Complete</th>
                <th style={{ textAlign:'center' }}>Incomplete</th>
                <th>Severity Mix</th>
              </tr>
            </thead>
            <tbody>
              {byDrug.filter(d => d.drug_name).map((d, i) => (
                <tr key={i}>
                  <td style={{ fontWeight:600, color:'#0f172a' }}>{d.drug_name}</td>
                  <td style={{ textAlign:'center', fontWeight:700 }}>{d.total_cases}</td>
                  <td style={{ textAlign:'center' }}>
                    <span className="badge badge-complete">{d.complete_count}</span>
                  </td>
                  <td style={{ textAlign:'center' }}>
                    {d.incomplete_count > 0
                      ? <span className="badge badge-incomplete">{d.incomplete_count}</span>
                      : <span style={{ color:'#94a3b8' }}>—</span>}
                  </td>
                  <td style={{ minWidth:130 }}>
                    <div style={{ display:'flex', alignItems:'center', gap:8 }}>
                      <StackedBar row={d} max={d.total_cases} />
                      <span style={{ fontSize:'0.72rem', color:'#94a3b8', whiteSpace:'nowrap' }}>
                        {d.total_cases}
                      </span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Severity + Report status */}
        <div style={{ display:'flex', flexDirection:'column', gap:20 }}>

          {/* Severity distribution */}
          <div className="card" style={{ flex:1 }}>
            <div className="card-header">
              <span className="card-title">🩺 Severity Distribution</span>
            </div>
            <div className="card-body">
              {['Mild','Moderate','Severe','Critical'].map(s => (
                <HBar
                  key={s}
                  label={s}
                  value={sev[s] || 0}
                  max={ov.total_reports || 1}
                  color={sevColor(s)}
                  sub={`${ov.total_reports ? Math.round(((sev[s]||0)/ov.total_reports)*100) : 0}%`}
                />
              ))}
            </div>
          </div>

          {/* Report status donut-style summary */}
          <div className="card">
            <div className="card-header">
              <span className="card-title">📁 Report Status</span>
            </div>
            <div className="card-body">
              <div style={{
                background: `conic-gradient(
                  #16a34a 0% ${ov.completion_rate_pct || 0}%,
                  #fef08a ${ov.completion_rate_pct || 0}% 100%
                )`,
                width: 100, height: 100,
                borderRadius: '50%',
                margin: '0 auto 16px',
                position: 'relative',
              }}>
                <div style={{
                  position:'absolute', inset:14,
                  background:'#fff', borderRadius:'50%',
                  display:'flex', alignItems:'center', justifyContent:'center',
                  fontSize:'1rem', fontWeight:800, color:'#1e293b'
                }}>
                  {ov.completion_rate_pct || 0}%
                </div>
              </div>
              <div style={{ display:'flex', justifyContent:'center', gap:20 }}>
                <div style={{ textAlign:'center' }}>
                  <div style={{ fontSize:'1.2rem', fontWeight:700, color:'#16a34a' }}>{ov.complete_reports || 0}</div>
                  <div style={{ fontSize:'0.75rem', color:'#64748b' }}>Complete</div>
                </div>
                <div style={{ width:1, background:'#e2e8f0' }} />
                <div style={{ textAlign:'center' }}>
                  <div style={{ fontSize:'1.2rem', fontWeight:700, color:'#ca8a04' }}>{ov.incomplete_reports || 0}</div>
                  <div style={{ fontSize:'0.75rem', color:'#64748b' }}>Incomplete</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ── Row 2: Top drugs bar chart + Follow-up stats ── */}
      <div style={{ display:'grid', gridTemplateColumns:'2fr 1fr', gap:20, marginBottom:20 }}>

        {/* Vertical bar chart */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">📈 Top 5 Reported Drugs</span>
            <span style={{ fontSize:'0.78rem', color:'#94a3b8' }}>Case volume comparison</span>
          </div>
          <div className="card-body">
            <div style={{ display:'flex', alignItems:'flex-end', gap:12, height:130 }}>
              {top.map((d, i) => {
                const maxCount = Math.max(...top.map(t => t.count), 1);
                const pct = (d.count / maxCount) * 100;
                const colors = ['#1e40af','#2563eb','#3b82f6','#60a5fa','#93c5fd'];
                return (
                  <div key={i} style={{ flex:1, display:'flex', flexDirection:'column', alignItems:'center', gap:6, height:'100%', justifyContent:'flex-end' }}>
                    <div style={{ fontWeight:700, fontSize:'0.85rem', color:'#1e293b' }}>{d.count}</div>
                    <div style={{
                      width:'100%',
                      height: `${pct}%`,
                      minHeight: 6,
                      background: colors[i],
                      borderRadius:'4px 4px 0 0',
                      transition:'height 0.6s ease',
                      cursor:'default',
                    }}
                      title={`${d.drug}: ${d.count} reports`}
                    />
                    <div style={{ fontSize:'0.72rem', color:'#64748b', textAlign:'center', lineHeight:1.2 }}>
                      {d.drug}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Follow-up panel */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">💬 Follow-Up Stats</span>
          </div>
          <div className="card-body">
            <div style={{ textAlign:'center', marginBottom:14 }}>
              <div style={{ fontSize:'2.2rem', fontWeight:800, color:'#7c3aed' }}>
                {fus.completion_rate_pct || 0}%
              </div>
              <div style={{ fontSize:'0.8rem', color:'#64748b' }}>Completion Rate</div>
            </div>
            <div className="progress" style={{ marginBottom:20 }}>
              <div className="progress-bar" style={{ width:`${fus.completion_rate_pct||0}%`, background:'#7c3aed' }} />
            </div>
            {[
              { label:'Total Follow-Ups', value: fus.total_followups || 0, color:'#1e293b' },
              { label:'Completed',        value: fus.completed       || 0, color:'#16a34a' },
              { label:'Pending',          value: fus.pending         || 0, color:'#ca8a04' },
            ].map(r => (
              <div key={r.label} style={{ display:'flex', justifyContent:'space-between', padding:'8px 0', borderBottom:'1px solid #f1f5f9', fontSize:'0.875rem' }}>
                <span style={{ color:'#64748b' }}>{r.label}</span>
                <span style={{ fontWeight:700, color: r.color }}>{r.value}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ── Row 3: Safety Signals table + Incomplete list ── */}
      <div style={{ display:'grid', gridTemplateColumns:'3fr 2fr', gap:20 }}>

        {/* Safety Signals */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">🚨 Safety Signals</span>
            <div style={{ display:'flex', gap:8 }}>
              {Object.entries(sig).map(([level, count]) => (
                <span key={level} className={`badge ${riskBadge(level)}`} style={{ fontSize:'0.7rem' }}>
                  {level}: {count}
                </span>
              ))}
            </div>
          </div>
          <table className="table">
            <thead>
              <tr>
                <th>Drug</th>
                <th>Reaction</th>
                <th style={{ textAlign:'center' }}>Cases</th>
                <th>Risk</th>
                <th>Detected</th>
              </tr>
            </thead>
            <tbody>
              {signals.slice(0,6).map((s, i) => (
                <tr key={i}>
                  <td style={{ fontWeight:600, color:'#0f172a' }}>{s.drug}</td>
                  <td>{s.reaction}</td>
                  <td style={{ textAlign:'center', fontWeight:700, color: riskColor(s.risk_level) }}>{s.cases}</td>
                  <td><span className={`badge ${riskBadge(s.risk_level)}`}>{s.risk_level}</span></td>
                  <td style={{ color:'#94a3b8', fontSize:'0.78rem' }}>
                    {(s.detected_at || '').toString().split('T')[0]}
                  </td>
                </tr>
              ))}
              {signals.length === 0 && (
                <tr><td colSpan={5} style={{ textAlign:'center', padding:24, color:'#94a3b8' }}>
                  No signals detected yet. Run signal detection to populate.
                </td></tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Incomplete reports */}
        <div className="card">
          <div className="card-header">
            <span className="card-title">⚠ Incomplete Reports</span>
            <span className="badge badge-incomplete">{incomplete.length}</span>
          </div>
          <div style={{ maxHeight: 320, overflowY:'auto' }}>
            {incomplete.slice(0,8).map((r, i) => (
              <div key={i} style={{
                padding:'12px 18px',
                borderBottom: '1px solid #f1f5f9',
                display:'flex', flexDirection:'column', gap:5,
              }}>
                <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center' }}>
                  <span style={{ fontWeight:600, fontSize:'0.875rem', color:'#0f172a' }}>{r.drug_name}</span>
                  <span className={`badge badge-${(r.severity||'').toLowerCase()}`} style={{ fontSize:'0.68rem' }}>
                    {r.severity}
                  </span>
                </div>
                <div style={{ fontSize:'0.8rem', color:'#64748b' }}>{r.reaction}</div>
                <div style={{ display:'flex', flexWrap:'wrap', gap:4 }}>
                  {(r.missing_fields || []).map(f => (
                    <span key={f} style={{
                      background:'#fef9c3', color:'#92400e',
                      borderRadius:4, padding:'1px 7px',
                      fontSize:'0.68rem', fontWeight:600
                    }}>
                      {f.replace(/_/g,' ')}
                    </span>
                  ))}
                </div>
              </div>
            ))}
            {incomplete.length === 0 && (
              <div style={{ padding:24, textAlign:'center', color:'#94a3b8', fontSize:'0.875rem' }}>
                ✓ All reports are complete
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  );
}
