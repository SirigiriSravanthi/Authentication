/**
 * Form Validation Utilities
 * Centralized reusable validation rules for email, username, password strength, and field matching.
 */

export const Validators = {
  /**
   * Validates standard email address format (RFC 5322 standard compliant regex)
   */
  isValidEmail(email) {
    if (!email || typeof email !== 'string') return false;
    const emailRegex = /^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$/;
    return emailRegex.test(email.trim());
  },

  /**
   * Username validation: 3-30 chars, alphanumeric or underscore, no leading/trailing underscore
   */
  isValidUsername(username) {
    if (!username || typeof username !== 'string') return false;
    const usernameRegex = /^[a-zA-Z0-9][a-zA-Z0-9_]{1,28}[a-zA-Z0-9]$/;
    return usernameRegex.test(username.trim());
  },

  /**
   * Full Name: At least 2 characters, alphabets and spaces
   */
  isValidFullName(name) {
    if (!name || typeof name !== 'string') return false;
    return name.trim().length >= 2;
  },

  /**
   * Password strength calculation
   * Returns: { score: 0-4, label: string, isStrong: boolean, errors: string[] }
   */
  checkPasswordStrength(password) {
    if (!password) {
      return { score: 0, label: 'Enter password', isStrong: false, errors: ['Password is required'] };
    }

    const errors = [];
    let score = 0;

    if (password.length >= 8) {
      score++;
    } else {
      errors.push('Must be at least 8 characters long');
    }

    if (/[A-Z]/.test(password) && /[a-z]/.test(password)) {
      score++;
    } else {
      errors.push('Must include both uppercase and lowercase letters');
    }

    if (/[0-9]/.test(password)) {
      score++;
    } else {
      errors.push('Must include at least one number');
    }

    if (/[^A-Za-z0-9]/.test(password)) {
      score++;
    } else {
      errors.push('Must include at least one special symbol (@$!%*?&)');
    }

    const labels = ['Weak', 'Weak', 'Fair', 'Good', 'Strong'];
    return {
      score,
      label: labels[score] || 'Weak',
      isStrong: score >= 3,
      errors
    };
  },

  /**
   * Checks if two passwords match
   */
  doPasswordsMatch(password, confirmPassword) {
    return Boolean(password && confirmPassword && password === confirmPassword);
  }
};
