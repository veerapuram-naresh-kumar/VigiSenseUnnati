import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api';

export default function Dashboard() {
  const navigate = useNavigate();
  const [reports, setReports] = useState([]);
  const [followups, setFollowups] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchDashboardData = async () => {
    try {
      const [repRes, folRes] = await Promise.all([
        api.get('/report/my'),
        api.get('/followups/my'),
      ]);
      if (repRes.data)  setReports(repRes.data);
      if (folRes.data)  setFollowups(folRes.data);
    } catch (err) {
      // 401 is handled by the api interceptor (auto-redirect to /login)
      console.error('Failed to load dashboard data', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchDashboardData(); }, []);

  const total      = reports.length;
  const complete   = reports.filter(r => r.status === 'complete').length;
  const incomplete = reports.filter(r => r.status === 'incomplete').length;
  const critical   = reports.filter(r => r.severity === 'Critical').length;

  // Build a quick lookup: report_id -> followup
  const followupByReport = {};
  followups.forEach(f => { followupByReport[f.report_id] = f; });

  return (
    <div className="page">

      {/* ── Header ── */}
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'flex-start', marginBottom:24 }}>
        <div>
          <div className="page-title">Doctor Dashboard</div>
          <div className="page-sub">Welcome back — here is your ADR summary.</div>
        </div>
        <button className="btn btn-primary" onClick={() => navigate('/report')}>
          + Submit New Report
        </button>
      </div>

      {loading ? (
        <div style={{ textAlign:'center', padding:'40px', color:'#64748b' }}>Loading dashboard data...</div>
      ) : (
        <>
          {/* ── Reminder Banner (only when there are pending follow-ups) ── */}
          {followups.length > 0 && (
            <div style={{
              background: 'linear-gradient(135deg, #fef3c7 0%, #fde68a 100%)',
              border: '1.5px solid #f59e0b',
              borderRadius: 12,
              padding: '16px 22px',
              marginBottom: 24,
              display: 'flex',
              alignItems: 'center',
              gap: 14,
            }}>
              <div style={{ fontSize: '1.5rem' }}>⚠️</div>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 700, color: '#92400e', fontSize: '0.95rem' }}>
                  Action Required: {followups.length} Incomplete Report{followups.length > 1 ? 's' : ''} Need Your Attention
                </div>
                <div style={{ color: '#b45309', fontSize: '0.82rem', marginTop: 3 }}>
                  Some of your patient reports are missing details (dosage, treatment duration, outcome).
                  Please fill in the missing information so these reports can be completed.
                </div>
              </div>
              <button
                className="btn btn-primary btn-sm"
                style={{ background: '#d97706', borderColor: '#d97706', whiteSpace: 'nowrap' }}
                onClick={() => navigate(`/followup/${followups[0].report_id}`)}
              >
                Fill Details Now →
              </button>
            </div>
          )}

          {/* ── Stat Cards ── */}
          <div className="stats-row">
            <div className="stat-card">
              <div className="stat-card-top">
                <span className="stat-label">Total Reports</span>
                <div className="stat-icon blue">📋</div>
              </div>
              <div className="stat-value">{total}</div>
              <div className="stat-desc">All ADR reports submitted</div>
            </div>

            <div className="stat-card">
              <div className="stat-card-top">
                <span className="stat-label">Completed</span>
                <div className="stat-icon green">✓</div>
              </div>
              <div className="stat-value">{complete}</div>
              <div className="stat-desc">Reports fully filled</div>
            </div>

            <div className="stat-card" style={{ cursor: incomplete > 0 ? 'pointer' : 'default' }}
              onClick={() => incomplete > 0 && navigate(`/followup/${followups[0]?.report_id}`)}>
              <div className="stat-card-top">
                <span className="stat-label">Incomplete</span>
                <div className="stat-icon amber">⚠</div>
              </div>
              <div className="stat-value" style={{ color: incomplete > 0 ? '#d97706' : undefined }}>{incomplete}</div>
              <div className="stat-desc">
                {incomplete > 0 ? <span style={{ color:'#d97706', fontWeight:600 }}>Click to fill missing details</span> : 'Need follow-up answers'}
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-card-top">
                <span className="stat-label">Critical Cases</span>
                <div className="stat-icon red">🚨</div>
              </div>
              <div className="stat-value">{critical}</div>
              <div className="stat-desc">Requires immediate review</div>
            </div>
          </div>

          {/* ── Two Column ── */}
          <div className="two-col">

            {/* Reports Table */}
            <div className="card">
              <div className="card-header">
                <span className="card-title">My ADR Reports</span>
                <button className="btn btn-outline btn-sm" onClick={() => navigate('/report')}>
                  + Add Report
                </button>
              </div>
              <table className="table">
                <thead>
                  <tr>
                    <th>Drug Name</th>
                    <th>Reaction</th>
                    <th>Severity</th>
                    <th>Age</th>
                    <th>Status</th>
                    <th>Date</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {reports.length === 0 ? (
                    <tr>
                      <td colSpan="7" style={{ textAlign:'center', padding:'24px', color:'#64748b' }}>
                        No reports found. Submit your first report to see it here!
                      </td>
                    </tr>
                  ) : (
                    reports.map((r, i) => {
                      const rid = r.id || r._id;
                      const isIncomplete = r.status === 'incomplete';
                      const hasFollowup  = !!followupByReport[rid];
                      return (
                        <tr key={rid || i} style={{ background: isIncomplete ? '#fffbeb' : undefined }}>
                          <td style={{ fontWeight:600, color:'#0f172a' }}>{r.drug_name}</td>
                          <td style={{ color:'#475569' }}>{r.reaction}</td>
                          <td>
                            <span className={`badge badge-${(r.severity || '').toLowerCase()}`}>
                              {r.severity}
                            </span>
                          </td>
                          <td>{r.patient_age}</td>
                          <td>
                            <span className={`badge badge-${r.status}`}>
                              {isIncomplete ? '⚠ Incomplete' : '✓ Complete'}
                            </span>
                          </td>
                          <td style={{ color:'#94a3b8' }}>{(r.created_at || '').split('T')[0]}</td>
                          <td>
                            {isIncomplete && hasFollowup ? (
                              <button
                                className="btn btn-primary btn-sm"
                                style={{ background:'#d97706', borderColor:'#d97706', fontSize:'0.72rem', padding:'4px 10px' }}
                                onClick={() => navigate(`/followup/${rid}`)}
                              >
                                Fill Missing ›
                              </button>
                            ) : isIncomplete ? (
                              <span style={{ fontSize:'0.72rem', color:'#94a3b8' }}>Pending review</span>
                            ) : (
                              <span style={{ fontSize:'0.72rem', color:'#16a34a' }}>✓ Done</span>
                            )}
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>

            {/* Right panel */}
            <div style={{ display:'flex', flexDirection:'column', gap:20 }}>

              {/* Pending Follow-Ups */}
              <div className="card">
                <div className="card-header">
                  <span className="card-title">Pending Follow-Ups</span>
                  {followups.length > 0 && (
                    <span className="badge badge-incomplete">{followups.length} pending</span>
                  )}
                </div>
                <div className="card-body" style={{ padding:'0' }}>
                  {followups.length === 0 ? (
                    <div style={{ padding:'24px', textAlign:'center', color:'#64748b', fontSize:'0.875rem' }}>
                      ✓ All caught up! No pending follow-ups.
                    </div>
                  ) : (
                    followups.map((f, i) => {
                      const report = reports.find(rep => (rep.id || rep._id) === f.report_id);
                      const drugName = report ? report.drug_name : `Report …${f.report_id.slice(-6)}`;
                      const missingFields = f.questions?.map(q => q.field.replace(/_/g, ' ')) || [];
                      const qCount = missingFields.length;

                      return (
                        <div
                          key={f.id || i}
                          style={{
                            padding: '16px 20px',
                            borderBottom: '1px solid #f1f5f9',
                            background: i === 0 ? '#fffbeb' : undefined,
                          }}
                        >
                          {/* Drug name + badge */}
                          <div style={{ display:'flex', alignItems:'center', justifyContent:'space-between', marginBottom:6 }}>
                            <div style={{ fontWeight:700, fontSize:'0.9rem', color:'#1e293b' }}>
                              💊 {drugName}
                            </div>
                            <span style={{
                              fontSize:'0.7rem', fontWeight:700, background:'#fef3c7',
                              color:'#92400e', border:'1px solid #fbbf24', borderRadius:6, padding:'2px 7px'
                            }}>
                              {qCount} missing field{qCount > 1 ? 's' : ''}
                            </span>
                          </div>

                          {/* Missing fields chips */}
                          <div style={{ display:'flex', flexWrap:'wrap', gap:5, marginBottom:10 }}>
                            {missingFields.map(field => (
                              <span key={field} style={{
                                fontSize:'0.7rem', background:'#fee2e2', color:'#991b1b',
                                border:'1px solid #fca5a5', borderRadius:4, padding:'2px 7px', fontWeight:600
                              }}>
                                ✗ {field}
                              </span>
                            ))}
                          </div>

                          {/* Reminder message */}
                          <div style={{ fontSize:'0.78rem', color:'#78716c', marginBottom:10, lineHeight:1.5 }}>
                            🔔 Reminder: Please provide the missing patient details above to complete this ADR report.
                          </div>

                          <button
                            className="btn btn-primary btn-sm"
                            style={{ width:'100%', justifyContent:'center', background:'#d97706', borderColor:'#d97706' }}
                            onClick={() => navigate(`/followup/${f.report_id}`)}
                          >
                            Fill in Missing Details →
                          </button>
                        </div>
                      );
                    })
                  )}
                </div>
              </div>

              {/* Severity Summary */}
              <div className="card">
                <div className="card-header">
                  <span className="card-title">Severity Summary</span>
                </div>
                <div className="card-body">
                  {[
                    { label:'Mild',     color:'#16a34a', bg:'#dcfce7' },
                    { label:'Moderate', color:'#ca8a04', bg:'#fef9c3' },
                    { label:'Severe',   color:'#dc2626', bg:'#fee2e2' },
                    { label:'Critical', color:'#b91c1c', bg:'#fecaca' },
                  ].map(s => {
                    const count = reports.filter(r => r.severity === s.label).length;
                    const pct   = total ? Math.round((count / total) * 100) : 0;
                    return (
                      <div key={s.label} style={{ marginBottom:14 }}>
                        <div style={{ display:'flex', justifyContent:'space-between', marginBottom:5, fontSize:'0.82rem' }}>
                          <span style={{ color:'#374151', fontWeight:500 }}>{s.label}</span>
                          <span style={{ color:'#64748b' }}>{count} case{count !== 1 ? 's' : ''} ({pct}%)</span>
                        </div>
                        <div className="progress">
                          <div className="progress-bar" style={{ width:`${pct}%`, background: s.color }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Quick Actions */}
              <div className="card">
                <div className="card-header">
                  <span className="card-title">Quick Actions</span>
                </div>
                <div className="card-body" style={{ display:'flex', flexDirection:'column', gap:8 }}>
                  <button className="btn btn-outline" style={{ justifyContent:'flex-start', width:'100%' }}
                    onClick={() => navigate('/report')}>
                    📝  Submit a New ADR Report
                  </button>
                  <button className="btn btn-outline" style={{ justifyContent:'flex-start', width:'100%' }}
                    onClick={() => navigate('/admin')}>
                    📊  View Analytics
                  </button>
                  {followups.length > 0 && (
                    <button className="btn btn-primary" style={{ justifyContent:'flex-start', width:'100%', background:'#d97706', borderColor:'#d97706' }}
                      onClick={() => navigate(`/followup/${followups[0].report_id}`)}>
                      ⚡  Answer Pending Follow-Ups ({followups.length})
                    </button>
                  )}
                </div>
              </div>

            </div>
          </div>
        </>
      )}
    </div>
  );
}
