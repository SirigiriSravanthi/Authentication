/**
 * UI Notifications & Alert Utilities
 * Provides non-blocking floating toast notifications and inline form error helpers.
 */

class ToastManager {
  constructor() {
    this.container = null;
    this._initContainer();
  }

  _initContainer() {
    let existing = document.querySelector('.toast-container');
    if (!existing) {
      existing = document.createElement('div');
      existing.className = 'toast-container';
      existing.setAttribute('aria-live', 'polite');
      existing.setAttribute('aria-atomic', 'true');
      document.body.appendChild(existing);
    }
    this.container = existing;
  }

  /**
   * Display a floating toast message
   * @param {string} message - Message text
   * @param {'success'|'error'|'info'} type - Type of toast
   * @param {number} duration - Milliseconds to show (default: 4000)
   */
  show(message, type = 'info', duration = 4000) {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.setAttribute('role', 'alert');

    // Icon SVGs
    let iconSvg = '';
    if (type === 'success') {
      iconSvg = '<svg width="18" height="18" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/></svg>';
    } else if (type === 'error') {
      iconSvg = '<svg width="18" height="18" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/></svg>';
    } else {
      iconSvg = '<svg width="18" height="18" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clip-rule="evenodd"/></svg>';
    }

    toast.innerHTML = `
      <span style="display:flex; flex-shrink:0;">${iconSvg}</span>
      <span style="flex:1;">${message}</span>
    `;

    this.container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100%)';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  }

  success(msg, duration) { this.show(msg, 'success', duration); }
  error(msg, duration)   { this.show(msg, 'error', duration); }
  info(msg, duration)    { this.show(msg, 'info', duration); }
}

export const Toast = new ToastManager();

/**
 * Sets an inline error on an input field and displays the message below it
 */
export function setFieldError(inputEl, errorEl, message) {
  if (!inputEl) return;
  inputEl.classList.remove('is-valid');
  inputEl.classList.add('is-invalid');
  inputEl.setAttribute('aria-invalid', 'true');
  if (errorEl) {
    errorEl.textContent = message;
    errorEl.style.opacity = '1';
  }
}

/**
 * Clears an inline error and marks input as valid
 */
export function clearFieldError(inputEl, errorEl) {
  if (!inputEl) return;
  inputEl.classList.remove('is-invalid');
  inputEl.classList.add('is-valid');
  inputEl.removeAttribute('aria-invalid');
  if (errorEl) {
    errorEl.textContent = '';
    errorEl.style.opacity = '0';
  }
}

/**
 * Renders a banner alert inside a specified container
 */
export function renderAlert(containerEl, message, type = 'danger') {
  if (!containerEl) return;
  if (!message) {
    containerEl.innerHTML = '';
    containerEl.style.display = 'none';
    return;
  }
  containerEl.className = `alert alert-${type}`;
  containerEl.innerHTML = `
    <svg class="alert-icon" viewBox="0 0 20 20" fill="currentColor">
      <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>
    </svg>
    <div>${message}</div>
  `;
  containerEl.style.display = 'flex';
}
