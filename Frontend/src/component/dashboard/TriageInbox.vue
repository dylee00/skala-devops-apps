<template>
  <div class="card aiops-card">
    <!-- 헤더 -->
    <div class="card-header fw-bold d-flex align-items-center justify-content-between">
      <div>
        <i class="bi bi-funnel me-2"></i>Triage Inbox
        <span class="badge bg-secondary ms-2 fw-normal small">S4 상관분석</span>
      </div>
      <div class="d-flex align-items-center gap-2">
        <!-- 필터 -->
        <select v-model="hoursFilter" class="form-select form-select-sm aiops-select" style="width:120px">
          <option value="6">최근 6h</option>
          <option value="12">최근 12h</option>
          <option value="24">최근 24h</option>
          <option value="48">최근 48h</option>
          <option value="72">최근 72h</option>
        </select>
        <select v-model="windowFilter" class="form-select form-select-sm aiops-select" style="width:110px">
          <option value="15">윈도우 15분</option>
          <option value="30">윈도우 30분</option>
          <option value="60">윈도우 60분</option>
        </select>
        <button
          class="btn btn-sm btn-outline-warning"
          :disabled="loading"
          @click="runCorrelation"
        >
          <span v-if="loading" class="spinner-border spinner-border-sm me-1"></span>
          <i v-else class="bi bi-arrow-repeat me-1"></i>
          상관분석 실행
        </button>
      </div>
    </div>

    <div class="card-body p-3">
      <!-- 초기 안내 -->
      <div v-if="!result && !loading && !error" class="text-center text-secondary py-4">
        <i class="bi bi-funnel fs-1 d-block mb-2 opacity-25"></i>
        <div class="small">'상관분석 실행' 버튼을 눌러 알람을 자동으로 Incident로 묶습니다.</div>
        <div class="small mt-1 opacity-75">중복·파생 알람 제거 → KG 기반 그룹핑 → 우선순위 라우팅</div>
      </div>

      <!-- 로딩 -->
      <div v-if="loading" class="text-center py-4">
        <div class="spinner-border text-warning mb-2"></div>
        <div class="small text-secondary">알람 상관분석 중...</div>
      </div>

      <!-- 에러 -->
      <div v-if="error" class="alert alert-danger py-2 small">
        <i class="bi bi-exclamation-triangle me-1"></i>{{ error }}
      </div>

      <!-- 결과 -->
      <template v-if="result && !loading">
        <!-- 요약 배너 -->
        <div class="triage-summary mb-3 p-3 rounded-3">
          <div class="row g-2 text-center">
            <div class="col-3">
              <div class="fs-5 fw-bold text-info">{{ result.total_alarms }}</div>
              <div class="small text-secondary">전체 알람</div>
            </div>
            <div class="col-3">
              <div class="fs-5 fw-bold text-warning">{{ result.noise_removed }}</div>
              <div class="small text-secondary">노이즈 제거</div>
            </div>
            <div class="col-3">
              <div class="fs-5 fw-bold text-light">{{ result.incident_count }}</div>
              <div class="small text-secondary">Incident</div>
            </div>
            <div class="col-3">
              <div class="fs-5 fw-bold text-danger">{{ criticalCount }}</div>
              <div class="small text-secondary">CRITICAL</div>
            </div>
          </div>
          <div class="small text-secondary mt-2 text-center">{{ result.summary }}</div>
        </div>

        <!-- Incident 없음 -->
        <div v-if="result.incidents.length === 0" class="text-center text-secondary py-3 small">
          <i class="bi bi-check-circle text-success fs-4 d-block mb-1"></i>
          현재 상관분석된 Incident가 없습니다.
        </div>

        <!-- Incident 카드 목록 -->
        <div v-for="inc in result.incidents" :key="inc.incident_id" class="incident-card mb-3 rounded-3">
          <!-- Incident 헤더 -->
          <div
            class="incident-header p-3 d-flex align-items-start gap-2 cursor-pointer"
            :class="`priority-${inc.priority.toLowerCase()}`"
            @click="toggleExpand(inc.incident_id)"
          >
            <!-- 우선순위 배지 -->
            <span class="badge priority-badge" :class="priorityBadge(inc.priority)">
              {{ inc.priority }}
            </span>

            <div class="flex-grow-1 min-w-0">
              <div class="fw-semibold text-light small">{{ inc.incident_id }}</div>
              <div class="text-light">{{ inc.title }}</div>
              <div class="d-flex flex-wrap gap-2 mt-1">
                <span class="small text-secondary">
                  <i class="bi bi-alarm me-1"></i>{{ inc.alarm_count }}건
                </span>
                <span class="small text-secondary">
                  <i class="bi bi-clock me-1"></i>{{ formatTs(inc.start_ts) }}
                </span>
                <button
                  class="badge bg-info text-dark small border-0 routing-btn"
                  @click.stop="sendRouting(inc)"
                >
                  <i class="bi bi-send me-1"></i>{{ inc.routing_team }}
                </button>
                <span v-if="inc.impact_scope.length > 0" class="small text-danger">
                  <i class="bi bi-diagram-3 me-1"></i>영향 {{ inc.impact_scope.length }}개 장비
                </span>
              </div>
            </div>

            <div class="text-secondary small">
              <i :class="expanded.has(inc.incident_id) ? 'bi bi-chevron-up' : 'bi bi-chevron-down'"></i>
            </div>
          </div>

          <!-- 확장 영역 -->
          <div v-if="expanded.has(inc.incident_id)" class="incident-detail p-3 border-top">
            <!-- 라우팅 정보 -->
            <div class="mb-2">
              <span class="small text-secondary">
                <i class="bi bi-signpost me-1"></i>라우팅 근거:
              </span>
              <span class="small text-light ms-1">{{ inc.routing_reason }}</span>
            </div>

            <!-- 관련 장비 -->
            <div class="mb-2">
              <span class="small text-secondary">
                <i class="bi bi-cpu me-1"></i>관련 장비:
              </span>
              <span v-for="eqId in inc.equipment_ids" :key="eqId"
                class="badge bg-secondary ms-1 fw-normal small">{{ eqId }}</span>
            </div>

            <!-- 공통 상위 장비 (공통 원인) -->
            <div v-if="inc.common_cause_equipment.length > 0" class="mb-2">
              <span class="small text-warning">
                <i class="bi bi-diagram-2 me-1"></i>공통 상위 장비 (공통 원인 후보):
              </span>
              <span v-for="eq in inc.common_cause_equipment" :key="eq"
                class="badge bg-warning text-dark ms-1 fw-normal small">{{ eq }}</span>
            </div>

            <!-- 영향 범위 -->
            <div v-if="inc.impact_scope.length > 0" class="mb-2">
              <span class="small text-secondary">
                <i class="bi bi-exclamation-triangle me-1 text-danger"></i>영향 하위 장비:
              </span>
              <span v-for="eq in inc.impact_scope.slice(0, 6)" :key="eq"
                class="badge bg-danger ms-1 fw-normal small">{{ eq }}</span>
              <span v-if="inc.impact_scope.length > 6" class="small text-secondary ms-1">
                외 {{ inc.impact_scope.length - 6 }}개
              </span>
            </div>

            <!-- 알람 목록 테이블 -->
            <div class="mt-3">
              <div class="small text-secondary mb-2">
                <i class="bi bi-list-ul me-1"></i>포함 알람 ({{ inc.alarms.length }}건)
              </div>
              <div class="table-responsive">
                <table class="table table-sm table-dark mb-0 alarm-table">
                  <thead>
                    <tr>
                      <th class="small">심각도</th>
                      <th class="small">장비</th>
                      <th class="small">시각</th>
                      <th class="small">메시지</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(alarm, idx) in inc.alarms" :key="idx">
                      <td>
                        <span class="badge" :class="severityBadge(alarm.severity)">
                          {{ alarm.severity }}
                        </span>
                      </td>
                      <td class="small text-info">{{ alarm.equipment_name || alarm.equipment_id }}</td>
                      <td class="small text-secondary">{{ formatTs(alarm.log_ts) }}</td>
                      <td class="small text-light text-truncate" style="max-width:260px">
                        {{ alarm.message }}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            <!-- AI 분석 바로가기 -->
            <div class="mt-2 text-end">
              <button
                v-if="inc.primary_equipment_id"
                class="btn btn-sm btn-outline-warning"
                @click="$emit('analyze', inc.primary_equipment_id)"
              >
                <i class="bi bi-robot me-1"></i>AI 근본원인 분석
              </button>
            </div>
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { correlate } from '../../services/api.js'

const emit = defineEmits(['analyze'])

const props = defineProps({
  selectedFactory: { type: String, default: 'ALL' },
})

const loading = ref(false)
const error = ref(null)
const result = ref(null)
const expanded = ref(new Set())
const hoursFilter = ref('24')
const windowFilter = ref('30')

const criticalCount = computed(
  () => result.value?.incidents.filter(i => i.priority === 'CRITICAL').length ?? 0,
)

async function runCorrelation() {
  loading.value = true
  error.value = null
  try {
    result.value = await correlate({
      factory_id: props.selectedFactory !== 'ALL' ? props.selectedFactory : null,
      hours: Number(hoursFilter.value),
      time_window_minutes: Number(windowFilter.value),
    })
    // 첫 번째 CRITICAL Incident 자동 펼치기
    const first = result.value?.incidents?.[0]
    if (first && first.priority === 'CRITICAL') {
      expanded.value = new Set([first.incident_id])
    }
  } catch (e) {
    error.value = e.message || '상관분석 실패'
  } finally {
    loading.value = false
  }
}

function sendRouting(inc) {
  alert(`${inc.incident_id} (${inc.primary_equipment_id ?? inc.equipment_ids[0]})에 대한 장애 처리 요청이 ${inc.routing_team}에 완료되었습니다.`)
}

function toggleExpand(id) {
  const s = new Set(expanded.value)
  s.has(id) ? s.delete(id) : s.add(id)
  expanded.value = s
}

function formatTs(ts) {
  if (!ts) return '-'
  return ts.replace('T', ' ').slice(0, 16)
}

function priorityBadge(priority) {
  return {
    'bg-danger':           priority === 'CRITICAL',
    'bg-warning text-dark': priority === 'HIGH',
    'bg-secondary':        priority === 'MEDIUM',
  }
}

function severityBadge(severity) {
  return {
    'bg-danger':           severity === 'CRIT',
    'bg-warning text-dark': severity === 'WARN',
    'bg-info text-dark':   severity === 'INFO',
  }
}
</script>

<style scoped>
.aiops-card {
  background: var(--hynix-dark-card, #16213E);
  border: 1px solid var(--hynix-dark-surface, #0F3460);
}
.aiops-card .card-header {
  background: var(--hynix-dark-surface, #0F3460);
  border-bottom: 1px solid rgba(255, 109, 0, 0.3);
  color: #fff;
}
.aiops-select {
  background: rgba(15, 52, 96, 0.8);
  border-color: rgba(255, 109, 0, 0.3);
  color: #e0e0e0;
  font-size: 0.8rem;
}
.triage-summary {
  background: rgba(15, 52, 96, 0.4);
  border: 1px solid rgba(255, 109, 0, 0.15);
}
.incident-card {
  border: 1px solid rgba(255, 255, 255, 0.08);
  overflow: hidden;
}
.incident-header {
  cursor: pointer;
  transition: background 0.15s;
}
.incident-header:hover {
  background: rgba(255, 109, 0, 0.06);
}
.priority-critical {
  border-left: 4px solid #D32F2F;
  background: rgba(211, 47, 47, 0.06);
}
.priority-high {
  border-left: 4px solid #FF6D00;
  background: rgba(255, 109, 0, 0.06);
}
.priority-medium {
  border-left: 4px solid #546E7A;
  background: rgba(15, 52, 96, 0.4);
}
.priority-badge {
  font-size: 0.7rem;
  white-space: nowrap;
  flex-shrink: 0;
}
.routing-btn {
  cursor: pointer;
  font-size: 0.75rem;
  padding: 2px 7px;
  transition: filter 0.15s;
}
.routing-btn:hover {
  filter: brightness(1.2);
}
.incident-detail {
  background: rgba(0, 0, 0, 0.15);
  border-color: rgba(255, 255, 255, 0.06) !important;
}
.alarm-table {
  font-size: 0.8rem;
  background: transparent;
}
.alarm-table th {
  color: #888;
  border-color: rgba(255,255,255,0.05);
  padding: 4px 8px;
}
.alarm-table td {
  border-color: rgba(255,255,255,0.05);
  padding: 4px 8px;
  vertical-align: middle;
}
</style>
