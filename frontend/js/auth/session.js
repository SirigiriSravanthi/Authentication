/**
 * Authentication Session Manager
 * Handles client-side session state, route guards (protecting pages),
 * and logout workflows.
 */

import { api } from '../api/client.js';
import { Toast } from '../components/notifications.js';

class SessionManager {
  constructor() {
    this.user = null;
    this._loadCachedUser();
  }

  _loadCachedUser() {
    try {
      const stored = localStorage.getItem('auth_user_cache');
      if (stored) {
        this.user = JSON.parse(stored);
      }
    } catch {
      this.user = null;
    }
  }

  _saveCachedUser(user) {
    this.user = user;
    if (user) {
      localStorage.setItem('auth_user_cache', JSON.stringify(user));
    } else {
      localStorage.removeItem('auth_user_cache');
    }
  }

  /**
   * Fetches the currently authenticated user from the backend
   */
  async checkSession() {
    try {
      const data = await api.get('/auth/me');
      this._saveCachedUser(data);
      return data;
    } catch (err) {
      // 401 Unauthorized or network down
      if (err.status === 401) {
        this._saveCachedUser(null);
      }
      return null;
    }
  }

  /**
   * Protects pages that require the user to be logged in (Dashboard, Profile)
   */
  async requireAuth(redirectTo = 'login.html') {
    // Check cached state first for instant UX
    if (!this.user) {
      // Re-verify with backend to confirm
      const user = await this.checkSession();
      if (!user) {
        window.location.replace(`${redirectTo}?reason=unauthorized`);
        return null;
      }
      return user;
    }
    
    // Asynchronously verify in background
    this.checkSession().then(liveUser => {
      if (!liveUser) {
        window.location.replace(`${redirectTo}?reason=session_expired`);
      }
    });

    return this.user;
  }

  /**
   * Redirects logged-in users away from guest pages (Login, Signup) to the Dashboard
   */
  async requireGuest(redirectTo = 'dashboard.html') {
    if (this.user) {
      window.location.replace(redirectTo);
      return false;
    }
    return true;
  }

  /**
   * Logs out the user on the server and clears client state
   */
  async logout() {
    try {
      await api.post('/auth/logout');
    } catch (err) {
      console.warn('Backend logout call returned error or was unreachable:', err.message);
    } finally {
      this._saveCachedUser(null);
      Toast.info('You have been logged out.');
      setTimeout(() => {
        window.location.replace('login.html?status=logged_out');
      }, 500);
    }
  }

  getUser() {
    return this.user;
  }
}

export const session = new SessionManager();
