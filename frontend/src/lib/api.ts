const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = localStorage.getItem('ff_access_token');
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> || {}),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && localStorage.getItem('ff_refresh_token')) {
    const refreshed = await tryRefreshToken();
    if (refreshed) {
      headers['Authorization'] = `Bearer ${localStorage.getItem('ff_access_token')}`;
      const retry = await fetch(`${API_BASE}${path}`, { ...options, headers });
      if (!retry.ok) {
        const errData = await retry.json().catch(() => ({}));
        throw new ApiError(errData.detail || 'Request failed', retry.status);
      }
      return retry.json();
    }
  }

  if (!res.ok) {
    const errData = await res.json().catch(() => ({}));
    throw new ApiError(errData.detail || `HTTP ${res.status}`, res.status);
  }
  return res.json();
}

async function tryRefreshToken(): Promise<boolean> {
  const refresh = localStorage.getItem('ff_refresh_token');
  if (!refresh) return false;
  try {
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refresh }),
    });
    if (!res.ok) {
      localStorage.removeItem('ff_access_token');
      localStorage.removeItem('ff_refresh_token');
      return false;
    }
    const data = await res.json();
    localStorage.setItem('ff_access_token', data.access_token);
    localStorage.setItem('ff_refresh_token', data.refresh_token);
    return true;
  } catch {
    return false;
  }
}
