import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import axios from 'axios';

const API = 'http://127.0.0.1:8000';

const ROLES = [
  {
    value: 'doctor',
    label: 'Doctor',
    icon: '🩺',
    desc: 'Submit ADR reports and answer follow-up questions.',
    color: '#1e40af',
    bg:   '#eff6ff',
  },
  {
    value: 'analyst',
    label: 'PV Officer / Analyst',
    icon: '🔬',
    desc: 'Review reports, generate follow-ups, detect safety signals.',
    color: '#7c3aed',
    bg:   '#f5f3ff',
  },
  {
    value: 'safety_analyst',
    label: 'Safety Analyst',
    icon: '🛡',
    desc: 'Monitor all signals, critical reports, and follow-ups system-wide.',
    color: '#b45309',
    bg:   '#fffbeb',
  },
  {
    value: 'admin',
    label: 'Administrator',
    icon: '⚙',
    desc: 'Full system access — manage users, roles, and all data.',
    color: '#065f46',
    bg:   '#ecfdf5',
  },
];

export default function Register() {
  const navigate = useNavigate();
  const [step, setStep]       = useState(1);   // 1 = pick role, 2 = fill form
  const [role, setRole]       = useState('');
  const [form, setForm]       = useState({ name:'', email:'', password:'', confirmPassword:'', hospital_id:'', department:'', phone:'' });
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState('');
  const [success, setSuccess] = useState('');

  const set = f => e => setForm(p => ({ ...p, [f]: e.target.value }));

  const handleRegister = async (e) => {
    e.preventDefault();
    setError('');
    if (!form.name || !form.email || !form.password) {
      setError('Name, email and password are required.'); return;
    }
    if (form.password !== form.confirmPassword) {
      setError('Passwords do not match.'); return;
    }
    if (form.password.length < 6) {
      setError('Password must be at least 6 characters.'); return;
    }
    setLoading(true);
    try {
      await axios.post(`${API}/auth/register`, {
        name:        form.name,
        email:       form.email,
        password:    form.password,
        role,
        hospital_id: form.hospital_id || undefined,
      });
      setSuccess(`Account created for ${form.name} (${role})! You can now log in.`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed. Email may already exist.');
    } finally {
      setLoading(false);
    }
  };

  // ── Step 1: Role selection ─────────────────────────────────
  if (step === 1) return (
    <div className="login-page">
      <div style={{ width: 520 }}>
        {/* Header */}
        <div style={{ textAlign:'center', marginBottom:32 }}>
          <div className="login-logo" style={{ margin:'0 auto 14px' }}>V</div>
          <h1 style={{ fontSize:'1.4rem', fontWeight:700, color:'#0f172a' }}>Create an Account</h1>
          <p style={{ fontSize:'0.875rem', color:'#64748b', marginTop:4 }}>Select your role to continue</p>
        </div>

        {/* Role cards */}
        <div style={{ display:'flex', flexDirection:'column', gap:12, marginBottom:24 }}>
          {ROLES.map(r => (
            <div
              key={r.value}
              onClick={() => { setRole(r.value); setStep(2); }}
              style={{
                background: role === r.value ? r.bg : '#fff',
                border: `2px solid ${role === r.value ? r.color : '#e2e8f0'}`,
                borderRadius: 10,
                padding: '16px 20px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: 14,
                transition: 'all 0.15s',
              }}
              onMouseEnter={e => e.currentTarget.style.borderColor = r.color}
              onMouseLeave={e => e.currentTarget.style.borderColor = role === r.value ? r.color : '#e2e8f0'}
            >
              <div style={{
                width:48, height:48, borderRadius:10, background:r.bg,
                display:'flex', alignItems:'center', justifyContent:'center',
                fontSize:'1.6rem', flexShrink:0
              }}>
                {r.icon}
              </div>
              <div style={{ flex:1 }}>
                <div style={{ fontWeight:700, fontSize:'0.95rem', color: r.color, marginBottom:3 }}>{r.label}</div>
                <div style={{ fontSize:'0.8rem', color:'#64748b' }}>{r.desc}</div>
              </div>
              <div style={{ color:'#94a3b8', fontSize:'1.2rem' }}>→</div>
            </div>
          ))}
        </div>

        <div style={{ textAlign:'center', fontSize:'0.875rem', color:'#64748b' }}>
          Already have an account?{' '}
          <Link to="/login" style={{ color:'#1e40af', fontWeight:600, textDecoration:'none' }}>Sign In</Link>
        </div>
      </div>
    </div>
  );

  // ── Step 2: Registration form ──────────────────────────────
  const selectedRole = ROLES.find(r => r.value === role);
  return (
    <div className="login-page">
      <div style={{ width: 520, padding: '0 20px' }}>

        {/* Role Badge */}
        <div style={{
          display:'flex', alignItems:'center', gap:10,
          background: selectedRole.bg,
          border: `1px solid ${selectedRole.color}30`,
          borderRadius:8, padding:'10px 16px', marginBottom:24
        }}>
          <span style={{ fontSize:'1.4rem' }}>{selectedRole.icon}</span>
          <div>
            <div style={{ fontSize:'0.7rem', color:'#94a3b8', textTransform:'uppercase', fontWeight:600, letterSpacing:'0.05em' }}>Registering as</div>
            <div style={{ fontWeight:700, color: selectedRole.color }}>{selectedRole.label}</div>
          </div>
          <button
            onClick={() => setStep(1)}
            style={{ marginLeft:'auto', background:'none', border:'1px solid #e2e8f0', borderRadius:6, padding:'4px 12px', fontSize:'0.78rem', cursor:'pointer', color:'#64748b' }}
          >
            Change
          </button>
        </div>

        {/* Form card */}
        <div className="login-box" style={{ width:'100%' }}>
          <div style={{ marginBottom:24 }}>
            <h2 style={{ fontSize:'1.2rem', fontWeight:700, color:'#0f172a' }}>Account Details</h2>
            <p style={{ fontSize:'0.82rem', color:'#64748b', marginTop:4 }}>Fields marked * are required.</p>
          </div>

          {success && (
            <div className="alert alert-success" style={{ marginBottom:16 }}>
              ✓ {success}
              <button
                onClick={() => navigate('/login')}
                style={{ marginLeft:'auto', background:'none', border:'none', cursor:'pointer', color:'#15803d', fontWeight:600, fontSize:'0.82rem' }}
              >
                Go to Login →
              </button>
            </div>
          )}
          {error && <div className="alert alert-error" style={{ marginBottom:16 }}>⚠ {error}</div>}

          <form onSubmit={handleRegister}>
            {/* Name */}
            <div className="form-group">
              <label className="form-label">Full Name <span style={{color:'#ef4444'}}>*</span></label>
              <input className="form-input" placeholder={role === 'doctor' ? 'Dr. Arjun Sharma' : 'Full name'} value={form.name} onChange={set('name')} />
            </div>

            {/* Email + Phone */}
            <div className="form-grid-2" style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:12 }}>
              <div className="form-group">
                <label className="form-label">Email <span style={{color:'#ef4444'}}>*</span></label>
                <input type="email" className="form-input" placeholder="email@hospital.com" value={form.email} onChange={set('email')} />
              </div>
              <div className="form-group">
                <label className="form-label">Phone</label>
                <input className="form-input" placeholder="+91-98XXXXXXXX" value={form.phone} onChange={set('phone')} />
              </div>
            </div>

            {/* Hospital + Department */}
            <div className="form-grid-2" style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:12 }}>
              <div className="form-group">
                <label className="form-label">
                  {role === 'analyst' ? 'PV Unit ID' : role === 'admin' ? 'Office ID' : 'Hospital ID'}
                </label>
                <input className="form-input" placeholder={role === 'doctor' ? 'HOSP-001' : role === 'analyst' ? 'PVUNIT-01' : 'HQ'} value={form.hospital_id} onChange={set('hospital_id')} />
              </div>
              <div className="form-group">
                <label className="form-label">Department</label>
                <input className="form-input" placeholder={role === 'doctor' ? 'Internal Medicine' : role === 'analyst' ? 'Pharmacovigilance' : 'Administration'} value={form.department} onChange={set('department')} />
              </div>
            </div>

            {/* Password */}
            <div className="form-grid-2" style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:12 }}>
              <div className="form-group">
                <label className="form-label">Password <span style={{color:'#ef4444'}}>*</span></label>
                <input type="password" className="form-input" placeholder="Min. 6 characters" value={form.password} onChange={set('password')} />
              </div>
              <div className="form-group">
                <label className="form-label">Confirm Password <span style={{color:'#ef4444'}}>*</span></label>
                <input type="password" className="form-input" placeholder="Repeat password" value={form.confirmPassword} onChange={set('confirmPassword')} />
              </div>
            </div>

            {/* Submit */}
            <div style={{ display:'flex', gap:10, marginTop:8 }}>
              <button
                type="button"
                className="btn btn-outline"
                style={{ flex:1, justifyContent:'center' }}
                onClick={() => setStep(1)}
              >
                ← Back
              </button>
              <button
                type="submit"
                className="btn btn-primary"
                style={{ flex:2, justifyContent:'center', background: selectedRole.color }}
                disabled={loading}
              >
                {loading ? 'Creating Account…' : `Register as ${selectedRole.label}`}
              </button>
            </div>
          </form>
        </div>

        <div style={{ textAlign:'center', marginTop:16, fontSize:'0.875rem', color:'#64748b' }}>
          Already registered?{' '}
          <Link to="/login" style={{ color:'#1e40af', fontWeight:600, textDecoration:'none' }}>Sign In</Link>
        </div>
      </div>
    </div>
  );
}
