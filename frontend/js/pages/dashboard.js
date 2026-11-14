/**
 * Dashboard Page Controller
 * Enforces route authorization, populates user account details,
 * and handles secure sign-out.
 */

import { session } from '../auth/session.js';
import { Toast } from '../components/notifications.js';

// 1. Guard route: redirect to login if unauthenticated
const currentUser = await session.requireAuth('login.html');

// DOM Element References
const welcomeHeading = document.getElementById('welcome-heading');
const topbarUserName = document.getElementById('topbar-user-name');
const infoFullName = document.getElementById('info-full-name');
const infoUsername = document.getElementById('info-username');
const infoEmail = document.getElementById('info-email');
const infoId = document.getElementById('info-id');
const statRole = document.getElementById('stat-role');
const sidebarLogoutBtn = document.getElementById('sidebar-logout-btn');
const refreshSessionBtn = document.getElementById('refresh-session-btn');

function populateUserData(user) {
  if (!user) return;
  const displayName = user.full_name || user.username || 'User';
  welcomeHeading.textContent = `Welcome back, ${displayName}!`;
  topbarUserName.textContent = displayName;
  infoFullName.textContent = user.full_name || 'Not provided';
  infoUsername.textContent = `@${user.username || 'unknown'}`;
  infoEmail.textContent = user.email || '--';
  infoId.textContent = user.id ? `usr_${user.id}` : '--';
  statRole.textContent = user.is_superuser ? 'Admin' : 'Standard User';
}

// Initial populate from cached or resolved user
populateUserData(currentUser);

// Re-verify with backend to update any live state changes
session.checkSession().then(liveUser => {
  if (liveUser) populateUserData(liveUser);
});

// Logout handler
sidebarLogoutBtn.addEventListener('click', () => {
  session.logout();
});

// Session diagnostic button
refreshSessionBtn.addEventListener('click', async () => {
  refreshSessionBtn.disabled = true;
  refreshSessionBtn.textContent = 'Checking...';

  const user = await session.checkSession();
  refreshSessionBtn.disabled = false;
  refreshSessionBtn.textContent = 'Check Session Status';

  if (user) {
    Toast.success('Session verified: Connected to backend.');
    populateUserData(user);
  } else {
    Toast.error('Session verification failed. Please log in again.');
  }
});
