const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

let isRefreshing = false;
let refreshPromise: Promise<string | null> | null = null;

async function executeTokenRefresh(): Promise<string | null> {
  const refreshToken = typeof window !== 'undefined' ? localStorage.getItem('talentai_auth_refresh_token') : null;
  if (!refreshToken) return null;

  try {
    const res = await fetch(`${API_URL}/api/v1/auth/refresh`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });

    if (!res.ok) {
      throw new Error('Refresh token invalid or expired');
    }

    const body = await res.json();
    const userSession = {
      id: body.user.id,
      email: body.user.email,
      role: body.user.role,
      name: body.user.full_name,
      accountState: body.user.is_verified ? 'Active' : 'EmailNotVerified',
      twoFactorEnabled: false,
      lastLogin: new Date().toISOString(),
      lastDevice: 'Chrome (Windows)',
      trustedDevices: [],
    };

    const token = body.tokens.access_token;

    if (typeof window !== 'undefined') {
      localStorage.setItem('talentai_auth_user', JSON.stringify(userSession));
      localStorage.setItem('talentai_auth_token', token);
      localStorage.setItem('talentai_auth_refresh_token', body.tokens.refresh_token);
      // Dispatch event to notify AuthProvider & useAuth instances
      window.dispatchEvent(new Event('auth-state-changed'));
    }

    return token;
  } catch (err) {
    if (typeof window !== 'undefined') {
      localStorage.removeItem('talentai_auth_token');
      localStorage.removeItem('talentai_auth_refresh_token');
      localStorage.removeItem('talentai_auth_user');
      window.dispatchEvent(new Event('auth-state-changed'));
    }
    return null;
  }
}

async function request(path: string, options: RequestInit = {}, retryCount = 0): Promise<Response> {
  const token = typeof window !== 'undefined' ? localStorage.getItem('talentai_auth_token') : null;
  
  const headers: Record<string, string> = {
    'Accept': 'application/json',
    ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
  };

  // Only set Content-Type if it is not FormData (let the browser generate the multipart boundary)
  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  // Merge any custom headers passed in options
  if (options.headers) {
    Object.assign(headers, options.headers);
  }

  const url = path.startsWith('http') ? path : `${API_URL}${path}`;
  const res = await fetch(url, { ...options, headers });

  if (res.status === 401 && retryCount === 0) {
    if (!isRefreshing) {
      isRefreshing = true;
      refreshPromise = executeTokenRefresh().finally(() => {
        isRefreshing = false;
        refreshPromise = null;
      });
    }

    const newToken = await refreshPromise;
    if (newToken) {
      // Retry once with the new access token
      const retryHeaders = {
        ...headers,
        'Authorization': `Bearer ${newToken}`,
      };
      return fetch(url, { ...options, headers: retryHeaders });
    } else {
      // Refresh failed, redirect to login page
      if (typeof window !== 'undefined') {
        const isAuthPage = window.location.pathname.startsWith('/login') || window.location.pathname.startsWith('/register');
        if (!isAuthPage) {
          window.location.href = '/login';
        }
      }
    }
  }

  return res;
}

export const apiClient = {
  get: (path: string, options?: RequestInit) => request(path, { ...options, method: 'GET' }),
  post: (path: string, body?: any, options?: RequestInit) => request(path, {
    ...options,
    method: 'POST',
    body: (body instanceof FormData) ? body : (body ? JSON.stringify(body) : undefined),
  }),
  put: (path: string, body?: any, options?: RequestInit) => request(path, {
    ...options,
    method: 'PUT',
    body: (body instanceof FormData) ? body : (body ? JSON.stringify(body) : undefined),
  }),
  patch: (path: string, body?: any, options?: RequestInit) => request(path, {
    ...options,
    method: 'PATCH',
    body: (body instanceof FormData) ? body : (body ? JSON.stringify(body) : undefined),
  }),
  delete: (path: string, options?: RequestInit) => request(path, { ...options, method: 'DELETE' }),
};
