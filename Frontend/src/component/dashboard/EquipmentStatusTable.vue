<template>
  <div class="card aiops-card h-100">
    <div class="card-header fw-bold">
      <i class="bi bi-gear-wide-connected me-2"></i>장비 상태
    </div>
    <div class="card-body p-0">
      <div class="table-responsive">
        <table class="table table-dark table-hover mb-0 align-middle aiops-table">
          <thead>
            <tr>
              <th>장비 ID</th>
              <th>장비명</th>
              <th>유형</th>
              <th>공장</th>
              <th>상태</th>
              <th>가동률</th>
              <th style="width:60px;"></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="eq in filteredEquipment" :key="eq.id">
              <td class="small text-secondary">{{ eq.id }}</td>
              <td>{{ eq.name }}</td>
              <td><span class="badge bg-secondary">{{ eq.type }}</span></td>
              <td>{{ eq.factory }}</td>
              <td>
                <span class="badge" :class="statusClass(eq.status)">{{ eq.status }}</span>
              </td>
              <td>
                <div v-if="eq.uptime != null" class="d-flex align-items-center gap-2">
                  <div class="progress flex-grow-1" style="height: 6px;">
                    <div class="progress-bar" :class="uptimeBarClass(eq.uptime)" :style="{ width: eq.uptime + '%' }"></div>
                  </div>
                  <span class="small">{{ eq.uptime }}%</span>
                </div>
                <span v-else class="small text-secondary">N/A</span>
              </td>
              <td>
                <button v-if="eq.status === 'DOWN' || eq.status === 'WARNING'"
                  class="btn btn-sm btn-outline-warning aiops-analyze-btn"
                  @click="$emit('analyze', eq.id)"
                  title="AI 원인 분석">
                  <i class="bi bi-robot"></i>
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useAiOps } from '../../stores/aiops'

const props = defineProps({ selectedFactory: { type: String, default: 'ALL' } })
defineEmits(['analyze'])
const { equipment } = useAiOps()

const filteredEquipment = computed(() =>
  props.selectedFactory === 'ALL'
    ? equipment.value
    : equipment.value.filter(e => e.factory === props.selectedFactory)
)

const statusClass = (status) => ({
  'bg-success': status === 'RUNNING',
  'bg-warning text-dark': status === 'WARNING',
  'bg-danger': status === 'DOWN',
})

const uptimeBarClass = (uptime) => ({
  'bg-success': uptime >= 90,
  'bg-warning': uptime >= 70 && uptime < 90,
  'bg-danger': uptime < 70,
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
.aiops-table {
  --bs-table-bg: transparent;
  --bs-table-hover-bg: rgba(255, 109, 0, 0.08);
  color: #ddd;
}
.aiops-table thead th {
  background: rgba(0, 0, 0, 0.2);
  border-bottom-color: rgba(255, 109, 0, 0.2);
  font-size: 0.85rem;
  font-weight: 600;
  color: #aaa;
}
.progress {
  background: rgba(255, 255, 255, 0.1);
}
.aiops-analyze-btn {
  padding: 2px 6px;
  font-size: 0.75rem;
}
</style>
