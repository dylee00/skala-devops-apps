// src/services/api.js
// FastAPI 백엔드 통신 서비스
// 기본값은 현재 호스트의 /api 를 사용하고, config.js 또는 Vite env로 재정의할 수 있습니다.

const runtimeConfig = window.__APP_CONFIG__ || {}
const apiBaseUrl = runtimeConfig.API_BASE_URL || import.meta.env.VITE_API_BASE_URL || '/api'
const API_ORIGIN = apiBaseUrl.replace(/\/$/, '')
const HEALTH_URL = `${API_ORIGIN}/health`

async function request(path, options = {}) {
  const url = `${API_ORIGIN}${path}`
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }))
    throw new Error(err.detail || `HTTP ${response.status}`)
  }
  return response.json()
}

// ── 공장/장비 ──────────────────────────────────────────────
export const getFactories = () => request('/factories')

export const getEquipment = (factoryId = null) => {
  const q = factoryId ? `?factory_id=${factoryId}` : ''
  return request(`/equipment${q}`)
}

export const getStats = (factoryId = null) => {
  const q = factoryId ? `?factory_id=${factoryId}` : ''
  return request(`/stats${q}`)
}

export const getDependencies = (factoryId = null) => {
  const q = factoryId ? `?factory_id=${factoryId}` : ''
  return request(`/dependencies${q}`)
}

// ── 이벤트/로그 ────────────────────────────────────────────
export const getLogs = ({ factoryId = null, severity = null, limit = 100 } = {}) => {
  const params = new URLSearchParams()
  if (factoryId) params.set('factory_id', factoryId)
  if (severity) params.set('severity', severity)
  params.set('limit', limit)
  return request(`/logs?${params}`)
}

export const getTickets = ({ status = null } = {}) => {
  const params = new URLSearchParams()
  if (status) params.set('status', status)
  return request(`/tickets?${params}`)
}

export const getChanges = ({ factoryId = null, hours = 720 } = {}) => {
  const params = new URLSearchParams()
  if (factoryId) params.set('factory_id', factoryId)
  params.set('hours', hours)
  return request(`/changes?${params}`)
}

// ── RAG 분석 ───────────────────────────────────────────────
export const ingestData = (force = false) =>
  request('/rag/ingest', {
    method: 'POST',
    body: JSON.stringify({ force }),
  })

export const analyzeEquipment = ({ equipment_id, description = null, top_k = 3 }) =>
  request('/rag/analyze', {
    method: 'POST',
    body: JSON.stringify({ equipment_id, description, top_k }),
  })

export const getKgGraph = () => request('/rag/kg/graph')

export const getRagStatus = () => request('/rag/status')

// ── Triage Inbox (S4 상관분석) ─────────────────────────────
export const correlate = ({ factory_id = null, hours = 24, time_window_minutes = 30 } = {}) =>
  request('/triage/correlate', {
    method: 'POST',
    body: JSON.stringify({ factory_id, hours, time_window_minutes }),
  })

export const getTriageInbox = ({ factory_id = null, hours = 24, time_window_minutes = 30 } = {}) => {
  const params = new URLSearchParams()
  if (factory_id) params.set('factory_id', factory_id)
  params.set('hours', hours)
  params.set('time_window_minutes', time_window_minutes)
  return request(`/triage/inbox?${params}`)
}

// ── 헬스체크 ───────────────────────────────────────────────
export const healthCheck = () =>
  fetch(HEALTH_URL).then(r => r.json()).catch(() => null)
