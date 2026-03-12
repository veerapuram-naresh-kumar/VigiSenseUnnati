import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import axios from 'axios';

const API = 'http://127.0.0.1:8000';

export default function FollowUpForm() {
  const { id } = useParams();          // This is a REPORT ID passed from Dashboard
  const navigate = useNavigate();

  const [questions,  setQuestions]  = useState([]);
  const [report,     setReport]     = useState(null);
  const [reportId,   setReportId]   = useState('');  // The actual report_id to submit against
  const [answers,    setAnswers]    = useState({});
  const [loading,    setLoading]    = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [success,    setSuccess]    = useState('');
  const [error,      setError]      = useState('');

  /* ── Load followup for this report ── */
  useEffect(() => {
    const load = async () => {
      try {
        const token = localStorage.getItem('token');
        if (!token) { setError('Not logged in. Please log in first.'); setLoading(false); return; }
        const headers = { Authorization: `Bearer ${token}` };

        // 1) Fetch all pending followups for this doctor
        const fRes = await axios.get(`${API}/followups/my`, { headers });
        const allFollowups = fRes.data;

        let targetFollowup = null;

        if (id) {
          // Try to match by report_id (the URL param is the report's _id)
          targetFollowup = allFollowups.find(f => f.report_id === id);
        }
        // Fallback: if no match (shouldn't happen), use first pending
        if (!targetFollowup && allFollowups.length > 0) {
          targetFollowup = allFollowups[0];
        }

        if (!targetFollowup) {
          setError('No pending follow-ups found. You are all caught up! ✓');
          setLoading(false);
          return;
        }

        // Store the resolved report_id we will submit against
        setReportId(targetFollowup.report_id);
        setQuestions(targetFollowup.questions || []);

        // 2) Fetch the report details for the summary card
        const rRes = await axios.get(`${API}/report/my`, { headers });
        const matchedReport = rRes.data.find(
          r => (r.id === targetFollowup.report_id) || (r._id === targetFollowup.report_id)
        );
        if (matchedReport) setReport(matchedReport);

      } catch (err) {
        console.error('FollowUpForm load error:', err);
        const detail = err?.response?.data?.detail;
        if (err?.response?.status === 401 || err?.response?.status === 403) {
          setError('Session expired — please log out and log in again.');
        } else {
          setError(detail || 'Failed to load follow-up. Is the backend running?');
        }
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [id]);

  /* ── Handlers ── */
  const setAnswer = field => e =>
    setAnswers(prev => ({ ...prev, [field]: e.target.value }));

  const handleSubmit = async e => {
    e.preventDefault();
    const filled = Object.values(answers).filter(v => v && v.trim()).length;
    if (filled === 0) { setError('Please answer at least one question.'); return; }
    if (!reportId) { setError('Report ID is missing — try navigating here from the Dashboard.'); return; }

    setSubmitting(true);
    setError('');
    try {
      const token = localStorage.getItem('token');
      const res = await axios.post(
        `${API}/followups/submit`,
        { report_id: reportId, answers },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      setSuccess(res.data.message || 'Answers submitted!');
      if (res.data.report_status === 'complete') {
        setQuestions([]);
      } else if (res.data.remaining_missing_fields?.length > 0) {
        // Still more fields to fill — reload the updated questions
        const token2 = localStorage.getItem('token');
        const fRes2 = await axios.get(`${API}/followups/my`, { headers: { Authorization: `Bearer ${token2}` } });
        const updated = fRes2.data.find(f => f.report_id === reportId);
        if (updated) setQuestions(updated.questions || []);
        setAnswers({});
      }
    } catch (err) {
      console.error('Submit error:', err);
      setError(err?.response?.data?.detail || 'Submission failed. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const answeredCount = Object.values(answers).filter(v => v && v.trim()).length;
  const totalCount    = questions.length;

  /* ── Loading ── */
  if (loading) {
    return (
      <div style={{ padding: '60px', textAlign: 'center', color: '#64748b' }}>
        <div style={{ fontSize: '2rem', marginBottom: 12 }}>⏳</div>
        Loading follow-up details...
      </div>
    );
  }

  return (
    <div className="page" style={{ maxWidth: 760 }}>

      {/* Back */}
      <div style={{ marginBottom: 6 }}>
        <button
          onClick={() => navigate('/dashboard')}
          style={{ background:'none', border:'none', cursor:'pointer', color:'#64748b', fontSize:'0.875rem', display:'flex', alignItems:'center', gap:5, padding:0 }}
        >
          ← Back to Dashboard
        </button>
      </div>

      {/* Title */}
      <div className="page-title">Follow-Up Questions</div>
      <div className="page-sub">
        Some details were missing when this report was submitted. Please fill them in below to complete the patient record.
      </div>

      {/* Success */}
      {success && (
        <div className="alert alert-success" style={{ marginTop: 16, display:'flex', alignItems:'center', gap:10 }}>
          <span style={{ fontSize:'1.2rem' }}>✅</span>
          <span style={{ flex:1 }}>{success}</span>
          <button onClick={() => navigate('/dashboard')}
            style={{ background:'none', border:'none', cursor:'pointer', color:'#15803d', fontWeight:600, fontSize:'0.82rem' }}>
            Dashboard →
          </button>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="alert alert-error" style={{ marginTop: 16 }}>
          ⚠ {error}
        </div>
      )}

      {/* No questions (all complete) */}
      {!error && questions.length === 0 && success && (
        <div className="card" style={{ padding:30, textAlign:'center', color:'#16a34a', marginTop:20 }}>
          <div style={{ fontSize:'2rem', marginBottom:10 }}>🎉</div>
          <div style={{ fontWeight:700, fontSize:'1rem' }}>All done! This report is now complete.</div>
          <button className="btn btn-primary" style={{ marginTop:16 }} onClick={() => navigate('/dashboard')}>
            Back to Dashboard
          </button>
        </div>
      )}

      {/* Report Summary Card */}
      {report && (
        <div className="card" style={{ marginTop:20, marginBottom:20 }}>
          <div className="card-header" style={{ background:'#f8fafc' }}>
            <span className="card-title">📋 Original Report Summary</span>
            <span style={{ fontSize:'0.75rem', color:'#94a3b8' }}>ID: {reportId}</span>
          </div>
          <div className="card-body">
            <div style={{ display:'grid', gridTemplateColumns:'repeat(4, 1fr)', gap:'16px 24px' }}>
              {[
                { label:'Drug Name',   value: report.drug_name },
                { label:'Reaction',    value: report.reaction },
                { label:'Severity',    value: report.severity },
                { label:'Patient Age', value: `${report.patient_age} years` },
              ].map(item => (
                <div key={item.label}>
                  <div style={{ fontSize:'0.72rem', fontWeight:600, color:'#94a3b8', textTransform:'uppercase', letterSpacing:'0.05em', marginBottom:4 }}>
                    {item.label}
                  </div>
                  <div style={{ fontSize:'0.9rem', fontWeight:600, color:'#1e293b' }}>
                    {item.value}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Progress Bar */}
      {questions.length > 0 && (
        <div className="card" style={{ marginBottom:20 }}>
          <div className="card-body" style={{ padding:'14px 20px' }}>
            <div style={{ display:'flex', justifyContent:'space-between', marginBottom:8, fontSize:'0.82rem' }}>
              <span style={{ fontWeight:600, color:'#374151' }}>Completion Progress</span>
              <span style={{ color:'#64748b' }}>{answeredCount} of {totalCount} answered</span>
            </div>
            <div className="progress">
              <div className="progress-bar" style={{
                width: `${totalCount ? (answeredCount / totalCount) * 100 : 0}%`,
                background: answeredCount === totalCount ? '#16a34a' : '#d97706'
              }} />
            </div>
            {answeredCount === totalCount && (
              <div style={{ fontSize:'0.78rem', color:'#16a34a', marginTop:6, fontWeight:500 }}>
                ✓ All questions answered — submit below to complete the report.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Questions Form */}
      {questions.length > 0 ? (
        <form onSubmit={handleSubmit}>
          {questions.map((q, index) => {
            const answered = answers[q.field] && answers[q.field].trim();
            return (
              <div
                key={q.field}
                className="card"
                style={{ marginBottom:14, border: answered ? '1px solid #bbf7d0' : '1.5px solid #fbbf24' }}
              >
                {/* Question Header */}
                <div className="card-header" style={{ background: answered ? '#f0fdf4' : '#fffbeb', padding:'14px 20px' }}>
                  <div style={{ display:'flex', alignItems:'center', gap:10 }}>
                    <div style={{
                      width:28, height:28, borderRadius:'50%',
                      background: answered ? '#16a34a' : '#f59e0b',
                      color:'#fff', fontWeight:700, fontSize:'0.8rem',
                      display:'flex', alignItems:'center', justifyContent:'center', flexShrink:0
                    }}>
                      {answered ? '✓' : index + 1}
                    </div>
                    <div>
                      <div style={{ fontSize:'0.75rem', fontWeight:600, color:'#92400e', textTransform:'uppercase', letterSpacing:'0.05em' }}>
                        Missing Field: {q.field.replace(/_/g, ' ')}
                      </div>
                      <div style={{ fontSize:'0.9rem', fontWeight:600, color:'#1e293b', marginTop:1 }}>
                        {q.question}
                      </div>
                    </div>
                  </div>
                  {answered && (
                    <span className="badge badge-complete" style={{ fontSize:'0.7rem' }}>Answered</span>
                  )}
                </div>

                {/* Answer Input */}
                <div className="card-body" style={{ padding:'14px 20px' }}>
                  {q.field === 'outcome' ? (
                    <select className="form-input" value={answers[q.field] || ''} onChange={setAnswer(q.field)}>
                      <option value="">-- Select outcome --</option>
                      <option value="Recovered">Recovered — Patient fully recovered</option>
                      <option value="Recovering">Recovering — Patient is improving</option>
                      <option value="Hospitalised">Hospitalised — Inpatient care required</option>
                      <option value="Ongoing">Ongoing — Reaction still present</option>
                      <option value="Fatal">Fatal — Patient died</option>
                      <option value="Unknown">Unknown</option>
                    </select>
                  ) : (
                    <input
                      type="text"
                      className="form-input"
                      placeholder={
                        q.field === 'dosage' ? 'e.g. 400mg twice daily'
                        : q.field === 'treatment_duration' ? 'e.g. 7 days, 2 weeks'
                        : 'Enter your answer here'
                      }
                      value={answers[q.field] || ''}
                      onChange={setAnswer(q.field)}
                    />
                  )}
                </div>
              </div>
            );
          })}

          {/* Footer */}
          <div style={{
            background:'#f8fafc', border:'1px solid #e2e8f0', borderRadius:10,
            padding:'16px 20px', display:'flex', alignItems:'center', justifyContent:'space-between', gap:12, marginTop:8
          }}>
            <div style={{ fontSize:'0.8rem', color:'#64748b' }}>
              You may submit partial answers. Unanswered fields will stay open.
            </div>
            <div style={{ display:'flex', gap:10 }}>
              <button type="button" className="btn btn-outline" onClick={() => navigate('/dashboard')}>Cancel</button>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={submitting || answeredCount === 0}
                style={{ minWidth:160, justifyContent:'center', background: answeredCount > 0 ? undefined : '#94a3b8' }}
              >
                {submitting
                  ? '⏳ Submitting…'
                  : answeredCount > 0
                    ? `Submit Answers (${answeredCount}/${totalCount})`
                    : 'Answer a question above'}
              </button>
            </div>
          </div>
        </form>
      ) : (
        !success && !error && (
          <div className="card" style={{ padding:30, textAlign:'center', color:'#64748b' }}>
            No pending questions found.
          </div>
        )
      )}

    </div>
  );
}
