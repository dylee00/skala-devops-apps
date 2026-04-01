<template>
  <div class="row g-3">
    <div class="col-6 col-lg-3" v-for="card in cards" :key="card.label">
      <div class="card aiops-kpi-card h-100">
        <div class="card-body text-center">
          <i :class="['bi', card.icon, 'fs-2', card.color]"></i>
          <div class="fs-2 fw-bold mt-1" :class="card.color">{{ card.value }}</div>
          <div class="small text-light opacity-75">{{ card.label }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useAiOps } from '../../stores/aiops'

const props = defineProps({ selectedFactory: { type: String, default: 'ALL' } })
const { factories, equipment, critCount, warnCount, openTickets } = useAiOps()

const filteredEquipment = computed(() =>
  props.selectedFactory === 'ALL'
    ? equipment.value
    : equipment.value.filter(e => e.factory === props.selectedFactory)
)

const cards = computed(() => [
  { label: '공장 수', value: props.selectedFactory === 'ALL' ? factories.value.length : 1, icon: 'bi-building', color: 'text-info' },
  { label: '장비 수', value: filteredEquipment.value.length, icon: 'bi-gear-wide-connected', color: 'text-success' },
  { label: '활성 알림', value: critCount.value + warnCount.value, icon: 'bi-exclamation-triangle-fill', color: 'text-warning' },
  { label: '오픈 티켓', value: openTickets.value, icon: 'bi-ticket-detailed', color: 'text-danger' },
])
</script>

<style scoped>
.aiops-kpi-card {
  background: var(--hynix-dark-card, #16213E);
  border: 1px solid var(--hynix-dark-surface, #0F3460);
  border-radius: 10px;
}
</style>
