/**
 * Profile Page Controller
 * Handles user profile updates and secure password changes.
 */

import { Validators } from '../utils/validators.js';
import { Toast, setFieldError, clearFieldError, renderAlert } from '../components/notifications.js';
import { api } from '../api/client.js';
import { session } from '../auth/session.js';

// Enforce authentication guard
const currentUser = await session.requireAuth('login.html');

// DOM Elements - Profile Info Form
const profileForm = document.getElementById('profile-form');
const fullNameInput = document.getElementById('profile-full-name');
const fullNameError = document.getElementById('profile-name-error');
const usernameInput = document.getElementById('profile-username');
const usernameError = document.getElementById('profile-username-error');
const emailInput = document.getElementById('profile-email');
const profileAlert = document.getElementById('profile-alert');
const profileSaveBtn = document.getElementById('profile-save-btn');
const profileSpinner = document.getElementById('profile-spinner');
const topbarUserName = document.getElementById('topbar-user-name');

// DOM Elements - Password Change Form
const passwordForm = document.getElementById('change-password-form');
const currentPasswordInput = document.getElementById('current-password');
const currentPasswordError = document.getElementById('current-password-error');
const newPasswordInput = document.getElementById('new-password');
const newPasswordError = document.getElementById('new-password-error');
const confirmNewPasswordInput = document.getElementById('confirm-new-password');
const confirmNewPasswordError = document.getElementById('confirm-new-password-error');
const newPasswordStrength = document.getElementById('new-password-strength');
const seg1 = document.getElementById('pwd-seg-1');
const seg2 = document.getElementById('pwd-seg-2');
const seg3 = document.getElementById('pwd-seg-3');
const seg4 = document.getElementById('pwd-seg-4');
const segments = [seg1, seg2, seg3, seg4];

const passwordAlert = document.getElementById('password-alert');
const passwordSaveBtn = document.getElementById('password-save-btn');
const passwordSpinner = document.getElementById('password-spinner');
const sidebarLogoutBtn = document.getElementById('sidebar-logout-btn');

// Populate existing data
function populateFields(user) {
  if (!user) return;
  topbarUserName.textContent = user.full_name || user.username || 'User';
  fullNameInput.value = user.full_name || '';
  usernameInput.value = user.username || '';
  emailInput.value = user.email || '';
}

populateFields(currentUser);

// Re-verify with backend
session.checkSession().then(liveUser => {
  if (liveUser) populateFields(liveUser);
});

// Logout
sidebarLogoutBtn.addEventListener('click', () => session.logout());

// --- 1. Profile Update Handler ---
profileForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  renderAlert(profileAlert, null);

  const fullName = fullNameInput.value.trim();
  const username = usernameInput.value.trim();

  let hasError = false;
  if (!fullName) {
    setFieldError(fullNameInput, fullNameError, 'Full name cannot be empty.');
    hasError = true;
  } else {
    clearFieldError(fullNameInput, fullNameError);
  }

  if (!username) {
    setFieldError(usernameInput, usernameError, 'Username cannot be empty.');
    hasError = true;
  } else if (!Validators.isValidUsername(username)) {
    setFieldError(usernameInput, usernameError, '3-30 chars: letters, numbers, and underscores.');
    hasError = true;
  } else {
    clearFieldError(usernameInput, usernameError);
  }

  if (hasError) return;

  profileSaveBtn.classList.add('is-loading');
  profileSaveBtn.disabled = true;
  profileSpinner.style.display = 'block';

  try {
    const updated = await api.put('/users/me', { full_name: fullName, username });
    session._saveCachedUser(updated);
    populateFields(updated);
    renderAlert(profileAlert, 'Profile updated successfully.', 'success');
    Toast.success('Profile saved.');
  } catch (err) {
    renderAlert(profileAlert, err.message, 'danger');
    Toast.error(err.message);
  } finally {
    profileSaveBtn.classList.remove('is-loading');
    profileSaveBtn.disabled = false;
    profileSpinner.style.display = 'none';
  }
});

// --- 2. Password Strength Dynamic Update ---
newPasswordInput.addEventListener('input', () => {
  const val = newPasswordInput.value;
  segments.forEach(s => s.className = 'strength-segment');

  if (!val) {
    newPasswordStrength.textContent = 'Enter new password';
    return;
  }

  const result = Validators.checkPasswordStrength(val);
  newPasswordStrength.textContent = `Strength: ${result.label}`;

  if (result.score === 1) seg1.classList.add('active-weak');
  else if (result.score === 2) { seg1.classList.add('active-fair'); seg2.classList.add('active-fair'); }
  else if (result.score === 3) { seg1.classList.add('active-good'); seg2.classList.add('active-good'); seg3.classList.add('active-good'); }
  else if (result.score >= 4) segments.forEach(s => s.classList.add('active-strong'));
});

// --- 3. Password Change Handler ---
passwordForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  renderAlert(passwordAlert, null);

  const currentPassword = currentPasswordInput.value;
  const newPassword = newPasswordInput.value;
  const confirmNew = confirmNewPasswordInput.value;

  let hasError = false;
  if (!currentPassword) {
    setFieldError(currentPasswordInput, currentPasswordError, 'Current password is required.');
    hasError = true;
  } else {
    clearFieldError(currentPasswordInput, currentPasswordError);
  }

  const strength = Validators.checkPasswordStrength(newPassword);
  if (!newPassword || newPassword.length < 8) {
    setFieldError(newPasswordInput, newPasswordError, 'New password must be at least 8 characters.');
    hasError = true;
  } else if (!strength.isStrong) {
    setFieldError(newPasswordInput, newPasswordError, strength.errors[0] || 'Password is too weak.');
    hasError = true;
  } else {
    clearFieldError(newPasswordInput, newPasswordError);
  }

  if (!confirmNew || newPassword !== confirmNew) {
    setFieldError(confirmNewPasswordInput, confirmNewPasswordError, 'New passwords do not match.');
    hasError = true;
  } else {
    clearFieldError(confirmNewPasswordInput, confirmNewPasswordError);
  }

  if (hasError) return;

  passwordSaveBtn.classList.add('is-loading');
  passwordSaveBtn.disabled = true;
  passwordSpinner.style.display = 'block';

  try {
    await api.post('/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword
    });

    renderAlert(passwordAlert, 'Password updated successfully. Please use your new password next time.', 'success');
    Toast.success('Password updated.');
    passwordForm.reset();
    segments.forEach(s => s.className = 'strength-segment');
    newPasswordStrength.textContent = 'Enter new password';
  } catch (err) {
    renderAlert(passwordAlert, err.message, 'danger');
    Toast.error(err.message);
  } finally {
    passwordSaveBtn.classList.remove('is-loading');
    passwordSaveBtn.disabled = false;
    passwordSpinner.style.display = 'none';
  }
});
