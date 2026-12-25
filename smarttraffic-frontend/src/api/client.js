export class ApiError extends Error {
  constructor(status, code) {
    super(code || `HTTP ${status}`);
    this.status = status;
    this.code = code;
  }
}

export async function request(path, { signal, body, csrf, method = 'GET' } = {}) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (csrf) headers['X-CSRFToken'] = csrf;
  const response = await fetch('/api/' + path, {
    method, headers, credentials: 'same-origin', cache: 'no-store',
    signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(10000)]) : AbortSignal.timeout(10000),
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json().catch(() => null);
  if (!response.ok || data?.ok !== true) throw new ApiError(response.status, data?.error);
  return data;
}

async function sessionPost(action, body) {
  const { csrf_token } = await request('auth/csrf/');
  return request(`auth/${action}/`, { method: 'POST', csrf: csrf_token, body });
}

export const session = {
  current: signal => request('auth/saya/', { signal }),
  login: (username, password) => sessionPost('login', { username, password }),
  logout: () => sessionPost('logout'),
};
