// src/stores/aiops.js
// AIOps 상태 스토어 — FastAPI 백엔드 (MySQL after_migration) 전용
// 목업 데이터 없음: 백엔드 연결 실패 시 빈 상태 + 오류 메시지 표시

import { ref, computed } from 'vue'
import * as api from '../services/api.js'

// ── 연결 상태 ───────────────────────────────────────────────
const apiConnected = ref(false)
const loading      = ref(false)
const error        = ref(null)

// ── 원시 데이터 (백엔드에서 로드) ────────────────────────────
const factories    = ref([])
const equipment    = ref([])
const logs         = ref([])
const tickets      = ref([])
const changes      = ref([])
const dependencies = ref([])

// ── 시간 변환 유틸 (UTC naive ISO → KST 표시) ────────────────
// - 오프셋이 없는 ISO("YYYY-MM-DDTHH:mm:ss")는 UTC로 간주하고 +9h
// - 오프셋이 있으면(+09:00, Z 등) 변환하지 않고 표시만
// - 이미 "YYYY-MM-DD HH:mm:ss"면 그대로
const pad2 = (n) => String(n).padStart(2, '0')

const toKstText = (s) => {
  if (!s) return ''

  if (/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(s)) return s

  if (/[+-]\d{2}:\d{2}$/.test(s) || /Z$/.test(s)) {
    return String(s).replace('T', ' ').slice(0, 19)
  }

  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/.test(s)) {
    const base = String(s).slice(0, 19) // YYYY-MM-DDTHH:mm:ss
    const [ymd, hms] = base.split('T')
    const [Y, M, D] = ymd.split('-').map(Number)
    const [h, m, sec] = hms.split(':').map(Number)

    const dt = new Date(Date.UTC(Y, M - 1, D, h, m, sec))
    dt.setUTCHours(dt.getUTCHours() + 9)

    return (
      `${dt.getUTCFullYear()}-${pad2(dt.getUTCMonth() + 1)}-${pad2(dt.getUTCDate())} ` +
      `${pad2(dt.getUTCHours())}:${pad2(dt.getUTCMinutes())}:${pad2(dt.getUTCSeconds())}`
    )
  }

  return String(s).replace('T', ' ').slice(0, 19)
}

// ── Computed KPI ─────────────────────────────────────────────
const alerts = computed(() =>
  logs.value.filter(l => l.severity === 'CRIT' || l.severity === 'WARN')
)
const critCount   = computed(() => logs.value.filter(l => l.severity === 'CRIT').length)
const warnCount   = computed(() => logs.value.filter(l => l.severity === 'WARN').length)
const openTickets = computed(() =>
  tickets.value.filter(t => t.status === 'OPEN' || t.status === 'IN_PROGRESS').length
)

// ── 백엔드 동기화 (MySQL DB → Vue 상태) ──────────────────────
async function syncFromBackend() {
  loading.value = true
  error.value   = null

  try {
    // ① 헬스 체크 (서버 기동 여부만 확인 — RAG 모듈 상태와 무관)
    const health = await api.healthCheck()
    if (!health || health.status !== 'ok') {
      error.value = '백엔드 서버에 연결할 수 없습니다. FastAPI 서버를 실행하세요.'
      apiConnected.value = false
      return
    }
    apiConnected.value = true

    // ② DB 데이터 병렬 로드 (6개 엔드포인트)
    const [fList, eqList, logList, tkList, chList, depList] = await Promise.all([
      api.getFactories(),
      api.getEquipment(),
      api.getLogs({ limit: 200 }),
      api.getTickets(),
      api.getChanges({ hours: 720 }),   // 30일치 변경이력
      api.getDependencies(),
    ])

    factories.value    = fList
    equipment.value    = eqList
    logs.value         = logList
    tickets.value      = tkList
    changes.value      = chList
    dependencies.value = depList

  } catch (e) {
    console.error('[AIOps] 백엔드 연결 실패:', e.message)
    error.value    = `DB 연결 오류: ${e.message}`
    apiConnected.value = false
  } finally {
    loading.value = false
  }
}

// ── Composable ──────────────────────────────────────────────
export const useAiOps = () => {
  return {
    // 상태
    apiConnected,
    loading,
    error,

    // ── 팩토리 ──────────────────────────────────────────────
    factories: computed(() =>
      factories.value.map(f => ({ ...f, id: f.factory_id, name: f.factory_name }))
    ),

    // ── 장비 (id / type / factory 별칭 추가) ────────────────
    equipment: computed(() =>
      equipment.value.map(e => ({
        ...e,
        id:      e.equipment_id,
        type:    e.equipment_type,
        factory: e.factory_id,
      }))
    ),

    // ── 로그 (id / timestamp / source / factory 별칭) ────────
    // 백엔드 LogOut 스키마 필드명: event_id, event_ts, event_source
    logs: computed(() =>
      logs.value.map(l => ({
        ...l,
        id:        l.event_id,
        timestamp: l.event_ts ? toKstText(l.event_ts) : '',
        source:    l.event_source || l.equipment_id,
        factory:   l.factory_id,
      }))
    ),

    // ── 티켓 (incident_ticket — title은 description에서 파생) ─
    tickets: computed(() =>
      tickets.value.map(t => ({
        ...t,
        id:        t.ticket_id,
        timestamp: t.date ? toKstText(t.date) : '',
        type:      'TICKET',
        title:     t.description ? t.description.slice(0, 80) : t.ticket_id,
      }))
    ),

    // ── 변경이력 (change_history) ────────────────────────────
    changes: computed(() =>
      changes.value.map(c => ({
        ...c,
        id:        c.change_id,
        timestamp: c.date ? toKstText(c.date) : '',
        type:      'CHANGE',
        equipment: c.target_equipment_id,
        engineer:  c.changed_by,
        title:     c.summary,
      }))
    ),

    // ── 의존관계 (factory는 from_equipment의 factory_id에서 파생) ──
    dependencies: computed(() =>
      dependencies.value.map(d => ({
        ...d,
        id:       d.dependency_id,
        from:     d.from_equipment_id,
        to:       d.to_equipment_id,
        fromName: equipment.value.find(e => e.equipment_id === d.from_equipment_id)?.name
                  || d.from_equipment_id,
        toName:   equipment.value.find(e => e.equipment_id === d.to_equipment_id)?.name
                  || d.to_equipment_id,
        type:     d.dependency_type === 'CONNECTED_TO' ? 'NETWORK' : 'PROCESS',
        factory:  equipment.value.find(e => e.equipment_id === d.from_equipment_id)?.factory_id || '',
      }))
    ),

    // Computed KPI
    alerts,
    critCount,
    warnCount,
    openTickets,

    // 액션
    syncFromBackend,
    analyzeEquipment: api.analyzeEquipment,
    ingestData:       api.ingestData,
    getRagStatus:     api.getRagStatus,
  }
}