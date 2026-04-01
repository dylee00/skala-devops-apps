<template>
  <div class="card aiops-card h-100">
    <div class="card-header fw-bold">
      <i class="bi bi-diagram-3 me-2"></i>장비 의존 관계
    </div>
    <div class="card-body p-0">
      <div class="table-responsive">
        <table class="table table-dark table-hover mb-0 aiops-table small align-middle">
          <thead>
            <tr>
              <th>소스 장비</th>
              <th class="text-center"></th>
              <th>대상 장비</th>
              <th>유형</th>
              <th>공장</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="dep in filteredDeps" :key="dep.id">
              <td>
                <span class="fw-semibold">{{ dep.fromName }}</span>
                <div class="text-secondary" style="font-size:0.75rem;">{{ dep.from }}</div>
              </td>
              <td class="text-center text-warning">
                <i class="bi bi-arrow-right-circle-fill fs-5"></i>
              </td>
              <td>
                <span class="fw-semibold">{{ dep.toName }}</span>
                <div class="text-secondary" style="font-size:0.75rem;">{{ dep.to }}</div>
              </td>
              <td>
                <span class="badge" :class="{
                  'bg-primary': dep.type === 'NETWORK',
                  'bg-success': dep.type === 'PROCESS',
                }">{{ dep.type }}</span>
              </td>
              <td>{{ dep.factory }}</td>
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
const { dependencies } = useAiOps()

const filteredDeps = computed(() =>
  props.selectedFactory === 'ALL'
    ? dependencies.value
    : dependencies.value.filter(d => d.factory === props.selectedFactory)
)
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
  font-weight: 600;
  color: #aaa;
}
</style>
