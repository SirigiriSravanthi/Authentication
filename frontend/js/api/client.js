/**
 * Centralized API Client
 * Wraps window.fetch to handle baseUrl, headers, HTTP-only cookie credentials,
 * unified error extraction, and transparent token refresh retries.
 */

const defaultHost = (typeof window !== 'undefined' && window.location.hostname) ? window.location.hostname : 'localhost';
const API_BASE_URL = window.API_BASE_URL || `http://${defaultHost}:8000/api/v1`;

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

class ApiClient {
  constructor(baseUrl = API_BASE_URL) {
    this.baseUrl = baseUrl;
    this._isRefreshing = false;
  }

  /**
   * Internal core fetch request wrapper with automatic 401 token refresh retry
   */
  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;

    const defaultHeaders = {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      'X-Requested-With': 'XMLHttpRequest' // Helps CSRF defense
    };

    const config = {
      ...options,
      headers: {
        ...defaultHeaders,
        ...(options.headers || {})
      },
      // Essential: sends and receives HttpOnly cookies
      credentials: 'include'
    };

    if (config.body && typeof config.body === 'object') {
      config.body = JSON.stringify(config.body);
    }

    try {
      const response = await fetch(url, config);

      // Handle 401 Unauthorized with Transparent Token Refresh Retry
      const isAuthEndpoint = endpoint.includes('/auth/login') ||
                             endpoint.includes('/auth/register') ||
                             endpoint.includes('/auth/refresh');

      if (response.status === 401 && !options._isRetry && !isAuthEndpoint) {
        try {
          // Attempt silent token rotation
          const refreshResp = await fetch(`${this.baseUrl}/auth/refresh`, {
            method: 'POST',
            credentials: 'include',
            headers: defaultHeaders
          });

          if (refreshResp.ok) {
            // Token refreshed: retry the original request with _isRetry flag
            return await this.request(endpoint, { ...options, _isRetry: true });
          } else {
            // Refresh token expired or revoked: clear local user cache
            localStorage.removeItem('auth_user_cache');
          }
        } catch {
          localStorage.removeItem('auth_user_cache');
        }
      }

      // Parse JSON response if present
      let data = null;
      const contentType = response.headers.get('content-type');
      if (contentType && contentType.includes('application/json')) {
        data = await response.json();
      }

      if (!response.ok) {
        let errorMsg = 'An unexpected error occurred. Please try again.';
        if (data) {
          if (typeof data.detail === 'string') {
            errorMsg = data.detail;
          } else if (Array.isArray(data.detail) && data.detail.length > 0) {
            errorMsg = data.detail.map(d => d.msg || d.message || d.field).join(', ');
          } else if (data.message) {
            errorMsg = data.message;
          }
        }
        throw new ApiError(errorMsg, response.status, data);
      }

      return data;
    } catch (err) {
      if (err instanceof ApiError) {
        throw err;
      }
      // Network failure or backend down
      throw new ApiError(
        'Unable to connect to the backend server. Please verify FastAPI is running at ' + this.baseUrl,
        0,
        { originalError: err.message }
      );
    }
  }

  get(endpoint, options = {}) {
    return this.request(endpoint, { ...options, method: 'GET' });
  }

  post(endpoint, body, options = {}) {
    return this.request(endpoint, { ...options, method: 'POST', body });
  }

  put(endpoint, body, options = {}) {
    return this.request(endpoint, { ...options, method: 'PUT', body });
  }

  delete(endpoint, options = {}) {
    return this.request(endpoint, { ...options, method: 'DELETE' });
  }
}

export const api = new ApiClient();
