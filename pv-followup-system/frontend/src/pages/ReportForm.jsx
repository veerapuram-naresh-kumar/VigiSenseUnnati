import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api';

const INITIAL = {
  drug_name: '', reaction: '', severity: '', patient_age: '',
  dosage: '', treatment_duration: '', outcome: '', description: '',
};

const severityOptions = [
  { value: 'Mild',     label: 'Mild — Minor symptoms, no intervention needed' },
  { value: 'Moderate', label: 'Moderate — Some intervention needed' },
  { value: 'Severe',   label: 'Severe — Significant impact, hospitalisation possible' },
  { value: 'Critical', label: 'Critical — Life-threatening, immediate action required' },
];

// A labelled section heading
function Section({ number, title, description }) {
  return (
    <div style={{ display: 'flex', alignItems: 'flex-start', gap: 14, marginBottom: 20 }}>
      <div style={{
        width: 32, height: 32, borderRadius: '50%', background: '#1e40af',
        color: '#fff', fontWeight: 700, fontSize: '0.875rem',
        display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, marginTop: 2
      }}>
        {number}
      </div>
      <div>
        <div style={{ fontWeight: 700, fontSize: '1rem', color: '#0f172a' }}>{title}</div>
        {description && <div style={{ fontSize: '0.8rem', color: '#64748b', marginTop: 2 }}>{description}</div>}
      </div>
    </div>
  );
}

export default function ReportForm() {
  const navigate = useNavigate();
  const [form, setForm] = useState(INITIAL);
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState('');
  const [error, setError] = useState('');

  const set = (field) => (e) => setForm(f => ({ ...f, [field]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.drug_name || !form.reaction || !form.severity || !form.patient_age) {
      setError('Please fill in all required fields (marked with *).');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const token = localStorage.getItem('token');
      const payload = {
        drug_name:          form.drug_name,
        reaction:           form.reaction,
        severity:           form.severity,
        patient_age:        parseInt(form.patient_age),
        dosage:             form.dosage || null,
        treatment_duration: form.treatment_duration || null,
        outcome:            form.outcome || null,
      };
      const res = await api.post('/report/', payload);
      const status = res.data.status;
      
      if (status === 'incomplete') {
        navigate(`/followup/${res.data.report_id}`);
      } else {
        setSuccess(res.data.message);
        setForm(INITIAL); 
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Submission failed. Please check the backend is running.');
    } finally {
      setSubmitting(false);
    }
  };

  // Section divider line
  const divider = <hr style={{ border: 'none', borderTop: '1px solid #e2e8f0', margin: '28px 0' }} />;

  return (
    <div className="page" style={{ maxWidth: 780 }}>

      {/* Page Header */}
      <div style={{ marginBottom: 28 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
          <button
            onClick={() => navigate('/dashboard')}
            style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#64748b', fontSize: '0.875rem', display: 'flex', alignItems: 'center', gap: 5, padding: 0 }}
          >
            ← Back to Dashboard
          </button>
        </div>
        <div className="page-title">Submit Adverse Drug Reaction Report</div>
        <div className="page-sub">
          Complete the form below to report a suspected adverse drug reaction.
          Fields marked <span style={{ color: '#ef4444' }}>*</span> are required.
        </div>
      </div>

      {/* Alerts */}
      {success && (
        <div className="alert alert-success">
          ✓ {success}
          <button
            onClick={() => navigate('/dashboard')}
            style={{ marginLeft: 'auto', background: 'none', border: 'none', cursor: 'pointer', color: '#15803d', fontWeight: 600, fontSize: '0.82rem' }}
          >
            Go to Dashboard →
          </button>
        </div>
      )}
      {error && <div className="alert alert-error">⚠ {error}</div>}

      {/* Form Card */}
      <form onSubmit={handleSubmit}>
        <div className="card" style={{ marginBottom: 0 }}>
          <div className="card-body" style={{ padding: 32 }}>

            {/* ── SECTION 1: Patient Information ── */}
            <Section number="1" title="Patient Information" description="Basic details about the patient who experienced the reaction." />

            <div className="form-grid-2">
              <div className="form-group">
                <label className="form-label">Patient Age <span className="required">*</span></label>
                <input
                  type="number" min="0" max="130"
                  className="form-input"
                  placeholder="e.g. 45"
                  value={form.patient_age}
                  onChange={set('patient_age')}
                />
              </div>
            </div>

            {divider}

            {/* ── SECTION 2: Drug Information ── */}
            <Section number="2" title="Drug Information" description="Details about the drug suspected to have caused the reaction." />

            <div className="form-group">
              <label className="form-label">Drug Name <span className="required">*</span></label>
              <input
                type="text"
                className="form-input"
                placeholder="e.g. Ibuprofen, Amoxicillin, Metformin"
                value={form.drug_name}
                onChange={set('drug_name')}
              />
            </div>

            <div className="form-grid-2">
              <div className="form-group">
                <label className="form-label">Dosage</label>
                <input
                  type="text"
                  className="form-input"
                  placeholder="e.g. 500mg twice daily"
                  value={form.dosage}
                  onChange={set('dosage')}
                />
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: 4 }}>
                  Include amount and frequency if known.
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Treatment Duration</label>
                <input
                  type="text"
                  className="form-input"
                  placeholder="e.g. 7 days, 2 weeks"
                  value={form.treatment_duration}
                  onChange={set('treatment_duration')}
                />
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: 4 }}>
                  How long was the patient on this drug?
                </div>
              </div>
            </div>

            {divider}

            {/* ── SECTION 3: Reaction Details ── */}
            <Section number="3" title="Reaction Details" description="Describe the adverse reaction the patient experienced." />

            <div className="form-group">
              <label className="form-label">Adverse Reaction / Symptom <span className="required">*</span></label>
              <input
                type="text"
                className="form-input"
                placeholder="e.g. Severe skin rash, difficulty breathing, nausea"
                value={form.reaction}
                onChange={set('reaction')}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Severity Level <span className="required">*</span></label>
              <select className="form-input" value={form.severity} onChange={set('severity')}>
                <option value="">-- Select severity --</option>
                {severityOptions.map(o => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
            </div>

            {/* Severity guide */}
            <div style={{
              background: '#f8fafc', border: '1px solid #e2e8f0',
              borderRadius: 8, padding: '12px 16px', marginBottom: 16, marginTop: -4
            }}>
              <div style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b', marginBottom: 8 }}>Severity Reference Guide</div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px 20px' }}>
                {[
                  { level: 'Mild',     color: '#16a34a', desc: 'Minor symptoms, resolves without treatment' },
                  { level: 'Moderate', color: '#ca8a04', desc: 'Requires some intervention or monitoring' },
                  { level: 'Severe',   color: '#dc2626', desc: 'Serious impact, may require hospitalisation' },
                  { level: 'Critical', color: '#b91c1c', desc: 'Life-threatening, urgent action required' },
                ].map(g => (
                  <div key={g.level} style={{ display: 'flex', gap: 8, alignItems: 'flex-start', fontSize: '0.78rem' }}>
                    <span style={{ fontWeight: 700, color: g.color, minWidth: 64 }}>{g.level}</span>
                    <span style={{ color: '#64748b' }}>{g.desc}</span>
                  </div>
                ))}
              </div>
            </div>

            {divider}

            {/* ── SECTION 4: Outcome ── */}
            <Section number="4" title="Clinical Outcome" description="What happened to the patient after the adverse event?" />

            <div className="form-group">
              <label className="form-label">Patient Outcome</label>
              <select className="form-input" value={form.outcome} onChange={set('outcome')}>
                <option value="">-- Select outcome (if known) --</option>
                <option value="Recovered">Recovered — Patient fully recovered</option>
                <option value="Recovering">Recovering — Patient is improving</option>
                <option value="Hospitalised">Hospitalised — Requires inpatient care</option>
                <option value="Ongoing">Ongoing — Reaction still present</option>
                <option value="Fatal">Fatal — Patient died as a result</option>
                <option value="Unknown">Unknown — Outcome not yet determined</option>
              </select>
            </div>

          </div>

          {/* Form Footer / Submit */}
          <div style={{
            padding: '18px 32px',
            background: '#f8fafc',
            borderTop: '1px solid #e2e8f0',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 12
          }}>
            <div style={{ fontSize: '0.8rem', color: '#64748b' }}>
              <span style={{ color: '#ef4444' }}>*</span> Required fields must be completed before submission.<br />
              Optional fields help generate a complete report and avoid follow-up requests.
            </div>
            <div style={{ display: 'flex', gap: 10 }}>
              <button
                type="button"
                className="btn btn-outline"
                onClick={() => { setForm(INITIAL); setError(''); setSuccess(''); }}
              >
                Clear Form
              </button>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={submitting}
                style={{ minWidth: 140, justifyContent: 'center' }}
              >
                {submitting ? 'Submitting…' : 'Submit Report'}
              </button>
            </div>
          </div>
        </div>
      </form>

    </div>
  );
}
