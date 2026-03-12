/**
 * api.js — Centralized Axios instance for VigiSense
 *
 * Features:
 *  - Automatically attaches Authorization: Bearer <token> to every request
 *  - On 401 Unauthorized → clears localStorage and redirects to /login
 *  - Single source of truth for the base URL
 */
import axios from 'axios';

const BASE_URL = 'http://127.0.0.1:8000';

const api = axios.create({
  baseURL: BASE_URL,
});

// ── Request interceptor: inject token ──────────────────────────────────────
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// ── Response interceptor: handle 401 globally ─────────────────────────────
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token is expired or invalid — clear session and force re-login
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      // Use replace so the back button doesn't return to the protected page
      window.location.replace('/login');
    }
    return Promise.reject(error);
  }
);

export default api;
