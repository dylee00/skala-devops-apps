<template>
  <div class="aiops-dashboard">
    <!-- Navbar -->
    <DashboardNavbar v-model:selectedFactory="selectedFactory" />

    <div class="container-fluid px-3 py-3">
      <!-- 로딩 배너 -->
      <div v-if="loading" class="alert alert-info py-2 small mb-3">
        <div class="d-flex align-items-center gap-2">
          <div class="spinner-border spinner-border-sm text-info"></div>
          <span>MySQL DB에서 데이터를 불러오는 중...</span>
        </div>
      </div>

      <!-- 연결 오류 배너 -->
      <div v-if="!loading && error" class="alert alert-danger py-2 small mb-3 d-flex align-items-center gap-2">
        <i class="bi bi-exclamation-triangle-fill"></i>
        <span>{{ error }}</span>
        <span v-if="retryCount > 0 && retryCount < MAX_RETRY" class="text-warning ms-1">
          (재시도 {{ retryCount }}/{{ MAX_RETRY }})
        </span>
        <button class="btn btn-sm btn-outline-danger ms-auto" @click="retryNow">
          <i class="bi bi-arrow-clockwise me-1"></i>재시도
        </button>
      </div>

      <!-- KPI Cards -->
      <div class="mb-3">
        <KpiSummaryCards :selectedFactory="selectedFactory" />
      </div>

      <!-- Row 1: Factory Overview -->
      <div class="mb-3">
        <FactoryOverview />
      </div>

      <!-- Row 2: Alerts + Event Timeline -->
      <div class="row g-3 mb-3">
        <div class="col-12 col-lg-7">
          <AlertPanel :selectedFactory="selectedFactory"
            @analyze="onAnalyzeRequest" />
        </div>
        <div class="col-12 col-lg-5">
          <EventTimeline :selectedFactory="selectedFactory" />
        </div>
      </div>

      <!-- Row 3: Equipment Status -->
      <div class="mb-3">
        <EquipmentStatusTable :selectedFactory="selectedFactory"
          @analyze="onAnalyzeRequest" />
      </div>

      <!-- Row 4: AI 분석 패널 (새로 추가) -->
      <div class="mb-3" id="ai-analysis-section">
        <AiAnalysisPanel ref="aiPanelRef" :preselect-equipment-id="analysisEquipmentId" />
      </div>

      <!-- Row 5: Triage Inbox (S4 상관분석) -->
      <div class="mb-3" id="triage-section">
        <TriageInbox :selectedFactory="selectedFactory"
          @analyze="onAnalyzeRequest" />
      </div>

      <!-- Row 6: Log Monitoring -->
      <div class="mb-3">
        <LogMonitoringTable :selectedFactory="selectedFactory" />
      </div>

      <!-- Row 6: Dependency Map -->
      <div class="mb-3">
        <DependencyMap :selectedFactory="selectedFactory" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import DashboardNavbar from '../component/dashboard/DashboardNavbar.vue'
import KpiSummaryCards from '../component/dashboard/KpiSummaryCards.vue'
import AlertPanel from '../component/dashboard/AlertPanel.vue'
import EquipmentStatusTable from '../component/dashboard/EquipmentStatusTable.vue'
import LogMonitoringTable from '../component/dashboard/LogMonitoringTable.vue'
import EventTimeline from '../component/dashboard/EventTimeline.vue'
import DependencyMap from '../component/dashboard/DependencyMap.vue'
import FactoryOverview from '../component/dashboard/FactoryOverview.vue'
import AiAnalysisPanel from '../component/dashboard/AiAnalysisPanel.vue'
import TriageInbox from '../component/dashboard/TriageInbox.vue'
import { useAiOps } from '../stores/aiops.js'

const selectedFactory = ref('ALL')
const analysisEquipmentId = ref('')
const aiPanelRef = ref(null)
const { loading, error, syncFromBackend } = useAiOps()

// 알림/장비 패널의 AI 분석 버튼 클릭 시 → 분석 패널로 스크롤 + 장비 선택
async function onAnalyzeRequest(equipmentId) {
  analysisEquipmentId.value = equipmentId
  await nextTick()
  const el = document.getElementById('ai-analysis-section')
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}

// 앱 시작 시 백엔드 동기화 + 연결 실패 시 자동 재시도 (3초 간격, 최대 10회)
let retryTimer = null
const retryCount = ref(0)
const MAX_RETRY  = 10

async function loadData() {
  await syncFromBackend()
  // 연결 실패 시 자동 재시도
  if (error.value && retryCount.value < MAX_RETRY) {
    retryCount.value++
    retryTimer = globalThis.setTimeout(loadData, 3000)
  }
}

function retryNow() {
  retryCount.value = 0
  globalThis.clearTimeout(retryTimer)
  loadData()
}

onMounted(() => {
  loadData()
})

onUnmounted(() => {
  globalThis.clearTimeout(retryTimer)
})
</script>

<style scoped>
.aiops-dashboard {
  --hynix-orange: #FF6D00;
  --hynix-red: #D32F2F;
  --hynix-dark: #1A1A2E;
  --hynix-dark-card: #16213E;
  --hynix-dark-surface: #0F3460;

  background: var(--hynix-dark);
  color: #e0e0e0;
  min-height: 100vh;
}

/* Bootstrap dark overrides scoped to .aiops-dashboard */
.aiops-dashboard :deep(.card) {
  color: #e0e0e0;
}
.aiops-dashboard :deep(.table) {
  color: #ddd;
}
.aiops-dashboard :deep(.form-select),
.aiops-dashboard :deep(.form-control) {
  color-scheme: dark;
}

/* Scrollbar styling */
.aiops-dashboard :deep(::-webkit-scrollbar) {
  width: 6px;
}
.aiops-dashboard :deep(::-webkit-scrollbar-track) {
  background: var(--hynix-dark);
}
.aiops-dashboard :deep(::-webkit-scrollbar-thumb) {
  background: var(--hynix-dark-surface);
  border-radius: 3px;
}

/* 분석 섹션 스크롤 앵커 */
#ai-analysis-section {
  scroll-margin-top: 70px;
}
</style>
