const API_BASE = (import.meta.env.VITE_PLATFORM_ADMIN_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
const ROOT = '/api/v1/platform-admin';

async function request(path, { method = 'GET', token, body } = {}) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (token) headers.Authorization = `Bearer ${token}`;
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error(`Cannot reach the backend at ${API_BASE}. Check that FastAPI is running.`);
  }
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(payload.detail || `Request failed (${response.status})`);
    error.status = response.status;
    throw error;
  }
  return payload;
}

export const api = {
  login: (email_or_phone, password) => request(`${ROOT}/auth/login`, { method: 'POST', body: { email_or_phone, password } }),
  me: (token) => request(`${ROOT}/auth/me`, { token }),
  logout: (token) => request(`${ROOT}/auth/logout`, { method: 'POST', token }),
  changePassword: (token, current_password, new_password) => request(`${ROOT}/auth/change-password`, { method: 'POST', token, body: { current_password, new_password } }),
  requestPasswordReset: (email) => request(`${ROOT}/auth/forgot-password/request-otp`, { method: 'POST', body: { email } }),
  resetPassword: (email, otp, new_password) => request(`${ROOT}/auth/forgot-password/reset`, { method: 'POST', body: { email, otp, new_password } }),
  health: () => request('/api/health'),
  accessCheck: (token) => request(`${ROOT}/access-check`, { token }),
  employees: (token, offset = 0, limit = 50) => request(`${ROOT}/employees?offset=${offset}&limit=${limit}`, { token }),
  createEmployee: (token, body) => request(`${ROOT}/employees`, { method: 'POST', token, body }),
  updateEmployee: (token, userId, body) => request(`${ROOT}/employees/${userId}`, { method: 'PATCH', token, body }),
  replaceEmployeeRoles: (token, userId, role_names) => request(`${ROOT}/employees/${userId}/roles`, { method: 'PUT', token, body: { role_names } }),
  roles: (token) => request(`${ROOT}/roles`, { token }),
  createRole: (token, body) => request(`${ROOT}/roles`, { method: 'POST', token, body }),
  setRoleStatus: (token, roleId, is_active) => request(`${ROOT}/roles/${roleId}/status`, { method: 'PATCH', token, body: { is_active } }),
  replaceRolePermissions: (token, roleId, permission_codes) => request(`${ROOT}/roles/${roleId}/permissions`, { method: 'PUT', token, body: { permission_codes } }),
  permissions: (token) => request(`${ROOT}/permissions`, { token }),
  createPermission: (token, body) => request(`${ROOT}/permissions`, { method: 'POST', token, body }),
};
