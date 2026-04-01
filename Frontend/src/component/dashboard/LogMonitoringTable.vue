<template>
  <div class="card aiops-card h-100">
    <div class="card-header d-flex align-items-center justify-content-between flex-wrap gap-2">
      <span class="fw-bold"><i class="bi bi-journal-text me-2"></i>로그 모니터링</span>
      <div class="d-flex gap-2 flex-wrap">
        <select v-model="severityFilter" class="form-select form-select-sm aiops-select" style="width:100px;">
          <option value="ALL">전체</option>
          <option value="CRIT">CRIT</option>
          <option value="WARN">WARN</option>
          <option value="INFO">INFO</option>
        </select>
        <input v-model="searchQuery" type="text" class="form-control form-control-sm aiops-input"
          placeholder="검색..." style="width:160px;">
      </div>
    </div>
    <div class="card-body p-0">
      <div class="table-responsive">
        <table class="table table-dark table-hover mb-0 aiops-table small">
          <thead>
            <tr>
              <th style="width:150px;">시간</th>
              <th style="width:60px;">심각도</th>
              <th style="width:80px;">소스</th>
              <th>메시지</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="log in paginatedLogs" :key="log.id">
              <td class="text-secondary">{{ log.timestamp }}</td>
              <td>
                <span class="badge" :class="{
                  'bg-danger': log.severity === 'CRIT',
                  'bg-warning text-dark': log.severity === 'WARN',
                  'bg-info': log.severity === 'INFO'
                }">{{ log.severity }}</span>
              </td>
              <td>{{ log.source }}</td>
              <td class="text-light">{{ log.message }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="card-footer d-flex align-items-center justify-content-between">
      <span class="small text-secondary">{{ filteredLogs.length }}건 중 {{ startIdx + 1 }}-{{ endIdx }}건</span>
      <div class="btn-group btn-group-sm">
        <button class="btn btn-outline-secondary text-light" :disabled="page === 1" @click="page--">
          <i class="bi bi-chevron-left"></i>
        </button>
        <button class="btn btn-outline-secondary text-light" :disabled="page >= totalPages" @click="page++">
          <i class="bi bi-chevron-right"></i>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useAiOps } from '../../stores/aiops'

const props = defineProps({ selectedFactory: { type: String, default: 'ALL' } })
const { logs } = useAiOps()

const severityFilter = ref('ALL')
const searchQuery = ref('')
const page = ref(1)
const perPage = 10

const filteredLogs = computed(() => {
  let result = logs.value
  if (props.selectedFactory !== 'ALL') {
    result = result.filter(l => l.factory === props.selectedFactory)
  }
  if (severityFilter.value !== 'ALL') {
    result = result.filter(l => l.severity === severityFilter.value)
  }
  if (searchQuery.value.trim()) {
    const q = searchQuery.value.toLowerCase()
    result = result.filter(l => (l.message || '').toLowerCase().includes(q) || (l.source || '').toLowerCase().includes(q))
  }
  return result
})

const totalPages = computed(() => Math.max(1, Math.ceil(filteredLogs.value.length / perPage)))
const startIdx = computed(() => (page.value - 1) * perPage)
const endIdx = computed(() => Math.min(startIdx.value + perPage, filteredLogs.value.length))
const paginatedLogs = computed(() => filteredLogs.value.slice(startIdx.value, endIdx.value))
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
.aiops-card .card-footer {
  background: var(--hynix-dark-surface, #0F3460);
  border-top: 1px solid rgba(255, 109, 0, 0.2);
}
.aiops-table {
  --bs-table-bg: transparent;
  --bs-table-hover-bg: rgba(255, 109, 0, 0.08);
  color: #ddd;
}
.aiops-table thead th {
  background: rgba(0, 0, 0, 0.2);
  border-bottom-color: rgba(255, 109, 0, 0.2);
  font-weight: 600;
  color: #aaa;
}
.aiops-select,
.aiops-input {
  background-color: var(--hynix-dark-card, #16213E);
  color: #fff;
  border-color: var(--hynix-dark-surface, #0F3460);
}
.aiops-select:focus,
.aiops-input:focus {
  border-color: var(--hynix-orange, #FF6D00);
  box-shadow: 0 0 0 0.2rem rgba(255, 109, 0, 0.25);
  color: #fff;
}
</style>
