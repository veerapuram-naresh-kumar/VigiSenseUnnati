import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import api from '../api';

export default function Login() {
  const [email,    setEmail]    = useState('');
  const [password, setPassword] = useState('');
  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState('');

  const navigate = useNavigate();

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      // FastAPI's OAuth2PasswordRequestForm expects form-encoded body
      const form = new URLSearchParams();
      form.append('username', email);
      form.append('password', password);

      const res = await api.post('/auth/login', form, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      });

      const { access_token, token_type } = res.data;

      if (!access_token) {
        setError('Login failed: no token received from server.');
        return;
      }

      // ── Persist token in localStorage ────────────────────────────────────
      localStorage.setItem('token', access_token);

      // Fetch the current user profile and persist it (role, name, etc.)
      try {
        const meRes = await api.get('/auth/me');
        localStorage.setItem('user', JSON.stringify(meRes.data));
      } catch {
        // Non-fatal — we have the token; profile fetch can be retried
      }

      navigate('/dashboard');

    } catch (err) {
      const detail = err?.response?.data?.detail;
      if (err?.response?.status === 401) {
        setError('Incorrect email or password. Please try again.');
      } else if (detail) {
        setError(detail);
      } else {
        setError('Unable to connect to the server. Is the backend running?');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-box">
        {/* Header */}
        <div className="login-header">
          <div className="login-logo">V</div>
          <h1>VigiSense</h1>
          <p>Pharmacovigilance Doctor Portal</p>
        </div>

        {error && <div className="alert alert-error">⚠ {error}</div>}

        <form onSubmit={handleLogin}>
          <div className="form-group">
            <label className="form-label">Email Address</label>
            <input
              id="login-email"
              type="email"
              className="form-input"
              placeholder="doctor@hospital.com"
              value={email}
              onChange={e => setEmail(e.target.value)}
              required
              autoComplete="username"
            />
          </div>

          <div className="form-group">
            <label className="form-label">Password</label>
            <input
              id="login-password"
              type="password"
              className="form-input"
              placeholder="Enter your password"
              value={password}
              onChange={e => setPassword(e.target.value)}
              required
              autoComplete="current-password"
            />
          </div>

          <button
            id="login-submit"
            type="submit"
            className="btn btn-primary"
            style={{ width: '100%', justifyContent: 'center', padding: '11px' }}
            disabled={loading}
          >
            {loading ? 'Signing in…' : 'Sign In'}
          </button>
        </form>

        <div style={{ textAlign:'center', marginTop:20, fontSize:'0.875rem', color:'#64748b' }}>
          New to VigiSense?{' '}
          <Link to="/register" style={{ color:'#1e40af', fontWeight:600, textDecoration:'none' }}>
            Create an Account
          </Link>
        </div>
      </div>
    </div>
  );
}
