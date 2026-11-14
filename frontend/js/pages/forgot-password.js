/**
 * Forgot Password Page Controller
 * Handles email validation and triggers password reset request.
 */

import { Validators } from '../utils/validators.js';
import { Toast, setFieldError, clearFieldError, renderAlert } from '../components/notifications.js';
import { api, ApiError } from '../api/client.js';

const form = document.getElementById('forgot-password-form');
const emailInput = document.getElementById('reset-email');
const emailError = document.getElementById('reset-email-error');
const submitBtn = document.getElementById('submit-btn');
const btnSpinner = document.getElementById('btn-spinner');
const alertContainer = document.getElementById('reset-alert');

function validateEmail() {
  const val = emailInput.value.trim();
  if (!val) {
    setFieldError(emailInput, emailError, 'Email address is required.');
    return false;
  }
  if (!Validators.isValidEmail(val)) {
    setFieldError(emailInput, emailError, 'Please enter a valid email address.');
    return false;
  }
  clearFieldError(emailInput, emailError);
  return true;
}

emailInput.addEventListener('blur', validateEmail);

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  renderAlert(alertContainer, null);

  if (!validateEmail()) return;

  submitBtn.classList.add('is-loading');
  submitBtn.disabled = true;
  btnSpinner.style.display = 'block';

  try {
    await api.post('/auth/forgot-password', {
      email: emailInput.value.trim()
    });

    renderAlert(
      alertContainer,
      'If an account exists for this email, password reset instructions have been sent.',
      'success'
    );
    Toast.success('Password reset email dispatched.');
    emailInput.value = '';

  } catch (err) {
    renderAlert(alertContainer, err.message, 'danger');
    Toast.error(err.message);
  } finally {
    submitBtn.classList.remove('is-loading');
    submitBtn.disabled = false;
    btnSpinner.style.display = 'none';
  }
});
