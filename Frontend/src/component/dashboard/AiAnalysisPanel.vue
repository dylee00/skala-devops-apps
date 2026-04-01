<template>
  <div class="card aiops-card h-100">
    <div class="card-header d-flex align-items-center justify-content-between">
      <span class="fw-bold">
        <i class="bi bi-robot me-2 text-warning"></i>AI 장애 분석 (RAG + KG + LLM)
      </span>
      <div class="d-flex align-items-center gap-2">
        <!-- API 연결 상태 표시 -->
        <span v-if="apiConnected" class="badge bg-success small">
          <i class="bi bi-wifi me-1"></i>API 연결됨
        </span>
        <span v-else class="badge bg-secondary small">
          <i class="bi bi-wifi-off me-1"></i>API 오프라인
        </span>
        <!-- 인덱스 준비 버튼 -->
        <button class="btn btn-sm btn-outline-warning"
          :disabled="!apiConnected || ingesting"
          @click="triggerIngest"
          title="VectorDB 인덱싱">
          <i class="bi" :class="ingesting ? 'bi-hourglass-split' : 'bi-database-add'"></i>
          {{ ingesting ? '인덱싱...' : 'DB 인덱싱' }}
        </button>
      </div>
    </div>

    <div class="card-body d-flex flex-column gap-3">
      <!-- 장비 선택 + 분석 요청 -->
      <div class="aiops-analyze-form">
        <div class="row g-2 align-items-end">
          <div class="col-12 col-md-5">
            <label class="form-label small text-secondary mb-1">분석 대상 장비</label>
            <select v-model="selectedEquipmentId" class="form-select form-select-sm aiops-select">
              <option value="">장비를 선택하세요</option>
              <optgroup v-for="fac in factoryGroups" :key="fac.factory_id" :label="fac.factory_name">
                <option v-for="eq in fac.items" :key="eq.equipment_id" :value="eq.equipment_id">
                  {{ eq.name }}
                  <template v-if="eq.status === 'DOWN'"> ⛔</template>
                  <template v-else-if="eq.status === 'WARNING'"> ⚠️</template>
                </option>
              </optgroup>
            </select>
          </div>
          <div class="col-12 col-md-5">
            <label class="form-label small text-secondary mb-1">장애 증상 설명 (선택)</label>
            <input v-model="description" type="text" class="form-control form-control-sm aiops-input"
              placeholder="예: 레이저 출력 이상, 온도 초과..." />
          </div>
          <div class="col-12 col-md-2">
            <button class="btn btn-warning btn-sm w-100 fw-bold"
              :disabled="!selectedEquipmentId || analyzing || !apiConnected"
              @click="runAnalysis">
              <i class="bi" :class="analyzing ? 'bi-hourglass-split' : 'bi-search'"></i>
              {{ analyzing ? '분석 중...' : 'AI 분석' }}
            </button>
          </div>
        </div>

        <!-- API 오프라인 안내 -->
        <div v-if="!apiConnected" class="alert alert-secondary alert-sm mt-2 mb-0 py-2 small">
          <i class="bi bi-info-circle me-1"></i>
          백엔드 서버가 오프라인입니다.
          <code class="ms-1">python -m uvicorn main:app --port 8000</code>로 시작하세요.
        </div>
      </div>

      <!-- 분석 중 로딩 -->
      <div v-if="analyzing" class="text-center py-4">
        <div class="spinner-border text-warning" role="status"></div>
        <div class="small text-secondary mt-2">VectorDB + KG + LLM 분석 중...</div>
      </div>

      <!-- 분석 결과 -->
      <template v-else-if="result">
        <!-- 브리핑 요약 -->
        <div class="aiops-result-section">
          <div class="d-flex align-items-center gap-2 mb-2">
            <span class="badge bg-warning text-dark">장비</span>
            <span class="fw-bold">{{ result.equipment_name || result.equipment_id }}</span>
            <button class="badge border-0 ms-auto aiops-routing-btn" :class="primaryTeamBadge"
              @click="sendRouting(result.primary_team, result.equipment_name || result.equipment_id)">
              <i class="bi bi-send me-1"></i>{{ result.primary_team }}
            </button>
          </div>
          <div class="aiops-summary-box small">{{ result.summary }}</div>
        </div>

        <!-- TOP3 원인 후보 -->
        <div class="aiops-result-section">
          <div class="small fw-bold text-secondary mb-2">
            <i class="bi bi-list-ol me-1"></i>원인 후보 TOP{{ result.top_causes.length }}
          </div>
          <div v-for="cause in result.top_causes" :key="cause.rank"
            class="aiops-cause-card mb-2">
            <div class="d-flex align-items-start gap-2">
              <span class="aiops-rank-badge">{{ cause.rank }}</span>
              <div class="flex-grow-1">
                <div class="d-flex align-items-center gap-2 mb-1">
                  <span class="badge" :class="categoryBadge(cause.category)">{{ cause.category }}</span>
                  <button class="badge bg-secondary border-0 small aiops-routing-btn"
                    @click="sendRouting(cause.routing_team, result.equipment_name || result.equipment_id)">
                    <i class="bi bi-send me-1"></i>{{ cause.routing_team }}
                  </button>
                  <span class="ms-auto small text-secondary">신뢰도 {{ Math.round(cause.confidence * 100) }}%</span>
                </div>
                <!-- 신뢰도 바 -->
                <div class="progress mb-2" style="height:4px;">
                  <div class="progress-bar bg-warning" :style="{ width: cause.confidence * 100 + '%' }"></div>
                </div>
                <div class="small text-light fw-semibold">{{ cause.cause }}</div>
                <ul v-if="cause.evidence?.length" class="small text-secondary mt-1 mb-0 ps-3">
                  <li v-for="(ev, i) in cause.evidence" :key="i">{{ ev }}</li>
                </ul>
              </div>
            </div>
          </div>
        </div>

        <!-- 즉시 체크리스트 -->
        <div v-if="result.checklist?.length" class="aiops-result-section">
          <div class="small fw-bold text-secondary mb-2">
            <i class="bi bi-check2-square me-1"></i>즉시 체크리스트
          </div>
          <div v-for="(item, i) in result.checklist" :key="i"
            class="d-flex align-items-start gap-2 mb-1">
            <input type="checkbox" class="form-check-input mt-1" />
            <span class="small text-light">{{ item }}</span>
          </div>
        </div>

        <!-- KG 경로 (그래프 / 목록 뷰) -->
        <div v-if="result.kg_paths?.length" class="aiops-result-section">
          <div class="d-flex align-items-center gap-2">
            <button class="btn btn-sm btn-link text-secondary p-0 small"
              @click="showKg = !showKg">
              <i class="bi me-1" :class="showKg ? 'bi-chevron-down' : 'bi-chevron-right'"></i>
              <i class="bi bi-diagram-3 me-1"></i>
              지식그래프 관계 ({{ result.kg_paths.length }}개)
            </button>
            <div v-if="showKg" class="ms-auto d-flex gap-1">
              <button class="btn btn-sm py-0 px-2"
                :class="kgViewMode === 'graph' ? 'btn-warning' : 'btn-outline-secondary text-secondary'"
                @click="kgViewMode = 'graph'" title="그래프 뷰">
                <i class="bi bi-diagram-3"></i>
              </button>
              <button class="btn btn-sm py-0 px-2"
                :class="kgViewMode === 'list' ? 'btn-warning' : 'btn-outline-secondary text-secondary'"
                @click="kgViewMode = 'list'" title="목록 뷰">
                <i class="bi bi-list-ul"></i>
              </button>
            </div>
          </div>
          <div v-if="showKg" class="mt-2">
            <!-- 그래프 뷰 -->
            <KgGraphView
              v-if="kgViewMode === 'graph'"
              :paths="result.kg_paths"
              :center-id="result.equipment_id"
            />
            <!-- 목록 뷰 -->
            <template v-else>
              <div v-for="(path, i) in result.kg_paths.slice(0, 8)" :key="i"
                class="aiops-kg-row small">
                <span class="text-info">{{ path.from_name || path.from_id }}</span>
                <i class="bi bi-arrow-right-short text-warning mx-1"></i>
                <span class="text-success">{{ path.to_name || path.to_id }}</span>
                <span class="badge bg-dark ms-2">{{ path.relation }}</span>
              </div>
            </template>
          </div>
        </div>

        <!-- 관련 변경이력 -->
        <div v-if="result.related_changes?.length" class="aiops-result-section">
          <button class="btn btn-sm btn-link text-secondary p-0 small"
            @click="showChanges = !showChanges">
            <i class="bi me-1" :class="showChanges ? 'bi-chevron-down' : 'bi-chevron-right'"></i>
            <i class="bi bi-clock-history me-1"></i>
            관련 변경이력 ({{ result.related_changes.length }}건)
          </button>
          <div v-if="showChanges" class="mt-2">
            <div v-for="(chg, i) in result.related_changes" :key="i"
              class="small text-secondary py-1 border-bottom border-secondary border-opacity-25">
              <i class="bi bi-wrench me-1 text-warning"></i>{{ chg }}
            </div>
          </div>
        </div>
      </template>

      <!-- 초기 안내 -->
      <div v-else-if="!analyzing && !errorMsg" class="text-center py-4 text-secondary">
        <i class="bi bi-robot fs-2 opacity-50"></i>
        <div class="small mt-2">장비를 선택하고 <strong>AI 분석</strong>을 실행하세요.</div>
        <div class="small opacity-50 mt-1">
          FAISS VectorDB + NetworkX KG + Qwen LLM 기반 원인 분석
        </div>
      </div>

      <!-- 오류 메시지 -->
      <div v-if="errorMsg" class="alert alert-danger small py-2">
        <i class="bi bi-exclamation-triangle me-1"></i>{{ errorMsg }}
      </div>

      <!-- 인덱싱 결과 -->
      <div v-if="ingestMsg" class="alert alert-info small py-2">
        <i class="bi bi-database-check me-1"></i>{{ ingestMsg }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useAiOps } from '../../stores/aiops.js'
import KgGraphView from './KgGraphView.vue'

const props = defineProps({
  preselectEquipmentId: { type: String, default: '' },
})

const { equipment: equipmentList, factories: factoryList, apiConnected, analyzeEquipment, ingestData } = useAiOps()

// 외부에서 장비 ID가 전달되면 자동 선택
watch(() => props.preselectEquipmentId, (id) => {
  if (id) selectedEquipmentId.value = id
})

const selectedEquipmentId = ref('')
const description = ref('')
const analyzing = ref(false)
const ingesting = ref(false)
const result = ref(null)
const errorMsg = ref('')
const ingestMsg = ref('')
const showKg = ref(false)
const showChanges = ref(false)
const kgViewMode = ref('graph')   // 'graph' | 'list'

// 공장별 장비 그룹핑
const factoryGroups = computed(() => {
  return factoryList.value.map(f => ({
    factory_id: f.factory_id || f.id,
    factory_name: f.factory_name || f.name,
    items: equipmentList.value
      .filter(e => (e.factory_id || e.factory) === (f.factory_id || f.id))
      .sort((a, b) => {
        const order = { DOWN: 0, WARNING: 1, RUNNING: 2 }
        return (order[a.status] ?? 3) - (order[b.status] ?? 3)
      }),
  }))
})

const primaryTeamBadge = computed(() => {
  if (!result.value) return 'bg-secondary'
  const team = result.value.primary_team || ''
  if (team.includes('설비') || team.includes('유지')) return 'bg-danger'
  if (team.includes('IT') || team.includes('자동화')) return 'bg-primary'
  if (team.includes('유틸리티') || team.includes('시설')) return 'bg-warning text-dark'
  if (team.includes('네트워크') || team.includes('인프라')) return 'bg-info text-dark'
  return 'bg-secondary'
})

const categoryBadge = (cat) => {
  const map = {
    HARDWARE: 'bg-danger',
    SOFTWARE: 'bg-primary',
    POWER: 'bg-warning text-dark',
    NETWORK: 'bg-info text-dark',
  }
  return map[cat] || 'bg-secondary'
}

function sendRouting(team, equipmentName) {
  alert(`${equipmentName}에 대한 장애 처리 요청이 ${team}에 완료되었습니다.`)
}

async function runAnalysis() {
  if (!selectedEquipmentId.value) return
  analyzing.value = true
  errorMsg.value = ''
  result.value = null
  showKg.value = false
  showChanges.value = false
  kgViewMode.value = 'graph'
  try {
    result.value = await analyzeEquipment({
      equipment_id: selectedEquipmentId.value,
      description: description.value || null,
      top_k: 3,
    })
  } catch (e) {
    errorMsg.value = `분석 실패: ${e.message}`
  } finally {
    analyzing.value = false
  }
}

async function triggerIngest() {
  ingesting.value = true
  ingestMsg.value = ''
  errorMsg.value = ''
  try {
    const res = await ingestData(false)
    ingestMsg.value = `인덱싱 완료: ${res.indexed_docs}개 문서가 VectorDB에 저장되었습니다.`
  } catch (e) {
    errorMsg.value = `인덱싱 실패: ${e.message}`
  } finally {
    ingesting.value = false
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
  border-bottom: 2px solid rgba(255, 109, 0, 0.5);
  color: #fff;
}
.aiops-select,
.aiops-input {
  background-color: var(--hynix-dark-card, #16213E);
  color: #e0e0e0;
  border-color: var(--hynix-dark-surface, #0F3460);
}
.aiops-select:focus,
.aiops-input:focus {
  border-color: #FF6D00;
  box-shadow: 0 0 0 0.2rem rgba(255, 109, 0, 0.2);
  background-color: var(--hynix-dark-card, #16213E);
  color: #e0e0e0;
}
.aiops-select option,
.aiops-select optgroup {
  background-color: #16213E;
  color: #e0e0e0;
}
.aiops-analyze-form {
  background: rgba(15, 52, 96, 0.4);
  border: 1px solid rgba(255, 109, 0, 0.15);
  border-radius: 8px;
  padding: 12px;
}
.aiops-result-section {
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 8px;
  padding: 12px;
}
.aiops-summary-box {
  background: rgba(255, 109, 0, 0.06);
  border-left: 3px solid #FF6D00;
  padding: 8px 12px;
  border-radius: 0 4px 4px 0;
  color: #ddd;
  line-height: 1.6;
}
.aiops-cause-card {
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.07);
  border-radius: 6px;
  padding: 10px;
  transition: background 0.2s;
}
.aiops-cause-card:hover {
  background: rgba(255, 109, 0, 0.06);
}
.aiops-rank-badge {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  background: rgba(255, 109, 0, 0.3);
  border-radius: 50%;
  font-size: 0.75rem;
  font-weight: bold;
  color: #FF6D00;
  flex-shrink: 0;
}
.aiops-kg-row {
  padding: 4px 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.04);
}
.progress {
  background: rgba(255, 255, 255, 0.08);
}
.alert-sm {
  font-size: 0.8rem;
}
.aiops-routing-btn {
  cursor: pointer;
  transition: filter 0.15s;
}
.aiops-routing-btn:hover {
  filter: brightness(1.25);
}
.form-check-input {
  background-color: transparent;
  border-color: rgba(255, 109, 0, 0.5);
}
.form-check-input:checked {
  background-color: #FF6D00;
  border-color: #FF6D00;
}
</style>
