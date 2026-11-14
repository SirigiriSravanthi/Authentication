/**
 * Signup Page Controller
 * Manages client-side validation, password toggling, strength calculation,
 * and registration API dispatch.
 */

import { Validators } from '../utils/validators.js';
import { Toast, setFieldError, clearFieldError, renderAlert } from '../components/notifications.js';
import { api, ApiError } from '../api/client.js';
import { session } from '../auth/session.js';

// Redirect if already authenticated
session.requireGuest();

// DOM Element References
const form = document.getElementById('signup-form');
const fullNameInput = document.getElementById('full-name');
const fullNameError = document.getElementById('full-name-error');

const usernameInput = document.getElementById('username');
const usernameError = document.getElementById('username-error');

const emailInput = document.getElementById('email');
const emailError = document.getElementById('email-error');

const passwordInput = document.getElementById('password');
const passwordError = document.getElementById('password-error');
const togglePasswordBtn = document.getElementById('toggle-password');

const confirmPasswordInput = document.getElementById('confirm-password');
const confirmPasswordError = document.getElementById('confirm-password-error');
const toggleConfirmBtn = document.getElementById('toggle-confirm-password');

const strengthLabel = document.getElementById('strength-label');
const seg1 = document.getElementById('seg-1');
const seg2 = document.getElementById('seg-2');
const seg3 = document.getElementById('seg-3');
const seg4 = document.getElementById('seg-4');
const segments = [seg1, seg2, seg3, seg4];

const submitBtn = document.getElementById('submit-btn');
const btnSpinner = document.getElementById('btn-spinner');
const alertContainer = document.getElementById('signup-alert');

// --- 1. Password Visibility Toggle Helpers ---
function setupPasswordToggle(inputEl, buttonEl) {
  buttonEl.addEventListener('click', () => {
    const isPassword = inputEl.type === 'password';
    inputEl.type = isPassword ? 'text' : 'password';
    const eyeIcon = buttonEl.querySelector('.eye-icon');
    if (eyeIcon) {
      eyeIcon.innerHTML = isPassword
        ? '<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path><line x1="1" y1="1" x2="23" y2="23"></line>'
        : '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle>';
    }
  });
}

setupPasswordToggle(passwordInput, togglePasswordBtn);
setupPasswordToggle(confirmPasswordInput, toggleConfirmBtn);

// --- 2. Password Strength Meter Update ---
function updateStrengthMeter(password) {
  const result = Validators.checkPasswordStrength(password);
  segments.forEach(seg => seg.className = 'strength-segment');

  if (!password) {
    strengthLabel.textContent = 'Password strength: Required';
    return result;
  }

  strengthLabel.textContent = `Password strength: ${result.label}`;

  if (result.score === 1) {
    seg1.classList.add('active-weak');
  } else if (result.score === 2) {
    seg1.classList.add('active-fair');
    seg2.classList.add('active-fair');
  } else if (result.score === 3) {
    seg1.classList.add('active-good');
    seg2.classList.add('active-good');
    seg3.classList.add('active-good');
  } else if (result.score >= 4) {
    segments.forEach(seg => seg.classList.add('active-strong'));
  }

  return result;
}

// --- 3. Field Validation Functions ---
function validateFullName() {
  const value = fullNameInput.value.trim();
  if (!value) {
    setFieldError(fullNameInput, fullNameError, 'Full name is required.');
    return false;
  }
  if (!Validators.isValidFullName(value)) {
    setFieldError(fullNameInput, fullNameError, 'Full name must be at least 2 characters.');
    return false;
  }
  clearFieldError(fullNameInput, fullNameError);
  return true;
}

function validateUsername() {
  const value = usernameInput.value.trim();
  if (!value) {
    setFieldError(usernameInput, usernameError, 'Username is required.');
    return false;
  }
  if (!Validators.isValidUsername(value)) {
    setFieldError(usernameInput, usernameError, '3-30 characters: letters, numbers, and underscores only.');
    return false;
  }
  clearFieldError(usernameInput, usernameError);
  return true;
}

function validateEmail() {
  const value = emailInput.value.trim();
  if (!value) {
    setFieldError(emailInput, emailError, 'Email address is required.');
    return false;
  }
  if (!Validators.isValidEmail(value)) {
    setFieldError(emailInput, emailError, 'Please enter a valid email address.');
    return false;
  }
  clearFieldError(emailInput, emailError);
  return true;
}

function validatePassword() {
  const value = passwordInput.value;
  const strength = updateStrengthMeter(value);

  if (!value) {
    setFieldError(passwordInput, passwordError, 'Password is required.');
    return false;
  }
  if (value.length < 8) {
    setFieldError(passwordInput, passwordError, 'Password must be at least 8 characters long.');
    return false;
  }
  if (!strength.isStrong) {
    setFieldError(passwordInput, passwordError, strength.errors[0] || 'Password is too weak.');
    return false;
  }
  clearFieldError(passwordInput, passwordError);
  return true;
}

function validateConfirmPassword() {
  const password = passwordInput.value;
  const confirm = confirmPasswordInput.value;

  if (!confirm) {
    setFieldError(confirmPasswordInput, confirmPasswordError, 'Please confirm your password.');
    return false;
  }
  if (!Validators.doPasswordsMatch(password, confirm)) {
    setFieldError(confirmPasswordInput, confirmPasswordError, 'Passwords do not match.');
    return false;
  }
  clearFieldError(confirmPasswordInput, confirmPasswordError);
  return true;
}

// Attach live listeners
fullNameInput.addEventListener('blur', validateFullName);
usernameInput.addEventListener('blur', validateUsername);
emailInput.addEventListener('blur', validateEmail);

passwordInput.addEventListener('input', () => {
  updateStrengthMeter(passwordInput.value);
  if (confirmPasswordInput.value) validateConfirmPassword();
});
passwordInput.addEventListener('blur', validatePassword);

confirmPasswordInput.addEventListener('input', validateConfirmPassword);
confirmPasswordInput.addEventListener('blur', validateConfirmPassword);

// --- 4. Form Submission Handling ---
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  renderAlert(alertContainer, null);

  // Validate all fields
  const isFullNameValid = validateFullName();
  const isUsernameValid = validateUsername();
  const isEmailValid = validateEmail();
  const isPasswordValid = validatePassword();
  const isConfirmValid = validateConfirmPassword();

  if (!isFullNameValid || !isUsernameValid || !isEmailValid || !isPasswordValid || !isConfirmValid) {
    return;
  }

  // Set loading state
  submitBtn.classList.add('is-loading');
  submitBtn.disabled = true;
  btnSpinner.style.display = 'block';

  const payload = {
    full_name: fullNameInput.value.trim(),
    username: usernameInput.value.trim(),
    email: emailInput.value.trim(),
    password: passwordInput.value
  };

  try {
    await api.post('/auth/register', payload);

    Toast.success('Account created successfully! Redirecting to login...');
    renderAlert(alertContainer, 'Account created successfully! Please wait while we redirect you to login...', 'success');

    setTimeout(() => {
      window.location.href = 'login.html?registered=true';
    }, 1200);

  } catch (err) {
    submitBtn.classList.remove('is-loading');
    submitBtn.disabled = false;
    btnSpinner.style.display = 'none';

    renderAlert(alertContainer, err.message, 'danger');
    Toast.error(err.message);
  }
});
