<template>
  <div class="card aiops-card h-100">
    <div class="card-header d-flex align-items-center justify-content-between">
      <span class="fw-bold"><i class="bi bi-bell-fill text-warning me-2"></i>실시간 알림</span>
      <div class="btn-group btn-group-sm">
        <button v-for="tab in tabs" :key="tab" class="btn"
          :class="activeTab === tab ? 'btn-warning' : 'btn-outline-secondary text-light'"
          @click="activeTab = tab">
          {{ tab }}
        </button>
      </div>
    </div>
    <div class="card-body p-0 aiops-scroll">
      <div v-if="filteredAlerts.length === 0" class="text-center text-secondary py-4">알림 없음</div>
      <div v-for="alert in filteredAlerts" :key="alert.id"
        class="d-flex align-items-start gap-2 px-3 py-2 aiops-alert-row">
        <span class="badge rounded-pill mt-1"
          :class="{
            'bg-danger': alert.severity === 'CRIT',
            'bg-warning text-dark': alert.severity === 'WARN',
            'bg-info': alert.severity === 'INFO'
          }">
          {{ alert.severity }}
        </span>
        <div class="flex-grow-1">
          <div class="small text-light">{{ alert.message }}</div>
          <div class="small text-secondary">{{ alert.source }} &middot; {{ alert.timestamp }}</div>
        </div>
        <!-- AI 분석 버튼 (CRIT/WARN 알림만) -->
        <button v-if="alert.severity === 'CRIT' || alert.severity === 'WARN'"
          class="btn btn-sm btn-outline-warning aiops-analyze-btn flex-shrink-0"
          @click="$emit('analyze', alert.source)"
          title="AI 원인 분석">
          <i class="bi bi-robot"></i>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useAiOps } from '../../stores/aiops'

const props = defineProps({ selectedFactory: { type: String, default: 'ALL' } })
defineEmits(['analyze'])
const { logs } = useAiOps()

const tabs = ['ALL', 'CRIT', 'WARN', 'INFO']
const activeTab = ref('ALL')

const filteredAlerts = computed(() => {
  let result = logs.value
  if (props.selectedFactory !== 'ALL') {
    result = result.filter(l => l.factory === props.selectedFactory)
  }
  if (activeTab.value !== 'ALL') {
    result = result.filter(l => l.severity === activeTab.value)
  }
  return result.filter(l => l.severity === 'CRIT' || l.severity === 'WARN' || activeTab.value === 'INFO')
})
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
.aiops-scroll {
  max-height: 340px;
  overflow-y: auto;
}
.aiops-alert-row {
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}
.aiops-alert-row:hover {
  background: rgba(255, 109, 0, 0.05);
}
.aiops-analyze-btn {
  padding: 2px 6px;
  font-size: 0.75rem;
  opacity: 0.7;
  transition: opacity 0.2s;
}
.aiops-analyze-btn:hover {
  opacity: 1;
}
</style>
