import { NavLink, useNavigate } from 'react-router-dom';

export default function Navbar() {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/login');
  };

  return (
    <nav className="topnav">
      {/* Brand */}
      <div className="nav-brand">
        <div className="nav-brand-icon">V</div>
        VigiSense
      </div>

      {/* Nav Links */}
      <div className="nav-links">
        <NavLink to="/dashboard" className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}>
          Dashboard
        </NavLink>
        <NavLink to="/report" className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}>
          + New Report
        </NavLink>
        <NavLink to="/followups" className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}>
          Follow-Ups
        </NavLink>
        <NavLink to="/admin" className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}>
          Analytics
        </NavLink>
      </div>

      {/* Right side */}
      <div className="nav-right">
        <div className="nav-user">
          <div className="nav-avatar">DS</div>
          <span>Dr. Smith</span>
        </div>
        <button className="btn-logout" onClick={handleLogout}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>
            <polyline points="16 17 21 12 16 7"/>
            <line x1="21" y1="12" x2="9" y2="12"/>
          </svg>
          Logout
        </button>
      </div>
    </nav>
  );
}
