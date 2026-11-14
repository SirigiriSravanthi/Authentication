/**
 * Login Page Controller
 * Handles credentials submission, password visibility, parameter-based notifications,
 * and redirection to the authenticated dashboard.
 */

import { Toast, setFieldError, clearFieldError, renderAlert } from '../components/notifications.js';
import { api, ApiError } from '../api/client.js';
import { session } from '../auth/session.js';

// Redirect if already authenticated
session.requireGuest();

// DOM Element References
const form = document.getElementById('login-form');
const identityInput = document.getElementById('identity');
const identityError = document.getElementById('identity-error');

const passwordInput = document.getElementById('password');
const passwordError = document.getElementById('password-error');
const togglePasswordBtn = document.getElementById('toggle-password');

const rememberMeCheckbox = document.getElementById('remember-me');
const submitBtn = document.getElementById('submit-btn');
const btnSpinner = document.getElementById('btn-spinner');
const alertContainer = document.getElementById('login-alert');

// --- 1. Check URL Parameters for Feedback ---
const urlParams = new URLSearchParams(window.location.search);
if (urlParams.get('registered') === 'true') {
  renderAlert(alertContainer, 'Account created successfully! Please sign in with your credentials.', 'success');
} else if (urlParams.get('status') === 'logged_out') {
  renderAlert(alertContainer, 'You have been safely signed out.', 'info');
} else if (urlParams.get('reason') === 'unauthorized') {
  renderAlert(alertContainer, 'Please sign in to access that page.', 'warning');
} else if (urlParams.get('reason') === 'session_expired') {
  renderAlert(alertContainer, 'Your session expired. Please sign in again.', 'warning');
}

// --- 2. Password Visibility Toggle ---
togglePasswordBtn.addEventListener('click', () => {
  const isPassword = passwordInput.type === 'password';
  passwordInput.type = isPassword ? 'text' : 'password';
  const eyeIcon = togglePasswordBtn.querySelector('.eye-icon');
  if (eyeIcon) {
    eyeIcon.innerHTML = isPassword
      ? '<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path><line x1="1" y1="1" x2="23" y2="23"></line>'
      : '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle>';
  }
});

// --- 3. Field Validations ---
function validateIdentity() {
  const val = identityInput.value.trim();
  if (!val) {
    setFieldError(identityInput, identityError, 'Please enter your email or username.');
    return false;
  }
  clearFieldError(identityInput, identityError);
  return true;
}

function validatePassword() {
  const val = passwordInput.value;
  if (!val) {
    setFieldError(passwordInput, passwordError, 'Password is required.');
    return false;
  }
  clearFieldError(passwordInput, passwordError);
  return true;
}

identityInput.addEventListener('blur', validateIdentity);
passwordInput.addEventListener('blur', validatePassword);

// --- 4. Form Submit Handler ---
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  renderAlert(alertContainer, null);

  const isIdentityValid = validateIdentity();
  const isPasswordValid = validatePassword();
  if (!isIdentityValid || !isPasswordValid) return;

  // Set loading state
  submitBtn.classList.add('is-loading');
  submitBtn.disabled = true;
  btnSpinner.style.display = 'block';

  const payload = {
    identity: identityInput.value.trim(),
    password: passwordInput.value,
    remember_me: rememberMeCheckbox.checked
  };

  try {
    const data = await api.post('/auth/login', payload);

    // Save user info in session cache
    if (data && data.user) {
      session._saveCachedUser(data.user);
    }

    Toast.success('Login successful! Redirecting...');
    setTimeout(() => {
      window.location.href = 'dashboard.html';
    }, 600);

  } catch (err) {
    submitBtn.classList.remove('is-loading');
    submitBtn.disabled = false;
    btnSpinner.style.display = 'none';

    renderAlert(alertContainer, err.message, 'danger');
    Toast.error(err.message);
  }
});
