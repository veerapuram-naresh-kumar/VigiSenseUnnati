import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import Navbar from './components/Navbar';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import ReportForm from './pages/ReportForm';
import FollowUpForm from './pages/FollowUpForm';
import AdminAnalytics from './pages/AdminAnalytics';

/**
 * PrivateRoute — guards every protected page.
 * If there is no token in localStorage the user is sent to /login.
 * The `replace` prop prevents them from hitting the back button to sneak back in.
 */
function PrivateRoute({ children }) {
  const token = localStorage.getItem('token');
  return token ? children : <Navigate to="/login" replace />;
}

export default function App() {
  const loc = useLocation();
  const showNav = !['/login', '/register'].includes(loc.pathname);

  return (
    <>
      {showNav && <Navbar />}
      <Routes>
        {/* Public routes */}
        <Route path="/"         element={<Navigate to="/login" replace />} />
        <Route path="/login"    element={<Login />} />
        <Route path="/register" element={<Register />} />

        {/* Protected routes — require a valid JWT in localStorage */}
        <Route path="/dashboard"    element={<PrivateRoute><Dashboard /></PrivateRoute>} />
        <Route path="/report"       element={<PrivateRoute><ReportForm /></PrivateRoute>} />
        <Route path="/followups"    element={<PrivateRoute><FollowUpForm /></PrivateRoute>} />
        <Route path="/followup/:id" element={<PrivateRoute><FollowUpForm /></PrivateRoute>} />
        <Route path="/admin"        element={<PrivateRoute><AdminAnalytics /></PrivateRoute>} />
      </Routes>
    </>
  );
}
