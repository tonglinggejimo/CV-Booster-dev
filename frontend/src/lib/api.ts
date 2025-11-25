export type RequestOptions = {
  method?: string
  body?: any
  token?: string
}

const API_BASE = import.meta.env.VITE_API_BASE || ''

export async function api(path: string, options: RequestOptions = {}) {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (options.token) headers['Authorization'] = `Bearer ${options.token}`
  const res = await fetch(`${API_BASE}${path}`, {
    method: options.method || 'GET',
    headers,
    body: options.body ? JSON.stringify(options.body) : undefined,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`API ${res.status}: ${text}`)
  }
  return res.json()
}

export async function login(email: string, password: string) {
  const form = new URLSearchParams()
  form.append('username', email)
  form.append('password', password)
  form.append('grant_type', 'password')
  const res = await fetch('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: form,
  })
  if (!res.ok) throw new Error('登录失败')
  return res.json()
}

export async function register(payload: { email: string; password: string; name?: string }) {
  return api('/api/auth/register', { method: 'POST', body: payload })
}

export async function getMe(token: string) {
  return api('/api/user/me', { token })
}

export async function listProfiles(token: string) {
  return api('/api/resume/profiles', { token })
}

export async function createProfile(payload: any, token: string) {
  return api('/api/resume/profiles', { method: 'POST', body: payload, token })
}

export async function deleteProfile(profileId: string, token: string) {
  return api(`/api/resume/profiles/${profileId}`, { method: 'DELETE', token })
}

export async function getProfile(profileId: string, token: string) {
  return api(`/api/resume/profiles/${profileId}`, { token })
}

export async function intake(payload: any, token: string) {
  return api('/api/resume/intake', { method: 'POST', body: payload, token })
}

export async function commitSession(sessionId: string, token: string) {
  return api(`/api/resume/session/${sessionId}/commit`, { method: 'POST', token })
}

export async function answerSession(payload: any, token: string) {
  return api('/api/resume/answer', { method: 'POST', body: payload, token })
}

export async function listTemplates(token: string) {
  return api('/api/templates/list', { token })
}

export async function generateDoc(payload: any, token: string) {
  return api('/api/resume/generate', { method: 'POST', body: payload, token })
}

export async function getDocsForProfile(profileId: string, token: string) {
  return api(`/api/resume/profiles/${profileId}/docs`, { token })
}
